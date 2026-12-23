"""Motor de analise estrategica via API da Anthropic (Sonnet 5.6 / Haiku 5.5 + Prompt Caching)."""
from __future__ import annotations

import datetime
import json
import re
from typing import Any

import httpx
from psycopg.types.json import Jsonb

from .config import ROOT_DIR, settings
from .db import registrar_auditoria
from .realtime import notificar_evento

ANTHROPIC_MESSAGES_URL = "https://api.anthropic.com/v1/messages"
ANTHROPIC_VERSION = "2023-06-01"

PROMPT_SISTEMA_BASE = """Você é o analista estratégico do Portal MA (escritório Maximiliano Ataíde Advocacia).
Analise os dados operacionais reais do PostgreSQL e os snapshots recebidos para produzir um diagnóstico objetivo,
sem inventar números e respeitando estritamente o esquema JSON abaixo.

Regras obrigatórias:
1. Responda APENAS com um objeto JSON válido (sem texto antes ou depois).
2. Valores em R$ e observações sensíveis da diretoria devem ficar preferencialmente nos campos `resumo_ceo`, `nota_ceo` ou em cruzamentos marcados com `"restrito_ceo": true`.
3. Use somente estes IDs de setor em `setores[].id`, `setores_ids` e `funcionarios[].setor_id`:
   "prazos", "iniciais", "audiencias", "execucoes", "controladoria", "comercial", "financeiro", "marketing".
4. `saude` aceita apenas: "ok", "atencao", "critico".
5. `severidade` aceita apenas: "alta", "media", "baixa".
6. `tendencia` aceita apenas: "subiu", "estavel", "caiu".

Esquema JSON obrigatório:
{
  "gerado_em": "YYYY-MM-DDTHH:MM",
  "fonte": "Claude API (Sonnet 5.6) + PostgreSQL ao vivo",
  "resumo_executivo": "Síntese objetiva sem valores em R$",
  "resumo_ceo": "Nota reservada ao CEO (pode conter valores em R$ e riscos sensíveis)",
  "setores": [
    {
      "id": "prazos",
      "nome": "Prazos",
      "lider": "Nome",
      "saude": "atencao",
      "score": 78,
      "kpis": {"abertas": 0, "vencidas": 0, "entregue_pct": 0, "no_prazo_pct": 0, "retrabalho_pct": 0},
      "analise": "Diagnóstico curto do setor",
      "acoes": ["Ação concreta 1"],
      "nota_ceo": ""
    }
  ],
  "cruzamentos": [
    {
      "id": "cruz-1",
      "titulo": "Título do gargalo ou cruzamento entre setores",
      "severidade": "alta",
      "setores": ["Prazos", "Controladoria"],
      "setores_ids": ["prazos", "controladoria"],
      "restrito_ceo": false,
      "evidencias": ["Evidência factual baseada nos dados"],
      "acao_sugerida": "Ação recomendada"
    }
  ],
  "funcionarios": [
    {
      "nome": "Nome",
      "cargo": "Cargo",
      "setor": "Setor",
      "setor_id": "prazos",
      "tendencia": "estavel",
      "entregue_pct": 0,
      "no_prazo_pct": 0,
      "abertas": 0,
      "vencidas": 0,
      "retrabalho_pct": 0,
      "pontos_fortes": ["Ponto forte"],
      "atencao": ["Ponto de atenção"],
      "sugestao_lider": "Recomendação de condução",
      "nota_ceo": ""
    }
  ]
}"""


def _carregar_skill_estrategico() -> str:
    """Carrega SKILL_ESTRATEGICO.md se existir no repositorio para compor o bloco cacheado."""
    candidatos = (
        ROOT_DIR / "SKILL_ESTRATEGICO.md",
        ROOT_DIR / "backend" / "SKILL_ESTRATEGICO.md",
        ROOT_DIR / "docs" / "SKILL_ESTRATEGICO.md",
    )
    for caminho in candidatos:
        if caminho.is_file():
            conteudo = caminho.read_text(encoding="utf-8").strip()
            if conteudo:
                return f"{PROMPT_SISTEMA_BASE}\n\n--- DIRETRIZES INTERNAS DO ESCRITÓRIO ---\n{conteudo}"
    return PROMPT_SISTEMA_BASE


