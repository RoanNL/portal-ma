import { useCallback, useEffect, useMemo, useState } from 'react';
import { ExternalLink, Plus, RefreshCw, Bot, CheckCircle2, RotateCcw } from 'lucide-react';
import { apiFetch } from '../api';
import { useRealtime } from '../hooks/useRealtime';

const STATUS_META = {
  aguardando_validacao: { label: 'Aguardando validação', bg: 'var(--warn-bg)', color: 'var(--warn)' },
  ajuste_solicitado: { label: 'Ajuste solicitado', bg: 'var(--bad-bg)', color: 'var(--bad)' },
  em_andamento: { label: 'Em andamento', bg: 'var(--info-bg)', color: 'var(--info)' },
  a_fazer: { label: 'A fazer', bg: 'var(--surface-2)', color: 'var(--fg)' },
  aprovado: { label: 'Aprovado', bg: 'var(--ok-bg)', color: 'var(--ok)' },
  concluido: { label: 'Concluído', bg: 'var(--ok-bg)', color: 'var(--ok)' },
  arquivado: { label: 'Arquivado', bg: 'var(--surface-2)', color: 'var(--muted)' },
};

const PRIORIDADE_META = {
  alta: { label: 'Alta', bg: 'var(--bad-bg)', color: 'var(--bad)' },
  media: { label: 'Média', bg: 'var(--warn-bg)', color: 'var(--warn)' },
  baixa: { label: 'Baixa', bg: 'var(--surface-2)', color: 'var(--muted)' },
};

const CATEGORIA_LABEL = {
  tema: 'Tema / Pauta',
  criativo: 'Criativo',
  campanha: 'Campanha',
  tarefa: 'Tarefa',
  automacao: 'Automação',
  proposta: 'Proposta',
  followup: 'Follow-up',
  aprovacao: 'Aprovação',
  pagamento: 'Pagamento',
  rotina: 'Rotina',
};

const CATEGORIAS_PADRAO = {
  marketing: ['tema', 'criativo', 'campanha', 'tarefa', 'automacao'],
  comercial: ['tarefa', 'proposta', 'followup', 'campanha', 'automacao'],
  financeiro: ['tarefa', 'aprovacao', 'pagamento', 'rotina', 'automacao'],
};

const PLACEHOLDER_TITULO = {
  marketing: 'Ex.: Carrossel — Estabilidade após acidente de trabalho',
  comercial: 'Ex.: Enviar proposta revisada para lead qualificado',
  financeiro: 'Ex.: Validar repasse de fornecedor / nota fiscal',
};

