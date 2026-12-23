#!/usr/bin/env python3
"""Popula snapshots de desenvolvimento no PostgreSQL (apenas localhost)."""
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
import psycopg
from psycopg.types.json import Jsonb

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")


def _carregar_biblioteca() -> dict:
    manuais_out = []
    cursos_out = []
    nota_out = []

    p_man = ROOT / "fonte" / "manuais.json"
    if p_man.exists():
        raw = json.loads(p_man.read_text(encoding="utf-8"))
        # Formato real do Portal MA: {"nota": {"linhas": [...]}, "grupos": [[grupo, sub, [[nome, url, det], ...]]]}
        if isinstance(raw, dict):
            for linha in (raw.get("nota") or {}).get("linhas") or []:
                if isinstance(linha, list) and len(linha) >= 4:
                    nota_out.append({
                        "regra": str(linha[0]),
                        "como": f"Faça: {linha[1]} | Não faça: {linha[2]}",
                        "impacto": str(linha[3]),
                    })
            for g in raw.get("grupos") or []:
                if isinstance(g, list) and len(g) >= 3:
                    grupo, sub, itens = g[0], g[1], g[2]
                    for it in itens or []:
                        if isinstance(it, list) and it:
                            manuais_out.append({
                                "titulo": str(it[0]),
                                "area": str(grupo),
                                "descricao": str(it[2] if len(it) > 2 and it[2] else sub),
                                "link": str(it[1]) if len(it) > 1 else "",
                            })

    p_cur = ROOT / "fonte" / "cursos.json"
    if p_cur.exists():
        raw = json.loads(p_cur.read_text(encoding="utf-8"))
        # Formato real do Portal MA: {"tabela": {"linhas": [[trilha, nome, plataforma, ..., acesso], ...]}}
        linhas = (raw.get("tabela") or {}).get("linhas") or [] if isinstance(raw, dict) else []
        for r in linhas:
            if isinstance(r, list) and len(r) >= 2:
                acesso = str(r[4]).strip() if len(r) > 4 and r[4] else ""
                if acesso and not acesso.startswith(("http://", "https://")) and "." in acesso:
                    acesso = "https://" + acesso
                cursos_out.append({
                    "titulo": str(r[1]),
                    "area": str(r[0]) or "Geral",
                    "publico": str(r[2]) if len(r) > 2 else "",
                    "descricao": str(r[3]) if len(r) > 3 else "",
                    "link": acesso if acesso.startswith(("http://", "https://")) else "",
                })

    if not manuais_out:
        manuais_out = [
            {"titulo": "POP-JUR-01 · Esteira de peças (_rev e _rev2)", "area": "Operação Jurídica", "descricao": "Regras de nomenclatura, trava de qualidade e protocolo humano.", "link": ""},
            {"titulo": "POP-CTR-01 · Conferência e baixa de prazos", "area": "Controladoria", "descricao": "Cadência 15/8/5 dias úteis e conferência PJe.", "link": ""},
            {"titulo": "Manual LGPD e Sigilo — Portal MA", "area": "Compliance", "descricao": "Regras de acesso, compartilhamento com parceiros e sigilo financeiro.", "link": ""},
        ]
    if not cursos_out:
        cursos_out = [
            {"titulo": "Método MA — Fluxo de Prazos e Esteira", "area": "Operação Jurídica", "publico": "Advogados e Estagiários", "descricao": "Boas práticas na revisão de peças e uso do Portal MA.", "link": ""},
            {"titulo": "Atendimento Consultivo e LGPD no Kommo", "area": "Comercial", "publico": "Equipe Comercial", "descricao": "Registro de autorização de gravação e condução de funil.", "link": ""},
        ]
    if not nota_out:
        nota_out = [
            {"regra": "Sufixo _rev e _rev2", "como": "Salvar revisões sempre mantendo a raiz do nome + _rev ou _rev2.docx", "impacto": "Quebra o pareamento na Esteira e impede a conferência automática."},
            {"regra": "Nunca apagar peças", "como": "Manter versões anteriores na pasta do processo no Drive", "impacto": "Perde histórico de auditoria e viola regra interna do escritório."},
            {"regra": "Prefixo PRZ / número CNJ no card", "como": "Manter o número do processo no formato 0000000-00 no título ou campo do Juridiq", "impacto": "Impede o cruzamento do Painel de Prazos com protocolos e conferência PJe."},
            {"regra": "Clique final humano", "como": "Protocolo no PJe, envio ao cliente e pagamento são sempre manuais", "impacto": "Risco processual e descumprimento da política do escritório."},
        ]

    return {
        "gerado_em": "2026-12-22T16:40",
        "manuais": manuais_out,
        "cursos": cursos_out,
        "nota_tecnica": nota_out,
    }