def montar_payload_anthropic(
    mensagem_usuario: str,
    *,
    modelo: str,
    prompt_sistema: str,
    max_tokens: int = 8192,
    usar_cache: bool = True,
) -> dict[str, Any]:
    """Monta requisicao da Messages API ativando Prompt Caching no bloco de sistema."""
    bloco_sistema: dict[str, Any] = {"type": "text", "text": prompt_sistema}
    if usar_cache:
        bloco_sistema["cache_control"] = {"type": "ephemeral"}

    return {
        "model": modelo,
        "max_tokens": max_tokens,
        "temperature": 0.2,
        "system": [bloco_sistema],
        "messages": [{"role": "user", "content": mensagem_usuario}],
    }


def extrair_json_resposta(texto: str) -> dict[str, Any]:
    """Extrai objeto JSON da resposta do modelo, tolerando cercas ```json."""
    bruto = (texto or "").strip()
    bloco_md = re.search(r"```(?:json)?\s*(\{.*\})\s*```", bruto, flags=re.DOTALL)
    if bloco_md:
        bruto = bloco_md.group(1).strip()
    else:
        inicio = bruto.find("{")
        fim = bruto.rfind("}")
        if inicio != -1 and fim != -1 and fim > inicio:
            bruto = bruto[inicio : fim + 1]

    try:
        dados = json.loads(bruto)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Resposta do Claude não contém JSON válido: {exc}") from exc

    if not isinstance(dados, dict):
        raise ValueError("Resposta do Claude precisa ser um objeto JSON.")
    return dados


def validar_painel_gerado(dados: dict[str, Any], modelo: str) -> dict[str, Any]:
    """Garante os campos obrigatorios esperados por EstrategicoPage e RBAC."""
    for chave in ("setores", "cruzamentos", "funcionarios"):
        if not isinstance(dados.get(chave), list):
            raise ValueError(f"Campo obrigatório '{chave}' ausente ou inválido no JSON retornado.")

    agora = datetime.datetime.now().strftime("%Y-%m-%dT%H:%M")
    dados["gerado_em"] = agora
    dados["fonte"] = f"Claude API ({modelo}) + PostgreSQL ao vivo"
    dados.setdefault("resumo_executivo", "")
    dados.setdefault("resumo_ceo", "")
    return dados


def _chamar_claude(
    mensagem_usuario: str,
    *,
    modelo: str,
    prompt_sistema: str,
    max_tokens: int = 8192,
    client: httpx.Client | None = None,
) -> tuple[str, dict[str, Any]]:
    chave = settings.anthropic_api_key.strip()
    if not chave:
        raise RuntimeError("ANTHROPIC_API_KEY não configurada neste ambiente.")

    payload = montar_payload_anthropic(
        mensagem_usuario,
        modelo=modelo,
        prompt_sistema=prompt_sistema,
        max_tokens=max_tokens,
        usar_cache=True,
    )
    headers = {
        "x-api-key": chave,
        "anthropic-version": ANTHROPIC_VERSION,
        "content-type": "application/json",
    }

    if client is not None:
        resp = client.post(ANTHROPIC_MESSAGES_URL, headers=headers, json=payload)
    else:
        with httpx.Client(timeout=settings.claude_timeout_seconds) as cli:
            resp = cli.post(ANTHROPIC_MESSAGES_URL, headers=headers, json=payload)

    if resp.status_code >= 400:
        raise RuntimeError(f"Anthropic API retornou HTTP {resp.status_code}: {resp.text[:300]}")

    body = resp.json()
    partes = [
        b.get("text", "")
        for b in body.get("content", [])
        if isinstance(b, dict) and b.get("type") == "text"
    ]
    texto = "\n".join(partes).strip()
    if not texto:
        raise RuntimeError("Anthropic API retornou resposta vazia.")
    return texto, body.get("usage") or {}


def _iso(v: Any) -> str:
    if isinstance(v, datetime.datetime):
        return v.strftime("%Y-%m-%dT%H:%M")
    if isinstance(v, datetime.date):
        return v.isoformat()
    return str(v or "")


