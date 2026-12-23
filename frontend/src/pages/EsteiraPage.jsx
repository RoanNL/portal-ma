import { useCallback, useEffect, useMemo, useState } from 'react';
import { apiFetch } from '../api';
import { useRealtime } from '../hooks/useRealtime';

const SENIOR = new Set(['adv', 'lider', 'coord', 'ctr', 'ceo']);
const EVENTOS_ESTEIRA = new Set(['esteira', 'conferencias', 'protocolos']);

export default function EsteiraPage({ sessao }) {
  const [aba, setAba] = useState('conferencias');
  const [eventos, setEventos] = useState([]);
  const [conferencias, setConferencias] = useState([]);
  const [protocolos, setProtocolos] = useState([]);
  const [busca, setBusca] = useState('');
  const [erro, setErro] = useState('');
  const [aviso, setAviso] = useState({ tipo: '', texto: '' });

  const hoje = new Date().toISOString().slice(0, 10);
  const [fConf, setFConf] = useState({ raiz: '', arquivo: '', obs: '' });
  const [fProt, setFProt] = useState({
    raiz: '',
    arquivo: '',
    data: hoje,
    numero: '',
    obs: '',
  });

  const podeConferir = !!sessao.controladoria;
  const podeProtocolar = SENIOR.has(sessao.perfil) || !!sessao.controladoria;

  const carregar = useCallback(async () => {
    try {
      const [ev, cf, pt] = await Promise.all([
        apiFetch('/privado/banco/esteira.json'),
        apiFetch('/privado/banco/conferencias.json'),
        apiFetch('/privado/banco/protocolos.json'),
      ]);
      setEventos((ev || []).slice().reverse());
      setConferencias((cf || []).slice().reverse());
      setProtocolos((pt || []).slice().reverse());
      setErro('');
    } catch (e) {
      setErro(e.message);
    }
  }, []);

  useEffect(() => {
    carregar();
  }, [carregar]);

  const { status: statusRealtime } = useRealtime((ev) => {
    if (EVENTOS_ESTEIRA.has(ev.tipo)) {
      carregar();
    }
  });

  const termo = busca.trim().toLowerCase();

  const conferenciasFiltradas = useMemo(() => {
    if (!termo) return conferencias;
    return conferencias.filter((c) =>
      `${c.raiz || ''} ${c.arquivo || ''} ${c.processo || ''} ${c.quem || ''}`
        .toLowerCase()
        .includes(termo)
    );
  }, [conferencias, termo]);

  const protocolosFiltrados = useMemo(() => {
    if (!termo) return protocolos;
    return protocolos.filter((p) =>
      `${p.raiz || ''} ${p.arquivo || ''} ${p.numero || ''} ${p.quem || ''}`
        .toLowerCase()
        .includes(termo)
    );
  }, [protocolos, termo]);

  const eventosFiltrados = useMemo(() => {
    if (!termo) return eventos;
    return eventos.filter((ev) =>
      `${ev.acao || ''} ${ev.arquivo || ''} ${ev.quem || ''} ${ev.motivo || ''}`
        .toLowerCase()
        .includes(termo)
    );
  }, [eventos, termo]);

  async function registrarConferido(e) {
    e.preventDefault();
    setAviso({ tipo: '', texto: '' });
    try {
      const res = await apiFetch('/esteira/conferido', {
        method: 'POST',
        body: { ...fConf, pasta: 'Automática' },
      });
      setAviso({ tipo: 'ok', texto: res.msg });
      setFConf({ raiz: '', arquivo: '', obs: '' });
      await carregar();
    } catch (err) {
      setAviso({ tipo: 'erro', texto: err.message });
    }
  }

  async function registrarProtocolo(e) {
    e.preventDefault();
    setAviso({ tipo: '', texto: '' });
    try {
      const res = await apiFetch('/esteira/protocolo', {
        method: 'POST',
        body: { ...fProt, pasta: 'Automática' },
      });
      setAviso({ tipo: 'ok', texto: res.msg });
      setFProt({ raiz: '', arquivo: '', data: hoje, numero: '', obs: '' });
      await carregar();
    } catch (err) {
      setAviso({ tipo: 'erro', texto: err.message });
    }
  }

  if (erro) return <p className="text-sm text-red-700">{erro}</p>;

  return (
    <div className="space-y-5">
      {/* Aviso do fluxo automatizado */}
      <div className="ma-card flex flex-wrap items-center justify-between gap-3 bg-[var(--surface)]">
        <div className="text-xs leading-relaxed">
          <b className="text-ma-brand uppercase tracking-wider text-[11px] block mb-0.5">
            Movimentação automática de pastas ativa
          </b>
          <span className="text-[var(--fg)]">
            A equipe não precisa mover arquivos manualmente entre pastas — a automação faz a
            movimentação sozinha. Use esta tela apenas para registrar conferências (<code>_rev2</code>),
            protocolos e acompanhar o histórico em tempo real.
          </span>
        </div>
        <span
          className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold shrink-0"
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
          {statusRealtime === 'conectado' ? 'Ao vivo' : 'Sincronizando…'}
        </span>
      </div>

      {/* Abas / KPIs */}
      <div className="grid grid-cols-3 gap-3">
        <button
          type="button"
          onClick={() => setAba('conferencias')}
          className={`ma-tile text-left cursor-pointer ${
            aba === 'conferencias' ? '!border-ma-brand !bg-red-50/40' : ''
          }`}
        >
          <div className="n">{conferencias.length}</div>
          <div className="text-xs text-ma-muted mt-1">conferências (_rev2)</div>
        </button>
        <button
          type="button"
          onClick={() => setAba('protocolos')}
          className={`ma-tile text-left cursor-pointer ${
            aba === 'protocolos' ? '!border-ma-brand !bg-red-50/40' : ''
          }`}
        >
          <div className="n" style={{ color: 'var(--ok)' }}>
            {protocolos.length}
          </div>
          <div className="text-xs text-ma-muted mt-1">protocolos registrados</div>
        </button>
        <button
          type="button"
          onClick={() => setAba('eventos')}
          className={`ma-tile text-left cursor-pointer ${
            aba === 'eventos' ? '!border-ma-brand !bg-red-50/40' : ''
          }`}
        >
          <div className="n">{eventos.length}</div>
          <div className="text-xs text-ma-muted mt-1">movimentações automáticas</div>
        </button>
      </div>

      {/* Filtro rápido */}
      <div className="flex flex-wrap items-center justify-between gap-2">
        <input
          type="search"
          value={busca}
          onChange={(e) => setBusca(e.target.value)}
          placeholder="Filtrar por peça, processo, recibo ou responsável…"
          className="bg-white border border-ma-line rounded-lg px-3 py-1.5 text-xs w-full sm:w-80"
        />
        <button
          type="button"
          onClick={carregar}
          className="px-3 py-1.5 rounded-lg border border-ma-line bg-white text-xs font-semibold cursor-pointer hover:border-ma-brand"
        >
          Atualizar lista
        </button>
      </div>

      {aviso.texto && (
        <div
          className={`rounded-lg px-4 py-2.5 text-sm font-medium ${
            aviso.tipo === 'ok'
              ? 'bg-emerald-50 text-emerald-800 border border-emerald-200'
              : 'bg-red-50 text-red-800 border border-red-200'
          }`}
        >
          {aviso.texto}
        </div>
      )}

      {aba === 'conferencias' && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
          {podeConferir ? (
            <form onSubmit={registrarConferido} className="ma-card space-y-3">
              <h2 className="font-semibold text-base">Registrar conferência (_rev2)</h2>
              <p className="text-xs text-ma-muted">
                Exclusivo para Controladoria, Coordenação e CEO. A pasta é atualizada pela
                automação; aqui fica a auditoria imutável no banco.
              </p>
              <input
                required
                placeholder="Raiz da peça (ex.: Réplica - Autor x Ré - 0000123-45)"
                value={fConf.raiz}
                onChange={(e) => setFConf({ ...fConf, raiz: e.target.value })}
                className="w-full rounded-lg border border-ma-line px-3 py-2 text-sm"
              />
              <input
                required
                placeholder="Arquivo _rev2 (ex.: Réplica - 0000123-45_rev2.docx)"
                value={fConf.arquivo}
                onChange={(e) => setFConf({ ...fConf, arquivo: e.target.value })}
                className="w-full rounded-lg border border-ma-line px-3 py-2 text-sm"
              />
              <input
                placeholder="Observação (opcional)"
                value={fConf.obs}
                onChange={(e) => setFConf({ ...fConf, obs: e.target.value })}
                className="w-full rounded-lg border border-ma-line px-3 py-2 text-sm"
              />
              <button
                type="submit"
                className="px-4 py-2 rounded-lg bg-ma-brand text-white text-sm font-semibold cursor-pointer"
              >
                Marcar Conferido
              </button>
            </form>
          ) : (
            <div className="ma-card bg-ma-surface text-sm text-ma-muted">
              Apenas Controladoria, Coordenação e CEO registram conferência de forma (<code>_rev2</code>).
            </div>
          )}

          <section className="ma-card space-y-2">
            <h2 className="font-semibold text-base">Últimas conferências</h2>
            {conferenciasFiltradas.length === 0 ? (
              <p className="text-sm text-ma-muted">Nenhuma conferência encontrada.</p>
            ) : (
              <ul className="divide-y divide-ma-line/60 text-sm">
                {conferenciasFiltradas.slice(0, 30).map((c, i) => (
                  <li key={i} className="py-2.5">
                    <div className="font-semibold">{c.raiz}</div>
                    <div className="text-xs text-ma-muted">
                      {c.arquivo} {c.processo ? `· ${c.processo}` : ''} · por <b>{c.quem}</b> em{' '}
                      {c.quando?.replace('T', ' ')}
                    </div>
                    {c.obs && <div className="text-xs mt-0.5">{c.obs}</div>}
                  </li>
                ))}
              </ul>
            )}
          </section>
        </div>
      )}

      {aba === 'protocolos' && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
          {podeProtocolar ? (
            <form onSubmit={registrarProtocolo} className="ma-card space-y-3">
              <h2 className="font-semibold text-base">Registrar protocolo</h2>
              <p className="text-xs text-ma-muted">
                O protocolo continua sendo feito por pessoa no PJe; aqui fica o registro oficial até
                a baixa no Juridiq.
              </p>
              <input
                required
                placeholder="Raiz da peça (ex.: RO - Autor x Ré - 0000123-45)"
                value={fProt.raiz}
                onChange={(e) => setFProt({ ...fProt, raiz: e.target.value })}
                className="w-full rounded-lg border border-ma-line px-3 py-2 text-sm"
              />
              <input
                required
                placeholder="Arquivo protocolado"
                value={fProt.arquivo}
                onChange={(e) => setFProt({ ...fProt, arquivo: e.target.value })}
                className="w-full rounded-lg border border-ma-line px-3 py-2 text-sm"
              />
              <div className="grid grid-cols-2 gap-2">
                <input
                  type="date"
                  max={hoje}
                  value={fProt.data}
                  onChange={(e) => setFProt({ ...fProt, data: e.target.value })}
                  className="rounded-lg border border-ma-line px-3 py-2 text-sm"
                />
                <input
                  placeholder="Nº recibo / protocolo"
                  value={fProt.numero}
                  onChange={(e) => setFProt({ ...fProt, numero: e.target.value })}
                  className="rounded-lg border border-ma-line px-3 py-2 text-sm"
                />
              </div>
              <input
                placeholder="Observação (opcional)"
                value={fProt.obs}
                onChange={(e) => setFProt({ ...fProt, obs: e.target.value })}
                className="w-full rounded-lg border border-ma-line px-3 py-2 text-sm"
              />
              <button
                type="submit"
                className="px-4 py-2 rounded-lg bg-ma-brand text-white text-sm font-semibold cursor-pointer"
              >
                Registrar protocolo
              </button>
            </form>
          ) : (
            <div className="ma-card bg-ma-surface text-sm text-ma-muted">
              Seu perfil apenas consulta registros de protocolo.
            </div>
          )}

          <section className="ma-card space-y-2">
            <h2 className="font-semibold text-base">Protocolos registrados</h2>
            {protocolosFiltrados.length === 0 ? (
              <p className="text-sm text-ma-muted">Nenhum protocolo encontrado.</p>
            ) : (
              <ul className="divide-y divide-ma-line/60 text-sm">
                {protocolosFiltrados.slice(0, 30).map((p, i) => (
                  <li key={i} className="py-2.5">
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className="px-2 py-0.5 rounded-full text-xs font-semibold bg-emerald-100 text-emerald-800">
                        {p.data_protocolo}
                      </span>
                      <b>{p.raiz}</b>
                    </div>
                    <div className="text-xs text-ma-muted mt-0.5">
                      {p.arquivo} {p.numero ? `· Recibo: ${p.numero}` : ''} · por <b>{p.quem}</b>
                    </div>
                    {p.obs && <div className="text-xs mt-0.5">{p.obs}</div>}
                  </li>
                ))}
              </ul>
            )}
          </section>
        </div>
      )}

      {aba === 'eventos' && (
        <section className="ma-card space-y-2">
          <h2 className="font-semibold text-base">Histórico de movimentações da automação</h2>
          {eventosFiltrados.length === 0 ? (
            <p className="text-sm text-ma-muted">
              Nenhuma movimentação registrada ainda. Assim que a automação enviar eventos pela API,
              eles aparecerão aqui automaticamente em tempo real.
            </p>
          ) : (
            <ul className="divide-y divide-ma-line/60 text-sm">
              {eventosFiltrados.slice(0, 50).map((ev, i) => (
                <li key={i} className="py-2">
                  <span className="px-2 py-0.5 rounded-full text-xs font-semibold bg-ma-surface border border-ma-line mr-2">
                    {ev.acao}
                  </span>
                  <b>{ev.arquivo}</b> ·{' '}
                  <span className="text-xs text-ma-muted">
                    {ev.quem} · {ev.quando}
                  </span>
                  {ev.motivo && (
                    <div className="text-xs text-red-700 mt-0.5">Motivo: {ev.motivo}</div>
                  )}
                </li>
              ))}
            </ul>
          )}
        </section>
      )}
    </div>
  );
}