def _montar_snapshots() -> list[tuple[str, bool, bool, dict]]:
    return [
        (
            "painel-prazos",
            False,
            False,
            {
                "gerado_em": "2026-12-22T16:40",
                "fonte": "Levantamento ficticio (dev)",
                "conferencia_pje": "conferencia-pje-dev.csv",
                "regra": {"dia_util": "segunda a sexta com feriados nacionais, BA, Feira de Santana e recesso"},
                "quadrantes": {
                    "Q1": "Fazer agora (urgente e importante)",
                    "Q2": "Agendar (importante, não urgente)",
                    "Q3": "Delegar (urgente, pouco importante)",
                    "Q4": "Baixar ou descartar",
                },
                "matriz": {"Q1": 2, "Q2": 1, "Q3": 0, "Q4": 0},
                "secoes": [
                    {
                        "id": "vencidos",
                        "titulo": "Vencidos reais a conferir",
                        "explica": "Cards de exemplo para validar filtros e matriz de Eisenhower.",
                        "total": 2,
                        "itens": [
                            {
                                "id": "dev00001",
                                "quadro": "SETOR - PRAZOS",
                                "coluna": "EM CONFECCAO",
                                "titulo": "PRZ - Manifestação ao laudo - Cliente Exemplo A x Empresa X",
                                "processo": "0000123-45.2026.5.05.0191",
                                "partes": "Cliente Exemplo A x Empresa X",
                                "fatal": "2026-12-23",
                                "ref": 1,
                                "quadrante": "Q1",
                                "responsaveis": "Adv Dev",
                                "problema": "Prazo crítico próximo do fatal.",
                                "verificar": "Validar _rev2 e encaminhar para protocolo.",
                                "situacao_pje": "Prazo em curso",
                            },
                            {
                                "id": "dev00002",
                                "quadro": "SETOR - EXECUÇÃO",
                                "coluna": "A FAZER",
                                "titulo": "PRZ - Impugnação aos cálculos - Cliente Exemplo B x Empresa Y",
                                "processo": "0000456-78.2026.5.05.0191",
                                "partes": "Cliente Exemplo B x Empresa Y",
                                "fatal": "2027-01-25",
                                "ref": 6,
                                "quadrante": "Q2",
                                "responsaveis": "Adv Dev",
                                "problema": "Aguardando conferência no PJe-Calc.",
                                "verificar": "Conferir atualização monetária antes de salvar _rev2.",
                                "situacao_pje": "",
                            },
                        ],
                    },
                    {
                        "id": "validar",
                        "titulo": "Para validar (Controladoria)",
                        "explica": "Cards que exigem conferência final.",
                        "total": 1,
                        "itens": [
                            {
                                "id": "dev00003",
                                "quadro": "SETOR - PRAZOS",
                                "coluna": "PARA PROTOCOLAR",
                                "titulo": "PRZ - Recurso Ordinário - Cliente Exemplo C x Empresa Z",
                                "processo": "0000789-01.2026.5.05.0191",
                                "partes": "Cliente Exemplo C x Empresa Z",
                                "fatal": "2026-12-22",
                                "ref": 0,
                                "quadrante": "Q1",
                                "responsaveis": "Lara Dev",
                                "problema": "Aguardando validação final.",
                                "verificar": "Conferir protocolo no PJe e validar card no Juridiq.",
                                "situacao_pje": "Aguardando protocolo",
                            }
                        ],
                    },
                ],
            },
        ),
        (
            "plano2027",
            False,
            True,
            {
                "gerado_em": "2026-12-22T16:40",
                "fonte": "Plano 2027 - v4 (dev)",
                "metas": {
                    "prioridades": [
                        "Tirar o Portal MA do Mac e colocar em nuvem segura",
                        "Zerar tarefas vencidas em Execuções",
                        "Integrar funil do Kommo com onboarding do cliente",
                    ],
                    "frentes": [
                        {
                            "frente": "Execuções e Cálculos",
                            "meta": "Reduzir fila vencida em 80% no 1º trimestre",
                            "acoes": ["Priorizar alvarás e depósitos sem pedido", "Padronizar PJe-Calc"],
                            "dono": "Antônio Jorge (líder), com Matheus",
                        },
                        {
                            "frente": "Tecnologia e Portal MA",
                            "meta": "100% da equipe usando o portal web com login próprio",
                            "acoes": ["Migrar para Postgres + FastAPI", "Conectar API Juridiq e Kommo"],
                            "dono": "TI / CEO",
                        },
                    ],
                    "metas_acao": [
                        {"o_que": "Zero prazo perdido", "valor": "0 ocorrências", "dono": "Controladoria"},
                        {"o_que": "Protocolo em D-2", "valor": "95% das peças", "dono": "Operação jurídica"},
                    ],
                },
                "ceo": {
                    "meses": [
                        {"mes": "jan", "faturamento": "R$ 320", "custo": "R$ 190", "resultado": "R$ 130", "contratos": "45", "caixa": "R$ 410"},
                        {"mes": "fev", "faturamento": "R$ 350", "custo": "R$ 195", "resultado": "R$ 155", "contratos": "50", "caixa": "R$ 565"},
                    ]
                },
            },
        ),
        (
            "relatorios",
            False,
            True,
            {
                "execucoes": {
                    "titulo": "Relatório geral das execuções (dev)",
                    "atualizado": "2026-12-22T16:40",
                    "pendentes": 12,
                    "feitos": 28,
                    "resumo": [
                        "40 processos monitorados na carteira",
                        "R$ 4,4 mi em depósitos aguardando pedido de alvará (visível só CEO/Financeiro)",
                        "12 diligências pendentes para a semana",
                    ],
                },
                "peticoes": [
                    {
                        "id": "coletiva-dev-1",
                        "acao": "Ação Coletiva Exemplo",
                        "processo": "0000999-88.2026.5.05.0191",
                        "grupos": "10 grupos",
                        "valor": "R$ 1,2 mi",
                    }
                ],
                "graficos": {
                    "kpis": [
                        {"valor": "4", "label": "itens críticos para hoje", "alerta": True},
                        {"valor": "432", "label": "processos em execução"},
                        {"valor": "118", "label": "tarefas de execução abertas"},
                        {"valor": "28%", "label": "dessas tarefas estão vencidas", "alerta": True},
                    ],
                    "gauges": [
                        {"percentual": 92, "titulo": "Protocolo em D-2", "detalhe": "Meta 2027: 95%"},
                        {"percentual": 78, "titulo": "Baixas em dia (Juridiq)", "detalhe": "Últimos 30 dias"},
                        {"percentual": 64, "titulo": "Alvarás impulsionados", "detalhe": "Carteira de Execuções"},
                    ],
                    "pizza_tarefas": [
                        {"label": "Em dia", "valor": 85},
                        {"label": "Vencidas", "valor": 33},
                    ],
                    "pizza_carteiras": [
                        {"label": "Sindical — Construção Civil", "valor": 168},
                        {"label": "Trabalhista Individual", "valor": 124},
                        {"label": "Acidente e Doença Ocupacional", "valor": 76},
                        {"label": "Coletivas Servidores", "valor": 42},
                        {"label": "Previdenciário / INSS", "valor": 22},
                    ],
                    "curva_mensal": {
                        "labels": ["jul/26", "ago/26", "set/26", "out/26", "nov/26", "dez/26"],
                        "series": [
                            {"nome": "Entraram", "valores": [64, 72, 68, 81, 76, 84]},
                            {"nome": "Concluídas", "valores": [58, 69, 71, 74, 82, 88]},
                        ],
                    },
                    "colunas_entregas": [
                        {"label": "jul", "valor": 49},
                        {"label": "ago", "valor": 56},
                        {"label": "set", "valor": 62},
                        {"label": "out", "valor": 58},
                        {"label": "nov", "valor": 71},
                        {"label": "dez", "valor": 79},
                    ],
                    "barras_setores": [
                        {"label": "Execuções e Cálculos", "v": 19, "v2": 42, "texto": "19 de 61"},
                        {"label": "Prazos e Memoriais", "v": 6, "v2": 38, "texto": "6 de 44"},
                        {"label": "Iniciais", "v": 5, "v2": 27, "texto": "5 de 32"},
                        {"label": "Controladoria", "v": 3, "v2": 29, "texto": "3 de 32"},
                        {"label": "Comercial", "v": 2, "v2": 18, "texto": "2 de 20"},
                    ],
                    "barras_fases": [
                        {"label": "Liquidação / PJe-Calc", "v": 142},
                        {"label": "Aguardando alvará / RPV", "v": 96},
                        {"label": "Impugnação aos cálculos", "v": 74},
                        {"label": "Penhora / Sisbajud", "v": 68},
                        {"label": "Recurso em execução", "v": 52},
                    ],
                },
            },
        ),
        (
            "comercial-kommo",
            False,
            True,
            {
                "gerado_em": "2026-12-22T16:40",
                "fonte": "Kommo CRM (snapshot dev)",
                "resumo": {"leads_hoje": 6, "leads_7d": 38, "em_andamento": 24, "retornos_atrasados": 2},
                "etapas": [
                    {"nome": "Novo lead / Triagem", "total": 9},
                    {"nome": "Consulta agendada", "total": 7},
                    {"nome": "Proposta enviada", "total": 5},
                    {"nome": "Documentação / Zapsign", "total": 3},
                ],
                "retornos_atrasados": [
                    {"id": "k1", "lead": "Lead Exemplo 01 (Trabalhista)", "area": "Trabalhista", "etapa": "Proposta enviada", "responsavel": "Comercial Dev", "dias_sem_retorno": 3},
                    {"id": "k2", "lead": "Lead Exemplo 02 (Previdenciário)", "area": "Previdenciário", "etapa": "Consulta agendada", "responsavel": "Comercial Dev", "dias_sem_retorno": 2},
                ],
            },
        ),
        ("biblioteca", False, False, _carregar_biblioteca()),
        (
            "painel-estrategico",
            False,
            True,
            {
                "gerado_em": "2026-12-23T14:00",
                "fonte": "Análise estratégica consolidada (base dev/homologação)",
                "resumo_executivo": "Operação com boa taxa de entrega em Prazos e Iniciais, mas com acúmulo crítico de baixas e alvarás em Execuções e retornos atrasados no Comercial.",
                "resumo_ceo": "Prioridade da semana: destravar pedidos de alvará (R$ 4,4 mi em depósitos) e mutirão de baixa no Juridiq até sexta.",
                "cruzamentos": [
                    {
                        "id": "crz-1",
                        "titulo": "Carga alta + atraso acumulado em Execuções",
                        "severidade": "alta",
                        "setores_ids": ["execucao", "calculos"],
                        "setores": ["Execuções e Cálculos"],
                        "evidencias": [
                            "19 tarefas com data vencida (31% da fila do setor)",
                            "2 travas relatadas em check-ins sobre PJe-Calc",
                            "R$ 4,4 mi em depósitos aguardando petição de alvará",
                        ],
                        "acao_sugerida": "Separar 2 horas para mutirão de baixas no Juridiq e priorizar as 5 maiores liberações de valor.",
                        "restrito_ceo": False,
                    },
                    {
                        "id": "crz-2",
                        "titulo": "Retrabalho na esteira próximo a prazos fatais (Q1)",
                        "severidade": "media",
                        "setores_ids": ["prazos", "controladoria"],
                        "setores": ["Prazos e Memoriais", "Controladoria"],
                        "evidencias": [
                            "2 peças voltaram para ajuste em D-1 na última semana",
                            "Taxa de aprovação de primeira em 82% (meta: 90%)",
                        ],
                        "acao_sugerida": "Antecipar entrega do _rev para D-3 nos casos de laudo pericial e recurso ordinário.",
                        "restrito_ceo": False,
                    },
                    {
                        "id": "crz-3",
                        "titulo": "Leads quentes esfriando na etapa de proposta (Kommo)",
                        "severidade": "media",
                        "setores_ids": ["comercial"],
                        "setores": ["Comercial"],
                        "evidencias": [
                            "2 retornos atrasados há mais de 48h na etapa Proposta enviada",
                            "Conversão da semana abaixo da média de novembro",
                        ],
                        "acao_sugerida": "Aplicar cadência de follow-up de 24h e revisar passagem de bastão (CHECK 3).",
                        "restrito_ceo": False,
                    },
                    {
                        "id": "crz-4",
                        "titulo": "Honorários a receber sem previsão lançada no Juridiq",
                        "severidade": "alta",
                        "setores_ids": ["financeiro"],
                        "setores": ["Financeiro e Administrativo"],
                        "evidencias": [
                            "Acordos fechados em dezembro ainda sem parcelas lançadas",
                            "Impacto direto na previsão de caixa (R$ 185 mil estimados)",
                        ],
                        "acao_sugerida": "Lançar todas as parcelas de acordos e RPVs previstos até o fechamento do dia 25.",
                        "restrito_ceo": True,
                    },
                ],
                "setores": [
                    {
                        "id": "prazos",
                        "nome": "Prazos e Memoriais",
                        "lider": "Dr. Marcus",
                        "saude": "ok",
                        "score": 88,
                        "kpis": {"abertas": 44, "vencidas": 6, "entregue_pct": 91, "no_prazo_pct": 94, "retrabalho_pct": 10},
                        "analise": "Setor operando próximo da meta de D-2. Os 6 atrasos concentram-se em baixa pendente no Juridiq.",
                        "acoes": ["Conferir baixas das peças já protocoladas", "Antecipar revisão de recursos complexos"],
                        "nota_ceo": "Avaliar redistribuição de 2 recursos de revista para liberar agenda da coordenação.",
                    },
                    {
                        "id": "execucao",
                        "nome": "Execuções e Cálculos",
                        "lider": "Dr. Matheus",
                        "saude": "critico",
                        "score": 61,
                        "kpis": {"abertas": 61, "vencidas": 19, "entregue_pct": 68, "no_prazo_pct": 72, "retrabalho_pct": 16},
                        "analise": "Maior gargalo atual do escritório: acúmulo de liquidações no PJe-Calc e coletivas sem planilha atualizada.",
                        "acoes": ["Priorizar alvarás e incontroversos", "Atualizar relação de processos das coletivas"],
                        "nota_ceo": "Carteira retém R$ 4,4 mi já depositados — retorno de caixa imediato.",
                    },
                    {
                        "id": "controladoria",
                        "nome": "Controladoria",
                        "lider": "Dra. Lara",
                        "saude": "ok",
                        "score": 90,
                        "kpis": {"abertas": 32, "vencidas": 3, "entregue_pct": 93, "no_prazo_pct": 95, "retrabalho_pct": 5},
                        "analise": "Validação de cards até 9h estável. Atenção apenas às conferências cruzadas de PJe em dias de pico.",
                        "acoes": ["Manter conferência diária das 19h40", "Cobrar baixa dos cards protocolados em D-0"],
                        "nota_ceo": "Base confiável; avaliar apoio extra para o Sucesso do Cliente em janeiro.",
                    },
                    {
                        "id": "comercial",
                        "nome": "Comercial",
                        "lider": "Gilberto",
                        "saude": "atencao",
                        "score": 74,
                        "kpis": {"abertas": 24, "vencidas": 2, "entregue_pct": 79, "no_prazo_pct": 81, "retrabalho_pct": 12},
                        "analise": "Volume de leads saudável (38 em 7d), mas há demora no retorno após envio de proposta.",
                        "acoes": ["Zerar retornos atrasados no Kommo", "Padronizar checklist documental antes do CHECK 3"],
                        "nota_ceo": "Foco em contratos sindicais e acidente de trabalho (maior ticket médio).",
                    },
                    {
                        "id": "financeiro",
                        "nome": "Financeiro e Administrativo",
                        "lider": "Lucas",
                        "saude": "atencao",
                        "score": 76,
                        "kpis": {"abertas": 15, "vencidas": 2, "entregue_pct": 84, "no_prazo_pct": 88, "retrabalho_pct": 6},
                        "analise": "Pagamentos e repasses em dia, mas falta visibilidade de recebíveis futuros para fluxo de caixa.",
                        "acoes": ["Lançar previsão de recebíveis de 30 dias", "Classificar área dos créditos sem identificação"],
                        "nota_ceo": "Sem lançamento de recebíveis, previsão de caixa do 1º trimestre fica cega (R$ 185 mil pendentes de classificação).",
                    },
                ],
                "funcionarios": [
                    {
                        "nome": "Dr. Marcus",
                        "setor_id": "prazos",
                        "setor": "Prazos e Memoriais",
                        "cargo": "Coordenador Jurídico",
                        "entregue_pct": 92,
                        "no_prazo_pct": 95,
                        "abertas": 14,
                        "vencidas": 1,
                        "retrabalho_pct": 4,
                        "tendencia": "estavel",
                        "pontos_fortes": ["Alta consistência técnica em revisões", "Condução objetiva da daily"],
                        "atencao": ["Sobrecarga acumulando revisão de Prazos e Acordos"],
                        "sugestao_lider": "Delegar primeira revisão dos memoriais simples para os advogados/estagiários.",
                        "nota_ceo": "Acompanhar carga semanal para evitar gargalo na revisão final.",
                    },
                    {
                        "nome": "Dr. Matheus",
                        "setor_id": "execucao",
                        "setor": "Execuções e Cálculos",
                        "cargo": "Advogado Líder",
                        "entregue_pct": 70,
                        "no_prazo_pct": 74,
                        "abertas": 26,
                        "vencidas": 8,
                        "retrabalho_pct": 14,
                        "tendencia": "caiu",
                        "pontos_fortes": ["Domínio técnico de liquidação e coletivas"],
                        "atencao": ["Fila de cálculos cresceu nas últimas 2 semanas", "Cards concluídos sem baixa no Juridiq"],
                        "sugestao_lider": "Quebrar liquidações grandes em subtarefas semanais e revisar distribuição com estagiários.",
                        "nota_ceo": "Conversar 1:1 para destravar alvarás prioritários (R$ 4,4 mi) antes do recesso.",
                    },
                    {
                        "nome": "Dra. Lara",
                        "setor_id": "controladoria",
                        "setor": "Controladoria",
                        "cargo": "Coordenadora",
                        "entregue_pct": 94,
                        "no_prazo_pct": 96,
                        "abertas": 18,
                        "vencidas": 1,
                        "retrabalho_pct": 3,
                        "tendencia": "subiu",
                        "pontos_fortes": ["Zero prazo perdido", "Alta disciplina nos checklists de protocolo"],
                        "atencao": ["Acúmulo de demandas do Sucesso do Cliente em dias de audiência cheia"],
                        "sugestao_lider": "Manter delegação das INFs de rotina para Andréa com validação por amostragem.",
                        "nota_ceo": "Referência de execução do Método MA na equipe.",
                    },
                    {
                        "nome": "Dra. Yasmin",
                        "setor_id": "prazos",
                        "setor": "Prazos e Memoriais",
                        "cargo": "Advogada",
                        "entregue_pct": 85,
                        "no_prazo_pct": 89,
                        "abertas": 16,
                        "vencidas": 2,
                        "retrabalho_pct": 11,
                        "tendencia": "subiu",
                        "pontos_fortes": ["Evolução consistente nas manifestações ao laudo"],
                        "atencao": ["2 devoluções recentes por impugnação incompleta de documentos"],
                        "sugestao_lider": "Aplicar checklist do Método MA antes de salvar a versão _rev.",
                        "nota_ceo": "Boa curva de evolução; pronta para assumir recursos de maior complexidade.",
                    },
                    {
                        "nome": "Gilberto",
                        "setor_id": "comercial",
                        "setor": "Comercial",
                        "cargo": "Head Comercial",
                        "entregue_pct": 79,
                        "no_prazo_pct": 82,
                        "abertas": 12,
                        "vencidas": 2,
                        "retrabalho_pct": 10,
                        "tendencia": "estavel",
                        "pontos_fortes": ["Boa taxa de agendamento na qualificação (CHECK 1)"],
                        "atencao": ["Acúmulo de SDR atrasa follow-up de propostas abertas"],
                        "sugestao_lider": "Bloquear janela fixa diária de 1h só para retornos de proposta no Kommo.",
                        "nota_ceo": "Priorizar contratação de SDR para destravar meta de contratos de 2027.",
                    },
                    {
                        "nome": "Lucas",
                        "setor_id": "financeiro",
                        "setor": "Financeiro e Administrativo",
                        "cargo": "Coordenador Adm-Financeiro",
                        "entregue_pct": 84,
                        "no_prazo_pct": 88,
                        "abertas": 11,
                        "vencidas": 2,
                        "retrabalho_pct": 6,
                        "tendencia": "estavel",
                        "pontos_fortes": ["Rigor no CHECK REPASSE e organização de comprovantes"],
                        "atencao": ["Classificação pendente de créditos sem área no extrato"],
                        "sugestao_lider": "Fechar conciliação de áreas toda sexta para não acumular no dia 25.",
                        "nota_ceo": "Alinhar lançamento dos recebíveis futuros para relatório mensal do CEO.",
                    },
                ],
            },
        ),
    ]


def main() -> None:
    url = os.environ.get("DATABASE_URL")
    if not url or ("127.0.0.1" not in url and "localhost" not in url):
        sys.exit("seed_snapshots_dev.py so roda em localhost/127.0.0.1.")

    snapshots = _montar_snapshots()
    with psycopg.connect(url) as conn:
        for chave, restrito_ceo, contem_rs, payload in snapshots:
            conn.execute(
                """
                INSERT INTO snapshots_dados (chave, payload, restrito_ceo, contem_rs, gerado_em, atualizado_em)
                VALUES (%s, %s, %s, %s, NOW(), NOW())
                ON CONFLICT (chave) DO UPDATE SET
                    payload = EXCLUDED.payload,
                    restrito_ceo = EXCLUDED.restrito_ceo,
                    contem_rs = EXCLUDED.contem_rs,
                    gerado_em = NOW(),
                    atualizado_em = NOW()
                """,
                (chave, Jsonb(payload), restrito_ceo, contem_rs),
            )
    print("Snapshots carregados:", ", ".join(s[0] for s in snapshots))


if __name__ == "__main__":
    main()