export default function OperacaoSetorView({
  setor,
  tituloBanner,
  descricaoBanner,
  categoriaInicial = 'tarefa',
}) {
  const [dados, setDados] = useState(null);
  const [erro, setErro] = useState('');
  const [carregando, setCarregando] = useState(true);
  const [atualizando, setAtualizando] = useState(false);
  const [aviso, setAviso] = useState({ tipo: '', texto: '' });

  // Filtros
  const [filtroStatus, setFiltroStatus] = useState('todos');
  const [filtroCategoria, setFiltroCategoria] = useState('todas');
  const [filtroOrigem, setFiltroOrigem] = useState('todas');
  const [busca, setBusca] = useState('');

  // Formulário de criação
  const [formAberto, setFormAberto] = useState(false);
  const [salvando, setSalvando] = useState(false);
  const [novo, setNovo] = useState({
    titulo: '',
    categoria: categoriaInicial,
    prioridade: 'media',
    status: 'a_fazer',
    responsavel: '',
    prazo: '',
    link_externo: '',
    descricao: '',
  });

  // Validação (pedir ajuste inline)
  const [ajusteAbertoId, setAjusteAbertoId] = useState(null);
  const [feedbackAjuste, setFeedbackAjuste] = useState('');
  const [processandoId, setProcessandoId] = useState('');

  const carregar = useCallback(
    async (silencioso = false) => {
      if (silencioso) {
        setAtualizando(true);
      } else {
        setCarregando(true);
        setErro('');
      }
      try {
        const res = await apiFetch(`/privado/operacao/${setor}.json`);
        setDados(res);
        setErro('');
      } catch (err) {
        if (!silencioso) {
          setErro(err.message || 'Não foi possível carregar os itens deste setor.');
        }
      } finally {
        setCarregando(false);
        setAtualizando(false);
      }
    },
    [setor]
  );

  useEffect(() => {
    carregar(false);
  }, [carregar]);

  const { status: statusRealtime } = useRealtime((ev) => {
    if (ev.tipo === `operacao:${setor}`) {
      carregar(true);
    }
  });

  const categorias = dados?.categorias || CATEGORIAS_PADRAO[setor] || ['tarefa'];
  const podeValidar = Boolean(dados?.pode_validar);
  const resumo = dados?.resumo || {};
  const itens = dados?.itens || [];

  const itensFiltrados = useMemo(() => {
    const q = busca.trim().toLowerCase();
    return itens.filter((item) => {
      if (filtroStatus === 'validacao' && item.status !== 'aguardando_validacao') return false;
      if (filtroStatus === 'abertos' && !['a_fazer', 'em_andamento'].includes(item.status)) {
        return false;
      }
      if (filtroStatus === 'ajustes' && item.status !== 'ajuste_solicitado') return false;
      if (filtroStatus === 'aprovados' && !['aprovado', 'concluido'].includes(item.status)) {
        return false;
      }
      if (filtroCategoria !== 'todas' && item.categoria !== filtroCategoria) return false;
      if (filtroOrigem !== 'todas' && item.origem !== filtroOrigem) return false;
      if (!q) return true;
      return `${item.titulo} ${item.descricao} ${item.responsavel} ${item.criado_por} ${item.categoria}`
        .toLowerCase()
        .includes(q);
    });
  }, [itens, filtroStatus, filtroCategoria, filtroOrigem, busca]);

  async function handleCriar(e) {
    e.preventDefault();
    setSalvando(true);
    setAviso({ tipo: '', texto: '' });
    try {
      await apiFetch(`/api/operacao/${setor}`, {
        method: 'POST',
        body: novo,
      });
      setAviso({ tipo: 'ok', texto: 'Item registrado com sucesso.' });
      setNovo({
        titulo: '',
        categoria: categoriaInicial,
        prioridade: 'media',
        status: 'a_fazer',
        responsavel: '',
        prazo: '',
        link_externo: '',
        descricao: '',
      });
      setFormAberto(false);
      await carregar(true);
    } catch (err) {
      setAviso({ tipo: 'erro', texto: err.message || 'Não foi possível salvar o item.' });
    } finally {
      setSalvando(false);
    }
  }

  async function handleMudarStatus(item, novoStatus) {
    setProcessandoId(item.id);
    setAviso({ tipo: '', texto: '' });
    try {
      await apiFetch(`/api/operacao/${setor}`, {
        method: 'POST',
        body: {
          id: item.id,
          categoria: item.categoria,
          titulo: item.titulo,
          descricao: item.descricao,
          status: novoStatus,
          prioridade: item.prioridade,
          responsavel: item.responsavel,
          prazo: item.prazo,
          link_externo: item.link_externo,
          detalhes: item.detalhes || {},
        },
      });
      await carregar(true);
    } catch (err) {
      setAviso({ tipo: 'erro', texto: err.message || 'Não foi possível atualizar o status.' });
    } finally {
      setProcessandoId('');
    }
  }

  async function handleValidar(itemId, decisao, feedback = '') {
    setProcessandoId(itemId);
    setAviso({ tipo: '', texto: '' });
    try {
      await apiFetch(`/api/operacao/${setor}/${itemId}/validar`, {
        method: 'POST',
        body: { decisao, feedback },
      });
      setAviso({
        tipo: 'ok',
        texto:
          decisao === 'aprovado'
            ? 'Item aprovado e registrado na auditoria.'
            : 'Pedido de ajuste registrado.',
      });
      setAjusteAbertoId(null);
      setFeedbackAjuste('');
      await carregar(true);
    } catch (err) {
      setAviso({ tipo: 'erro', texto: err.message || 'Não foi possível registrar a validação.' });
    } finally {
      setProcessandoId('');
    }
  }

  if (carregando) {
    return <div className="ma-card text-sm text-ma-muted">Carregando operação do setor…</div>;
  }

  if (erro) {
    return (
      <div className="ma-card text-sm">
        <b className="text-ma-brand">Setor indisponível:</b> {erro}
      </div>
    );
  }

  return (
    <div className="space-y-5">
      {/* Faixa explicativa + status tempo real + botão novo item */}
      <div className="ma-card flex flex-wrap items-center justify-between gap-3 bg-[var(--surface)]">
        <div className="text-xs leading-relaxed max-w-2xl">
          <b className="text-ma-brand uppercase tracking-wider text-[11px] block mb-0.5">
            {tituloBanner}
          </b>
          <span className="text-[var(--fg)]">{descricaoBanner}</span>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <span
            className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold"
            style={{
              background: statusRealtime === 'conectado' ? 'var(--ok-bg)' : 'var(--warn-bg)',
              color: statusRealtime === 'conectado' ? 'var(--ok)' : 'var(--warn)',
            }}
          >
            <span
              className="w-2 h-2 rounded-full inline-block"
              style={{
                background: statusRealtime === 'conectado' ? 'var(--ok)' : 'var(--warn)',
              }}
            />
            {atualizando ? 'Atualizando…' : statusRealtime === 'conectado' ? 'Ao vivo' : 'Conectando…'}
          </span>

          <button
            type="button"
            onClick={() => carregar(true)}
            disabled={atualizando}
            className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg border border-[var(--line)] bg-white text-xs font-semibold cursor-pointer hover:border-ma-brand disabled:opacity-50"
          >
            <RefreshCw size={13} /> Atualizar
          </button>

          <button
            type="button"
            onClick={() => setFormAberto((v) => !v)}
            className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-ma-brand text-white text-xs font-semibold cursor-pointer"
          >
            <Plus size={14} /> {formAberto ? 'Fechar formulário' : 'Novo item'}
          </button>
        </div>
      </div>

      {/* KPIs clicáveis (atalhos de filtro) */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
        <button
          type="button"
          onClick={() => setFiltroStatus(filtroStatus === 'validacao' ? 'todos' : 'validacao')}
          className={`ma-tile text-left cursor-pointer ${
            resumo.aguardando_validacao > 0 ? 'alert' : ''
          } ${filtroStatus === 'validacao' ? '!border-ma-brand' : ''}`}
        >
          <div className="n">{resumo.aguardando_validacao ?? 0}</div>
          <div className="text-xs text-ma-muted mt-1">aguardando validação</div>
        </button>

        <button
          type="button"
          onClick={() => setFiltroStatus(filtroStatus === 'abertos' ? 'todos' : 'abertos')}
          className={`ma-tile text-left cursor-pointer ${
            filtroStatus === 'abertos' ? '!border-ma-brand' : ''
          }`}
        >
          <div className="n">{resumo.em_andamento ?? 0}</div>
          <div className="text-xs text-ma-muted mt-1">em andamento / a fazer</div>
        </button>

        <button
          type="button"
          onClick={() => setFiltroStatus(filtroStatus === 'ajustes' ? 'todos' : 'ajustes')}
          className={`ma-tile text-left cursor-pointer ${
            filtroStatus === 'ajustes' ? '!border-ma-brand' : ''
          }`}
        >
          <div
            className="n"
            style={{ color: (resumo.ajuste_solicitado || 0) > 0 ? 'var(--warn)' : undefined }}
          >
            {resumo.ajuste_solicitado ?? 0}
          </div>
          <div className="text-xs text-ma-muted mt-1">ajustes solicitados</div>
        </button>

        <button
          type="button"
          onClick={() => setFiltroOrigem(filtroOrigem === 'automacao' ? 'todas' : 'automacao')}
          className={`ma-tile text-left cursor-pointer ${
            filtroOrigem === 'automacao' ? '!border-ma-brand' : ''
          }`}
        >
          <div className="n" style={{ color: 'var(--info)' }}>
            {resumo.da_automacao ?? 0}
          </div>
          <div className="text-xs text-ma-muted mt-1">enviados pela automação</div>
        </button>
      </div>

      {aviso.texto && (
        <div
          className={`rounded-lg px-4 py-2.5 text-xs font-semibold ${
            aviso.tipo === 'ok'
              ? 'bg-[var(--ok-bg)] text-[var(--ok)] border border-emerald-200'
              : 'bg-[var(--bad-bg)] text-[var(--bad)] border border-red-200'
          }`}
        >
          {aviso.texto}
        </div>
      )}

      {/* Formulário de novo item */}
      {formAberto && (
        <form onSubmit={handleCriar} className="ma-card space-y-3">
          <h2 className="font-semibold text-base">Registrar novo item</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            <div className="md:col-span-2">
              <label className="block text-xs font-semibold text-ma-muted mb-1">Título *</label>
              <input
                required
                value={novo.titulo}
                onChange={(e) => setNovo({ ...novo, titulo: e.target.value })}
                placeholder={PLACEHOLDER_TITULO[setor] || 'Título da demanda'}
                className="w-full rounded-lg border border-ma-line bg-white px-3 py-2 text-sm"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-ma-muted mb-1">Categoria</label>
              <select
                value={novo.categoria}
                onChange={(e) => setNovo({ ...novo, categoria: e.target.value })}
                className="w-full rounded-lg border border-ma-line bg-white px-3 py-2 text-sm"
              >
                {categorias.map((c) => (
                  <option key={c} value={c}>
                    {CATEGORIA_LABEL[c] || c}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-ma-muted mb-1">Status inicial</label>
              <select
                value={novo.status}
                onChange={(e) => setNovo({ ...novo, status: e.target.value })}
                className="w-full rounded-lg border border-ma-line bg-white px-3 py-2 text-sm"
              >
                <option value="a_fazer">A fazer</option>
                <option value="em_andamento">Em andamento</option>
                <option value="aguardando_validacao">Aguardando validação</option>
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-ma-muted mb-1">Prioridade</label>
              <select
                value={novo.prioridade}
                onChange={(e) => setNovo({ ...novo, prioridade: e.target.value })}
                className="w-full rounded-lg border border-ma-line bg-white px-3 py-2 text-sm"
              >
                <option value="alta">Alta</option>
                <option value="media">Média</option>
                <option value="baixa">Baixa</option>
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-ma-muted mb-1">Responsável</label>
              <input
                value={novo.responsavel}
                onChange={(e) => setNovo({ ...novo, responsavel: e.target.value })}
                placeholder="Nome de quem executa"
                className="w-full rounded-lg border border-ma-line bg-white px-3 py-2 text-sm"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-ma-muted mb-1">Prazo</label>
              <input
                type="date"
                value={novo.prazo}
                onChange={(e) => setNovo({ ...novo, prazo: e.target.value })}
                className="w-full rounded-lg border border-ma-line bg-white px-3 py-2 text-sm"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-ma-muted mb-1">
                Link do material (Drive, Canva, Kommo…)
              </label>
              <input
                type="url"
                value={novo.link_externo}
                onChange={(e) => setNovo({ ...novo, link_externo: e.target.value })}
                placeholder="https://..."
                className="w-full rounded-lg border border-ma-line bg-white px-3 py-2 text-sm"
              />
            </div>

            <div className="md:col-span-2">
              <label className="block text-xs font-semibold text-ma-muted mb-1">
                Detalhes / Roteiro / Observações
              </label>
              <textarea
                rows={3}
                value={novo.descricao}
                onChange={(e) => setNovo({ ...novo, descricao: e.target.value })}
                placeholder="Contexto, copy, canal ou instruções para validação…"
                className="w-full rounded-lg border border-ma-line bg-white px-3 py-2 text-sm"
              />
            </div>
          </div>

          <div className="flex items-center gap-2 pt-1">
            <button
              type="submit"
              disabled={salvando}
              className="px-4 py-2 rounded-lg bg-ma-brand text-white text-xs font-semibold cursor-pointer disabled:opacity-50"
            >
              {salvando ? 'Salvando…' : 'Salvar item'}
            </button>
            <button
              type="button"
              onClick={() => setFormAberto(false)}
              className="px-3 py-2 rounded-lg border border-ma-line bg-white text-xs font-semibold cursor-pointer"
            >
              Cancelar
            </button>
          </div>
        </form>
      )}

      {/* Barra de filtros */}
      <div className="flex flex-wrap items-center gap-2 text-xs">
        <input
          type="search"
          value={busca}
          onChange={(e) => setBusca(e.target.value)}
          placeholder="Buscar por título, responsável ou detalhe…"
          className="bg-white border border-ma-line rounded-lg px-3 py-1.5 text-xs w-full sm:w-64"
        />

        <select
          value={filtroStatus}
          onChange={(e) => setFiltroStatus(e.target.value)}
          className="bg-white border border-ma-line rounded-lg px-2.5 py-1.5 text-xs"
        >
          <option value="todos">Todos os status ({itens.length})</option>
          <option value="validacao">Aguardando validação</option>
          <option value="abertos">A fazer / Em andamento</option>
          <option value="ajustes">Ajuste solicitado</option>
          <option value="aprovados">Aprovados / Concluídos</option>
        </select>

        <select
          value={filtroCategoria}
          onChange={(e) => setFiltroCategoria(e.target.value)}
          className="bg-white border border-ma-line rounded-lg px-2.5 py-1.5 text-xs"
        >
          <option value="todas">Todas as categorias</option>
          {categorias.map((c) => (
            <option key={c} value={c}>
              {CATEGORIA_LABEL[c] || c}
            </option>
          ))}
        </select>

        <select
          value={filtroOrigem}
          onChange={(e) => setFiltroOrigem(e.target.value)}
          className="bg-white border border-ma-line rounded-lg px-2.5 py-1.5 text-xs"
        >
          <option value="todas">Manual + Automação</option>
          <option value="automacao">Somente Automação</option>
          <option value="manual">Somente Manual</option>
        </select>
      </div>

      {/* Lista de itens */}
      {itensFiltrados.length === 0 ? (
        <div className="ma-card text-sm text-ma-muted">
          Nenhum item encontrado para estes filtros. Clique em <b>Novo item</b> para cadastrar uma
          demanda ou conecte a automação do setor ao endpoint <code>POST /api/operacao/webhook</code>.
        </div>
      ) : (
        <div className="space-y-3">
          {itensFiltrados.map((item) => {
            const st = STATUS_META[item.status] || STATUS_META.a_fazer;
            const pr = PRIORIDADE_META[item.prioridade] || PRIORIDADE_META.media;
            const ocupado = processandoId === item.id;
            const detalhesLista = Object.entries(item.detalhes || {}).filter(
              ([, v]) => v !== null && v !== undefined && String(v).trim() !== ''
            );

            return (
              <article key={item.id} className="ma-card space-y-2.5">
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div className="space-y-1">
                    <div className="flex flex-wrap items-center gap-1.5">
                      <span
                        className="px-2.5 py-0.5 rounded-full text-[11px] font-bold"
                        style={{ background: st.bg, color: st.color }}
                      >
                        {st.label}
                      </span>
                      <span className="px-2 py-0.5 rounded-md text-[11px] font-semibold bg-[var(--surface)] border border-[var(--line)]">
                        {CATEGORIA_LABEL[item.categoria] || item.categoria}
                      </span>
                      <span
                        className="px-2 py-0.5 rounded-md text-[11px] font-semibold"
                        style={{ background: pr.bg, color: pr.color }}
                      >
                        Prioridade {pr.label}
                      </span>
                      {item.origem === 'automacao' && (
                        <span
                          className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[11px] font-bold"
                          style={{ background: 'var(--info-bg)', color: 'var(--info)' }}
                        >
                          <Bot size={12} /> Automação
                        </span>
                      )}
                    </div>

                    <h3 className="font-serif-ma text-lg font-semibold leading-snug">
                      {item.titulo}
                    </h3>
                  </div>

                  {item.link_externo && (
                    <a
                      href={item.link_externo}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg border border-ma-line text-xs font-semibold text-ma-brand hover:border-ma-brand no-underline shrink-0"
                    >
                      Abrir material <ExternalLink size={12} />
                    </a>
                  )}
                </div>

                {item.descricao && (
                  <p className="text-xs leading-relaxed text-[var(--fg)] whitespace-pre-line">
                    {item.descricao}
                  </p>
                )}

                {detalhesLista.length > 0 && (
                  <div className="flex flex-wrap gap-1.5 text-[11px]">
                    {detalhesLista.map(([k, v]) => (
                      <span
                        key={k}
                        className="px-2 py-0.5 rounded-md bg-[var(--surface)] border border-[var(--line)] text-ma-muted"
                      >
                        <b className="text-[var(--fg)]">{k}:</b> {String(v)}
                      </span>
                    ))}
                  </div>
                )}

                <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-[11px] text-ma-muted">
                  {item.responsavel && (
                    <span>
                      Responsável: <b className="text-[var(--fg)]">{item.responsavel}</b>
                    </span>
                  )}
                  {item.prazo && (
                    <span>
                      Prazo: <b className="text-[var(--fg)]">{item.prazo}</b>
                    </span>
                  )}
                  {item.criado_por && (
                    <span>
                      Origem: {item.criado_por}
                      {item.criado_em ? ` · ${item.criado_em.replace('T', ' ')}` : ''}
                    </span>
                  )}
                </div>

                {item.validado_por && (
                  <div className="rounded-lg bg-[var(--surface)] border border-[var(--line)] p-2.5 text-xs">
                    <b>
                      {item.status === 'aprovado' ? 'Aprovado' : 'Última validação'} por{' '}
                      {item.validado_por}
                    </b>
                    {item.validado_em ? ` em ${item.validado_em.replace('T', ' ')}` : ''}
                    {item.feedback_validacao && (
                      <div className="mt-1 text-[var(--fg)]">{item.feedback_validacao}</div>
                    )}
                  </div>
                )}

                {/* Ações rápidas e fila de validação */}
                <div className="flex flex-wrap items-center gap-2 pt-1 border-t border-[var(--line)]/60">
                  {podeValidar && item.status !== 'aprovado' && item.status !== 'concluido' && (
                    <>
                      <button
                        type="button"
                        disabled={ocupado}
                        onClick={() => handleValidar(item.id, 'aprovado')}
                        className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg text-xs font-semibold text-white cursor-pointer disabled:opacity-50"
                        style={{ background: 'var(--ok)' }}
                      >
                        <CheckCircle2 size={13} /> Aprovar
                      </button>
                      <button
                        type="button"
                        disabled={ocupado}
                        onClick={() => {
                          setAjusteAbertoId(ajusteAbertoId === item.id ? null : item.id);
                          setFeedbackAjuste('');
                        }}
                        className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg border border-ma-line bg-white text-xs font-semibold text-[var(--bad)] cursor-pointer hover:border-[var(--bad)] disabled:opacity-50"
                      >
                        <RotateCcw size={13} /> Pedir ajuste
                      </button>
                    </>
                  )}

                  {['a_fazer', 'em_andamento', 'ajuste_solicitado'].includes(item.status) && (
                    <button
                      type="button"
                      disabled={ocupado}
                      onClick={() => handleMudarStatus(item, 'aguardando_validacao')}
                      className="px-2.5 py-1.5 rounded-lg border border-ma-line bg-white text-xs font-semibold cursor-pointer hover:border-ma-brand disabled:opacity-50"
                    >
                      Enviar para validação
                    </button>
                  )}

                  {item.status !== 'concluido' && (
                    <button
                      type="button"
                      disabled={ocupado}
                      onClick={() => handleMudarStatus(item, 'concluido')}
                      className="px-2.5 py-1.5 rounded-lg border border-ma-line bg-white text-xs font-semibold text-ma-muted cursor-pointer hover:text-[var(--fg)] disabled:opacity-50"
                    >
                      Concluir
                    </button>
                  )}

                  {item.status === 'concluido' && (
                    <button
                      type="button"
                      disabled={ocupado}
                      onClick={() => handleMudarStatus(item, 'em_andamento')}
                      className="px-2.5 py-1.5 rounded-lg border border-ma-line bg-white text-xs font-semibold text-ma-muted cursor-pointer disabled:opacity-50"
                    >
                      Reabrir
                    </button>
                  )}
                </div>

                {/* Caixa inline para registrar o motivo do ajuste */}
                {ajusteAbertoId === item.id && (
                  <div className="rounded-lg bg-[var(--bad-bg)] border border-[var(--line)] p-3 space-y-2">
                    <label className="block text-xs font-semibold text-[var(--bad)]">
                      O que precisa ser ajustado?
                    </label>
                    <textarea
                      rows={2}
                      value={feedbackAjuste}
                      onChange={(e) => setFeedbackAjuste(e.target.value)}
                      placeholder="Descreva o ajuste esperado (ex.: trocar headline, ajustar dados da arte…)"
                      className="w-full rounded-lg border border-ma-line bg-white px-3 py-2 text-xs"
                    />
                    <div className="flex items-center gap-2">
                      <button
                        type="button"
                        disabled={ocupado || !feedbackAjuste.trim()}
                        onClick={() => handleValidar(item.id, 'ajuste_solicitado', feedbackAjuste)}
                        className="px-3 py-1.5 rounded-lg bg-ma-brand text-white text-xs font-semibold cursor-pointer disabled:opacity-50"
                      >
                        Enviar pedido de ajuste
                      </button>
                      <button
                        type="button"
                        onClick={() => setAjusteAbertoId(null)}
                        className="px-2.5 py-1.5 rounded-lg border border-ma-line bg-white text-xs cursor-pointer"
                      >
                        Cancelar
                      </button>
                    </div>
                  </div>
                )}
              </article>
            );
          })}
        </div>
      )}
    </div>
  );
}