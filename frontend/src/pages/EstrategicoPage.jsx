import { useCallback, useEffect, useMemo, useState } from 'react';
import { apiFetch } from '../api';
import { useRealtime } from '../hooks/useRealtime';

const SAUDE_STYLE = {
  ok: { label: 'Saudável', bg: 'var(--ok-bg)', color: 'var(--ok)' },
  atencao: { label: 'Atenção', bg: 'var(--warn-bg)', color: 'var(--warn)' },
  critico: { label: 'Crítico', bg: 'var(--bad-bg)', color: 'var(--bad)' },
};

const SEV_STYLE = {
  alta: { label: 'Prioridade alta', bg: 'var(--bad-bg)', color: 'var(--bad)' },
  media: { label: 'Prioridade média', bg: 'var(--warn-bg)', color: 'var(--warn)' },
  baixa: { label: 'Monitorar', bg: 'var(--info-bg)', color: 'var(--info)' },
};

const TEND_STYLE = {
  subiu: { label: '↑ Em alta', bg: 'var(--ok-bg)', color: 'var(--ok)' },
  estavel: { label: '→ Estável', bg: 'var(--surface-2)', color: 'var(--muted)' },
  caiu: { label: '↓ Em queda', bg: 'var(--bad-bg)', color: 'var(--bad)' },
};

const VISAO_LABEL = {
  global: 'Visão global do escritório (CEO)',
  coordenacao: 'Visão estratégica da coordenação',
  setor: 'Visão estratégica do setor',
};

const EVENTOS_ESTRATEGICO = new Set([
  'estrategico',
  'projetos',
  'checkins',
  'problemas',
  'esteira',
]);

const STATUS_RT = {
  conectado: { label: 'Ao vivo', dot: 'var(--ok)', bg: 'var(--ok-bg)', color: 'var(--ok)' },
  conectando: { label: 'Conectando…', dot: 'var(--warn)', bg: 'var(--warn-bg)', color: 'var(--warn)' },
  reconectando: { label: 'Reconectando…', dot: 'var(--warn)', bg: 'var(--warn-bg)', color: 'var(--warn)' },
  desconectado: { label: 'Offline', dot: 'var(--muted)', bg: 'var(--surface-2)', color: 'var(--muted)' },
};

function BarraProgresso({ valor, cor = 'var(--brand)' }) {
  const pct = Math.max(0, Math.min(100, Number(valor) || 0));
  return (
    <div className="w-full h-2 rounded-full bg-[var(--surface-2)] overflow-hidden">
      <div
        className="h-full rounded-full transition-all duration-300"
        style={{ width: `${pct}%`, backgroundColor: cor }}
      />
    </div>
  );
}