def coletar_contexto_estrategico(conn: Any) -> dict[str, Any]:
    """Agrega dados recentes do PostgreSQL para enviar ao Claude na reanalise."""
    usuarios = conn.execute(
        """
        SELECT nome, funcao, setor, perfil
        FROM usuarios
        WHERE bloqueado = FALSE
        ORDER BY LOWER(nome) ASC
        """
    ).fetchall()

    projetos = conn.execute(
        """
        SELECT titulo, setor, responsavel, inicio, fim, situacao, indicador
        FROM projetos
        ORDER BY alterado_em DESC NULLS LAST, criado_em DESC
        LIMIT 80
        """
    ).fetchall()

    checkins = conn.execute(
        """
        SELECT c.data, c.pessoa, COALESCE(u.setor, '') AS setor, c.fiz, c.vou, c.trava, c.humor
        FROM checkins c
        LEFT JOIN usuarios u ON u.id = c.usuario_id
        WHERE c.data >= CURRENT_DATE - INTERVAL '14 days'
        ORDER BY c.criado_em DESC
        LIMIT 120
        """
    ).fetchall()

    problemas = conn.execute(
        """
        SELECT p.pessoa, p.onde, COALESCE(u.setor, '') AS setor, p.gravidade, p.texto, p.situacao, p.criado_em
        FROM problemas p
        LEFT JOIN usuarios u ON u.id = p.usuario_id
        ORDER BY p.criado_em DESC
        LIMIT 80
        """
    ).fetchall()

    snaps = conn.execute(
        """
        SELECT chave, payload, gerado_em
        FROM snapshots_dados
        WHERE chave IN ('painel-estrategico', 'painel-prazos', 'relatorios')
        """
    ).fetchall()

    snapshots_map = {
        s["chave"]: {"gerado_em": _iso(s["gerado_em"]), "payload": s["payload"]}
        for s in snaps
    }

    return {
        "referencia_em": datetime.datetime.now().strftime("%Y-%m-%dT%H:%M"),
        "equipe": [dict(r) for r in usuarios],
        "projetos": [{**dict(r), "inicio": _iso(r["inicio"]), "fim": _iso(r["fim"])} for r in projetos],
        "checkins_14d": [{**dict(r), "data": _iso(r["data"])} for r in checkins],
        "problemas": [{**dict(r), "criado_em": _iso(r["criado_em"])} for r in problemas],
        "snapshots_base": snapshots_map,
    }


def reanalisar_painel_estrategico(
    conn: Any,
    *,
    usuario_id: int | None,
    quem_nome: str,
    foco_extra: str = "",
    client: httpx.Client | None = None,
) -> dict[str, Any]:
    """Executa nova analise com Sonnet 5.6, salva no Postgres e dispara SSE."""
    contexto = coletar_contexto_estrategico(conn)
    mensagem = (
        "Gere o novo JSON completo do Painel Estratégico com base nos dados reais abaixo. "
        "Preserve os KPIs existentes dos snapshots base quando não houver atualização mais recente, "
        "incorporando imediatamente todos os projetos, check-ins e problemas ao vivo.\n"
    )
    if foco_extra.strip():
        mensagem += f"\nFoco adicional solicitado pelo CEO: {foco_extra.strip()}\n"
    mensagem += f"\nDADOS:\n{json.dumps(contexto, ensure_ascii=False)}"

    modelo = settings.claude_model_strategic
    texto, uso = _chamar_claude(
        mensagem,
        modelo=modelo,
        prompt_sistema=_carregar_skill_estrategico(),
        max_tokens=8192,
        client=client,
    )
    novo_payload = validar_painel_gerado(extrair_json_resposta(texto), modelo)

    conn.execute(
        """
        INSERT INTO snapshots_dados (chave, payload, restrito_ceo, contem_rs, gerado_em, atualizado_em)
        VALUES ('painel-estrategico', %s, FALSE, TRUE, NOW(), NOW())
        ON CONFLICT (chave) DO UPDATE SET
            payload = EXCLUDED.payload,
            restrito_ceo = FALSE,
            contem_rs = TRUE,
            gerado_em = NOW(),
            atualizado_em = NOW()
        """,
        (Jsonb(novo_payload),),
    )
    registrar_auditoria(
        conn,
        usuario_id=usuario_id,
        quem_nome=quem_nome,
        acao="reanalisou painel estrategico via Claude",
        entidade="snapshots_dados",
        entidade_id="painel-estrategico",
        detalhe=f"modelo={modelo} input={uso.get('input_tokens', 0)} cache_read={uso.get('cache_read_input_tokens', 0)} output={uso.get('output_tokens', 0)}",
    )
    notificar_evento(conn, tipo="snapshot", chave="painel-estrategico", restrito_ceo=False)
    return {
        "ok": True,
        "modelo": modelo,
        "gerado_em": novo_payload["gerado_em"],
        "uso": uso,
    }


def classificar_texto_rapido(
    texto: str,
    *,
    instrucao: str,
    client: httpx.Client | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Triagem rapida e barata com Haiku 5.5 (ex.: classificar gravidade de trava/problema)."""
    prompt = f"{instrucao}\nResponda APENAS com um objeto JSON válido."
    resposta, uso = _chamar_claude(
        texto,
        modelo=settings.claude_model_fast,
        prompt_sistema=prompt,
        max_tokens=512,
        client=client,
    )
    return extrair_json_resposta(resposta), uso