export default function EstrategicoPage() {
  const [dados, setDados] = useState(null);
  const [erro, setErro] = useState('');
  const [carregando, setCarregando] = useState(true);
  const [atualizando, setAtualizando] = useState(false);
  const [claudeAtivo, setClaudeAtivo] = useState(false);
  const [reanalisando, setReanalisando] = useState(false);
  const [avisoIa, setAvisoIa] = useState('');

  const [aba, setAba] = useState('cruzamentos');
  const [filtroSetor, setFiltroSetor] = useState('todos');
  const [filtroSev, setFiltroSev] = useState('todas');
  const [buscaPessoa, setBuscaPessoa] = useState('');
  const [ordemPessoa, setOrdemPessoa] = useState('vencidas');
  const [pessoaAberta, setPessoaAberta] = useState(null);

  const carregar = useCallback(async (silencioso = false) => {
    if (silencioso) {
      setAtualizando(true);
    } else {
      setCarregando(true);
      setErro('');
    }
    try {
      const res = await apiFetch('/privado/painel-estrategico.json');
      setDados(res);
      setErro('');
    } catch (err) {
      if (!silencioso) {
        setErro(err.message || 'Não foi possível carregar o Painel Estratégico.');
      }
    } finally {
      setCarregando(false);
      setAtualizando(false);
    }
  }, []);

  useEffect(() => {
    carregar(false);
  }, [carregar]);

  useEffect(() => {
    let ativo = true;
    apiFetch('/api/estrategico/status')
      .then((st) => {
        if (ativo) setClaudeAtivo(Boolean(st?.claude_ativo));
      })
      .catch(() => {});
    return () => {
      ativo = false;
    };
  }, []);

  async function handleReanalisar() {
    setReanalisando(true);
    setAvisoIa('');
    try {
      const res = await apiFetch('/api/estrategico/reanalisar', {
        method: 'POST',
        body: {},
      });
      setAvisoIa(`Análise atualizada com ${res.modelo} às ${(res.gerado_em || '').slice(11, 16)}.`);
      await carregar(true);
    } catch (err) {
      setAvisoIa(err.message || 'Não foi possível reanalisar agora.');
    } finally {
      setReanalisando(false);
    }
  }
  const { status: statusRealtime } = useRealtime((ev) => {
    const ehSnapshot = ev.tipo === 'snapshot' && ev.chave === 'painel-estrategico';
    if (ehSnapshot || EVENTOS_ESTRATEGICO.has(ev.tipo)) {
      carregar(true);
    }
  });

  const setores = dados?.setores || [];
  const cruzamentos = dados?.cruzamentos || [];
  const funcionarios = dados?.funcionarios || [];
  const escopo = dados?.escopo || {};
  const aoVivo = dados?.ao_vivo || null;

  const resumoKpis = useMemo(() => {
    const totalVencidas = setores.reduce((acc, s) => acc + (s.kpis?.vencidas || 0), 0);
    const totalAbertas = setores.reduce((acc, s) => acc + (s.kpis?.abertas || 0), 0);
    const mediaNoPrazo = setores.length
      ? Math.round(setores.reduce((acc, s) => acc + (s.kpis?.no_prazo_pct || 0), 0) / setores.length)
      : 0;
    const criticos = cruzamentos.filter((c) => c.severidade === 'alta').length;
    return { totalVencidas, totalAbertas, mediaNoPrazo, criticos };
  }, [setores, cruzamentos]);

  const cruzamentosFiltrados = useMemo(() => {
    return cruzamentos.filter((c) => {
      if (filtroSev !== 'todas' && c.severidade !== filtroSev) return false;
      if (filtroSetor !== 'todos' && !(c.setores_ids || []).includes(filtroSetor)) return false;
      return true;
    });
  }, [cruzamentos, filtroSev, filtroSetor]);

  const setoresFiltrados = useMemo(() => {
    if (filtroSetor === 'todos') return setores;
    return setores.filter((s) => s.id === filtroSetor);
  }, [setores, filtroSetor]);

  const funcionariosFiltrados = useMemo(() => {
    const q = buscaPessoa.trim().toLowerCase();
    const lista = funcionarios.filter((f) => {
      if (filtroSetor !== 'todos' && f.setor_id !== filtroSetor) return false;
      if (!q) return true;
      return (
        (f.nome || '').toLowerCase().includes(q) ||
        (f.cargo || '').toLowerCase().includes(q) ||
        (f.setor || '').toLowerCase().includes(q)
      );
    });
    return [...lista].sort((a, b) => {
      if (ordemPessoa === 'vencidas') return (b.vencidas || 0) - (a.vencidas || 0);
      if (ordemPessoa === 'entrega_asc') return (a.entregue_pct || 0) - (b.entregue_pct || 0);
      if (ordemPessoa === 'retrabalho') return (b.retrabalho_pct || 0) - (a.retrabalho_pct || 0);
      return (a.nome || '').localeCompare(b.nome || '');
    });
  }, [funcionarios, filtroSetor, buscaPessoa, ordemPessoa]);

  if (carregando) {
    return <div className="ma-card text-sm text-ma-muted">Carregando análises estratégicas…</div>;
  }

  if (erro) {
    return (
      <div className="ma-card text-sm">
        <b className="text-ma-brand">Painel Estratégico indisponível:</b> {erro}
      </div>
    );
  }

  return (
    <div className="space-y-5">
      {/* Faixa de escopo e atualização */}
      <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-ma-muted">
        <div className="flex flex-wrap items-center gap-2">
          <span className="px-2.5 py-1 rounded-full font-semibold bg-[var(--surface)] border border-[var(--line)] text-[var(--fg)]">
            {VISAO_LABEL[escopo.visao] || 'Visão estratégica'}
          </span>
          {escopo.pode_ver_rs && (
            <span
              className="px-2.5 py-1 rounded-full font-semibold"
              style={{ background: 'var(--ok-bg)', color: 'var(--ok)' }}
            >
              Indicadores em R$ liberados
            </span>
          )}
          {(() => {
            const st = STATUS_RT[statusRealtime] || STATUS_RT.desconectado;
            return (
              <span
                className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full font-semibold"
                style={{ background: st.bg, color: st.color }}
              >
                <span
                  className="w-2 h-2 rounded-full inline-block"
                  style={{ background: st.dot }}
                />
                {atualizando ? 'Atualizando…' : st.label}
              </span>
            );
          })()}
        </div>

        <div className="flex items-center gap-2">
          <span>
            {dados.fonte}
            {dados.gerado_em ? ` · Atualizado em ${dados.gerado_em.replace('T', ' ')}` : ''}
          </span>
          <button
            type="button"
            onClick={() => carregar(true)}
            disabled={atualizando}
            className="px-2.5 py-1 rounded-md border border-[var(--line)] bg-white text-[var(--fg)] font-semibold cursor-pointer hover:border-ma-brand disabled:opacity-50"
          >
            Atualizar
          </button>
          {escopo.visao === 'global' && (
            <button
              type="button"
              onClick={handleReanalisar}
              disabled={reanalisando || !claudeAtivo}
              title={
                claudeAtivo
                  ? 'Gera nova análise estratégica via Claude API usando dados ao vivo'
                  : 'Aguardando configuração da ANTHROPIC_API_KEY no servidor'
              }
              className="px-2.5 py-1 rounded-md border border-ma-brand bg-ma-brand text-white font-semibold cursor-pointer disabled:opacity-50"
            >
              {reanalisando ? 'Analisando com IA…' : 'Reanalisar com IA'}
            </button>
          )}
          {avisoIa && (
        <div className="rounded-lg px-3 py-2 text-xs bg-[var(--surface)] border border-[var(--line)] text-[var(--fg)]">
          {avisoIa}
        </div>
      )}
        </div>
      </div>

      {/* Resumo executivo + bloco exclusivo do CEO */}
      {(dados.resumo_executivo || dados.resumo_ceo) && (
        <section className="ma-card space-y-2.5">
          {dados.resumo_executivo && (
            <div>
              <div className="text-[11px] font-bold uppercase tracking-wider text-ma-brand">
                Síntese estratégica
              </div>
              <p className="text-sm mt-1 leading-relaxed">{dados.resumo_executivo}</p>
            </div>
          )}
          {dados.resumo_ceo && (
            <div className="rounded-lg p-3 text-sm bg-[var(--bad-bg)] border border-[var(--line)]">
              <b className="text-ma-brand block text-xs uppercase tracking-wider mb-0.5">
                Nota reservada ao CEO
              </b>
              <span>{dados.resumo_ceo}</span>
            </div>
          )}
        </section>
      )}

      {/* KPIs do recorte visível */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
        <div className={`ma-tile ${resumoKpis.criticos > 0 ? 'alert' : ''}`}>
          <div className="n">{resumoKpis.criticos}</div>
          <div className="text-xs text-ma-muted mt-1">cruzamentos de alta prioridade</div>
        </div>
        <div className={`ma-tile ${resumoKpis.totalVencidas > 10 ? 'alert' : ''}`}>
          <div className="n">{resumoKpis.totalVencidas}</div>
          <div className="text-xs text-ma-muted mt-1">
            tarefas vencidas (de {resumoKpis.totalAbertas} abertas)
          </div>
        </div>
        <div className="ma-tile">
          <div className="n">{resumoKpis.mediaNoPrazo}%</div>
          <div className="text-xs text-ma-muted mt-1">média de entregas no prazo</div>
        </div>
        <div className="ma-tile">
          <div className="n">{funcionarios.length}</div>
          <div className="text-xs text-ma-muted mt-1">
            pessoas em {setores.length} {setores.length === 1 ? 'setor' : 'setores'}
          </div>
        </div>
      </div>

      {/* Pulso operacional ao vivo (PostgreSQL) */}
      {aoVivo && (
        <section className="ma-card space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="text-[11px] font-bold uppercase tracking-wider text-ma-brand">
              Pulso operacional ao vivo (banco em tempo real)
            </div>
            <span className="text-[11px] text-ma-muted">
              Consulta direta às {(aoVivo.calculado_em || '').slice(11, 19) || 'agora'}
            </span>
          </div>

          <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 text-center">
            <div className="rounded-lg p-2.5 bg-[var(--surface)] border border-[var(--line)]">
              <div className="text-lg font-bold tabular-nums">{aoVivo.projetos_ativos}</div>
              <div className="text-[11px] text-ma-muted">
                Projetos ativos
                {aoVivo.projetos_atrasados > 0 && (
                  <b className="text-[var(--bad)]"> ({aoVivo.projetos_atrasados} atrasados)</b>
                )}
              </div>
            </div>
            <div className="rounded-lg p-2.5 bg-[var(--surface)] border border-[var(--line)]">
              <div
                className="text-lg font-bold tabular-nums"
                style={{ color: aoVivo.problemas_alta > 0 ? 'var(--bad)' : 'var(--fg)' }}
              >
                {aoVivo.problemas_abertos}
              </div>
              <div className="text-[11px] text-ma-muted">
                Problemas abertos
                {aoVivo.problemas_alta > 0 && (
                  <b className="text-[var(--bad)]"> ({aoVivo.problemas_alta} alta)</b>
                )}
              </div>
            </div>
            <div className="rounded-lg p-2.5 bg-[var(--surface)] border border-[var(--line)]">
              <div
                className="text-lg font-bold tabular-nums"
                style={{ color: aoVivo.travas_7d > 0 ? 'var(--warn)' : 'var(--fg)' }}
              >
                {aoVivo.travas_7d}
              </div>
              <div className="text-[11px] text-ma-muted">Travas em check-ins (7d)</div>
            </div>
            <div className="rounded-lg p-2.5 bg-[var(--surface)] border border-[var(--line)]">
              <div className="text-lg font-bold tabular-nums">{aoVivo.checkins_hoje}</div>
              <div className="text-[11px] text-ma-muted">Check-ins hoje</div>
            </div>
          </div>

          {(aoVivo.ultimas_travas?.length > 0 || aoVivo.ultimos_problemas?.length > 0) && (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs pt-1">
              {aoVivo.ultimas_travas?.length > 0 && (
                <div className="rounded-lg bg-[var(--surface)] border border-[var(--line)] p-3 space-y-1.5">
                  <div className="font-bold text-[var(--warn)]">Últimas travas relatadas</div>
                  <ul className="space-y-1">
                    {aoVivo.ultimas_travas.map((t, i) => (
                      <li key={i}>
                        <b>{t.pessoa}</b>
                        {t.setor ? ` (${t.setor})` : ''}: {t.trava}
                      </li>
                    ))}
                  </ul>
                </div>
              )}
              {aoVivo.ultimos_problemas?.length > 0 && (
                <div className="rounded-lg bg-[var(--surface)] border border-[var(--line)] p-3 space-y-1.5">
                  <div className="font-bold text-[var(--bad)]">Problemas abertos recentes</div>
                  <ul className="space-y-1">
                    {aoVivo.ultimos_problemas.map((p, i) => (
                      <li key={i}>
                        <b>{p.onde || p.pessoa}</b> [{p.gravidade}]: {p.texto}
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          )}
        </section>
      )}

      {/* Barra de abas + filtro global por setor */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[var(--line)] pb-3">
        <div className="flex flex-wrap gap-2">
          {[
            ['cruzamentos', `Cruzamentos (${cruzamentos.length})`],
            ['setores', `Setores (${setores.length})`],
            ['funcionarios', `Funcionários (${funcionarios.length})`],
          ].map(([id, label]) => {
            const ativo = aba === id;
            return (
              <button
                key={id}
                type="button"
                onClick={() => setAba(id)}
                className={`px-3.5 py-1.5 rounded-full text-xs font-semibold cursor-pointer border transition-colors ${
                  ativo
                    ? 'bg-ma-brand text-white border-ma-brand'
                    : 'bg-white text-[var(--fg)] border-[var(--line)] hover:border-ma-brand'
                }`}
              >
                {label}
              </button>
            );
          })}
        </div>

        {setores.length > 1 && (
          <div className="flex items-center gap-2 text-xs">
            <label htmlFor="est-setor" className="text-ma-muted font-semibold">
              Setor:
            </label>
            <select
              id="est-setor"
              value={filtroSetor}
              onChange={(e) => setFiltroSetor(e.target.value)}
              className="bg-white border border-[var(--line)] rounded-lg px-2.5 py-1.5 text-xs text-[var(--fg)]"
            >
              <option value="todos">Todos os setores ({setores.length})</option>
              {setores.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.nome}
                </option>
              ))}
            </select>
          </div>
        )}
      </div>

      {/* ABA 1: CRUZAMENTOS E GARGALOS */}
      {aba === 'cruzamentos' && (
        <div className="space-y-3">
          <div className="flex flex-wrap items-center gap-2 text-xs">
            <span className="text-ma-muted font-semibold">Severidade:</span>
            {[
              ['todas', 'Todas'],
              ['alta', 'Alta'],
              ['media', 'Média'],
              ['baixa', 'Monitorar'],
            ].map(([val, lbl]) => (
              <button
                key={val}
                type="button"
                onClick={() => setFiltroSev(val)}
                className={`px-2.5 py-1 rounded-md border cursor-pointer ${
                  filtroSev === val
                    ? 'bg-[var(--side)] text-white border-[var(--side)]'
                    : 'bg-white text-[var(--fg)] border-[var(--line)]'
                }`}
              >
                {lbl}
              </button>
            ))}
          </div>

          {cruzamentosFiltrados.length === 0 ? (
            <div className="ma-card text-sm text-ma-muted">
              Nenhum cruzamento encontrado para os filtros selecionados.
            </div>
          ) : (
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
              {cruzamentosFiltrados.map((c) => {
                const sev = SEV_STYLE[c.severidade] || SEV_STYLE.media;
                return (
                  <article key={c.id || c.titulo} className="ma-card flex flex-col justify-between gap-3">
                    <div className="space-y-2">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span
                          className="px-2.5 py-0.5 rounded-full text-[11px] font-bold"
                          style={{ background: sev.bg, color: sev.color }}
                        >
                          {sev.label}
                        </span>
                        <div className="flex flex-wrap gap-1.5">
                          {(c.setores || []).map((st) => (
                            <span
                              key={st}
                              className="px-2 py-0.5 rounded-md text-[11px] bg-[var(--surface)] border border-[var(--line)] text-ma-muted"
                            >
                              {st}
                            </span>
                          ))}
                          {c.restrito_ceo && (
                            <span className="px-2 py-0.5 rounded-md text-[11px] font-bold bg-[var(--side)] text-white">
                              Só CEO
                            </span>
                          )}
                        </div>
                      </div>

                      <h3 className="font-serif-ma text-lg font-semibold leading-snug">{c.titulo}</h3>

                      {c.evidencias?.length > 0 && (
                        <ul className="list-disc pl-5 text-xs space-y-1 text-[var(--fg)]">
                          {c.evidencias.map((ev, i) => (
                            <li key={i}>{ev}</li>
                          ))}
                        </ul>
                      )}
                    </div>

                    {c.acao_sugerida && (
                      <div className="rounded-lg bg-[var(--surface)] border border-[var(--line)] p-2.5 text-xs">
                        <b className="text-ma-brand">Ação recomendada: </b>
                        <span>{c.acao_sugerida}</span>
                      </div>
                    )}
                  </article>
                );
              })}
            </div>
          )}
        </div>
      )}

      {/* ABA 2: ANÁLISE POR SETOR */}
      {aba === 'setores' && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          {setoresFiltrados.map((s) => {
            const saude = SAUDE_STYLE[s.saude] || SAUDE_STYLE.atencao;
            const k = s.kpis || {};
            return (
              <section key={s.id} className="ma-card space-y-3">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <h3 className="font-serif-ma text-lg font-semibold leading-tight">{s.nome}</h3>
                    {s.lider && (
                      <div className="text-xs text-ma-muted mt-0.5">Responsável: {s.lider}</div>
                    )}
                  </div>
                  <div className="flex items-center gap-2 shrink-0">
                    {typeof s.score === 'number' && (
                      <span className="font-serif-ma text-xl font-bold tabular-nums">{s.score}</span>
                    )}
                    <span
                      className="px-2.5 py-0.5 rounded-full text-[11px] font-bold"
                      style={{ background: saude.bg, color: saude.color }}
                    >
                      {saude.label}
                    </span>
                  </div>
                </div>

                {/* Indicadores visuais do setor */}
                <div className="grid grid-cols-3 gap-2 text-center bg-[var(--surface)] rounded-lg p-2.5 border border-[var(--line)]">
                  <div>
                    <div className="text-base font-bold tabular-nums">{k.abertas ?? 0}</div>
                    <div className="text-[11px] text-ma-muted">Abertas</div>
                  </div>
                  <div>
                    <div
                      className="text-base font-bold tabular-nums"
                      style={{ color: (k.vencidas || 0) > 5 ? 'var(--bad)' : 'var(--fg)' }}
                    >
                      {k.vencidas ?? 0}
                    </div>
                    <div className="text-[11px] text-ma-muted">Vencidas</div>
                  </div>
                  <div>
                    <div className="text-base font-bold tabular-nums">{k.retrabalho_pct ?? 0}%</div>
                    <div className="text-[11px] text-ma-muted">Retrabalho</div>
                  </div>
                </div>

                <div className="space-y-2 text-xs">
                  <div>
                    <div className="flex justify-between mb-1">
                      <span className="text-ma-muted">Entregas concluídas</span>
                      <b className="tabular-nums">{k.entregue_pct ?? 0}%</b>
                    </div>
                    <BarraProgresso valor={k.entregue_pct} cor="var(--info)" />
                  </div>
                  <div>
                    <div className="flex justify-between mb-1">
                      <span className="text-ma-muted">Entregas no prazo</span>
                      <b className="tabular-nums">{k.no_prazo_pct ?? 0}%</b>
                    </div>
                    <BarraProgresso
                      valor={k.no_prazo_pct}
                      cor={(k.no_prazo_pct || 0) >= 85 ? 'var(--ok)' : 'var(--warn)'}
                    />
                  </div>
                </div>

                {s.analise && <p className="text-xs leading-relaxed text-[var(--fg)]">{s.analise}</p>}

                {s.acoes?.length > 0 && (
                  <div className="text-xs space-y-1">
                    <div className="font-bold text-ma-muted uppercase text-[10px] tracking-wider">
                      Próximas ações
                    </div>
                    <ul className="list-disc pl-4 space-y-0.5">
                      {s.acoes.map((a, i) => (
                        <li key={i}>{a}</li>
                      ))}
                    </ul>
                  </div>
                )}

                {s.nota_ceo && (
                  <div className="rounded-lg bg-[var(--bad-bg)] p-2.5 text-xs border border-[var(--line)]">
                    <b className="text-ma-brand">Visão CEO: </b>
                    <span>{s.nota_ceo}</span>
                  </div>
                )}
              </section>
            );
          })}
        </div>
      )}

      {/* ABA 3: ANÁLISE POR FUNCIONÁRIO */}
      {aba === 'funcionarios' && (
        <div className="space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <input
              type="search"
              value={buscaPessoa}
              onChange={(e) => setBuscaPessoa(e.target.value)}
              placeholder="Buscar por nome, cargo ou setor…"
              className="bg-white border border-[var(--line)] rounded-lg px-3 py-1.5 text-xs w-full sm:w-72"
            />
            <div className="flex items-center gap-2 text-xs">
              <label htmlFor="est-ordem" className="text-ma-muted font-semibold">
                Ordenar por:
              </label>
              <select
                id="est-ordem"
                value={ordemPessoa}
                onChange={(e) => setOrdemPessoa(e.target.value)}
                className="bg-white border border-[var(--line)] rounded-lg px-2.5 py-1.5 text-xs"
              >
                <option value="vencidas">Mais vencidas</option>
                <option value="entrega_asc">Menor % entrega</option>
                <option value="retrabalho">Maior retrabalho</option>
                <option value="nome">Ordem alfabética</option>
              </select>
            </div>
          </div>

          <div className="space-y-2.5">
            {funcionariosFiltrados.map((f) => {
              const tend = TEND_STYLE[f.tendencia] || TEND_STYLE.estavel;
              const aberto = pessoaAberta === f.nome;
              return (
                <div key={f.nome} className="ma-card p-0 overflow-hidden">
                  <button
                    type="button"
                    onClick={() => setPessoaAberta(aberto ? null : f.nome)}
                    className="w-full text-left p-4 flex flex-wrap items-center justify-between gap-3 cursor-pointer bg-transparent border-0"
                  >
                    <div>
                      <div className="font-semibold text-sm flex flex-wrap items-center gap-2">
                        <span>{f.nome}</span>
                        <span
                          className="px-2 py-0.5 rounded-full text-[11px] font-semibold"
                          style={{ background: tend.bg, color: tend.color }}
                        >
                          {tend.label}
                        </span>
                      </div>
                      <div className="text-xs text-ma-muted mt-0.5">
                        {f.cargo} · {f.setor}
                      </div>
                    </div>

                    <div className="flex flex-wrap items-center gap-4 text-xs tabular-nums">
                      <div className="text-center">
                        <div className="font-bold">{f.entregue_pct ?? 0}%</div>
                        <div className="text-[10px] text-ma-muted">Entrega</div>
                      </div>
                      <div className="text-center">
                        <div className="font-bold">{f.no_prazo_pct ?? 0}%</div>
                        <div className="text-[10px] text-ma-muted">No prazo</div>
                      </div>
                      <div className="text-center">
                        <div className="font-bold">{f.abertas ?? 0}</div>
                        <div className="text-[10px] text-ma-muted">Abertas</div>
                      </div>
                      <div className="text-center">
                        <div
                          className="font-bold"
                          style={{ color: (f.vencidas || 0) >= 3 ? 'var(--bad)' : 'var(--fg)' }}
                        >
                          {f.vencidas ?? 0}
                        </div>
                        <div className="text-[10px] text-ma-muted">Vencidas</div>
                      </div>
                      <div className="text-center">
                        <div className="font-bold">{f.retrabalho_pct ?? 0}%</div>
                        <div className="text-[10px] text-ma-muted">Retrabalho</div>
                      </div>
                      <span className="text-ma-brand font-bold">{aberto ? '▲' : '▼'}</span>
                    </div>
                  </button>

                  {aberto && (
                    <div className="px-4 pb-4 pt-3 border-t border-[var(--line)] bg-[var(--surface)]/60 space-y-3 text-xs">
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                        <div className="bg-white rounded-lg p-3 border border-[var(--line)]">
                          <div className="font-bold text-[var(--ok)] mb-1">Pontos fortes</div>
                          <ul className="list-disc pl-4 space-y-1">
                            {(f.pontos_fortes || []).map((p, i) => (
                              <li key={i}>{p}</li>
                            ))}
                          </ul>
                        </div>
                        <div className="bg-white rounded-lg p-3 border border-[var(--line)]">
                          <div className="font-bold text-[var(--warn)] mb-1">Pontos de atenção</div>
                          <ul className="list-disc pl-4 space-y-1">
                            {(f.atencao || []).map((p, i) => (
                              <li key={i}>{p}</li>
                            ))}
                          </ul>
                        </div>
                      </div>

                      {f.sugestao_lider && (
                        <div className="bg-white rounded-lg p-3 border border-[var(--line)]">
                          <b className="text-ma-brand">Sugestão de condução (gestão): </b>
                          <span>{f.sugestao_lider}</span>
                        </div>
                      )}

                      {f.nota_ceo && (
                        <div className="rounded-lg p-3 bg-[var(--bad-bg)] border border-[var(--line)]">
                          <b className="text-ma-brand">Nota reservada ao CEO: </b>
                          <span>{f.nota_ceo}</span>
                        </div>
                      )}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}