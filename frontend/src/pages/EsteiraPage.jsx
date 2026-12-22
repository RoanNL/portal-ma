import { useEffect, useState } from 'react';
import { apiFetch } from '../api';

const SENIOR = new Set(['adv', 'lider', 'coord', 'ctr', 'ceo']);

export default function EsteiraPage({ sessao }) {
  const [aba, setAba] = useState('conferencias');
  const [eventos, setEventos] = useState([]);
  const [conferencias, setConferencias] = useState([]);
  const [protocolos, setProtocolos] = useState([]);
  const [erro, setErro] = useState('');
  const [aviso, setAviso] = useState({ tipo: '', texto: '' });

  const hoje = new Date().toISOString().slice(0, 10);
  const [fConf, setFConf] = useState({ raiz: '', arquivo: '', pasta: 'Para_protocolar/Prazos', obs: '' });
  const [fProt, setFProt] = useState({
    raiz: '',
    arquivo: '',
    pasta: 'Para_protocolar/Prazos',
    data: hoje,
    numero: '',
    obs: '',
  });

  const podeConferir = !!sessao.controladoria;
  const podeProtocolar = SENIOR.has(sessao.perfil) || !!sessao.controladoria;

  async function carregar() {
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
  }

  useEffect(() => {
    carregar();
  }, []);

  async function registrarConferido(e) {
    e.preventDefault();
    setAviso({ tipo: '', texto: '' });
    try {
      const res = await apiFetch('/esteira/conferido', { method: 'POST', body: fConf });
      setAviso({ tipo: 'ok', texto: res.msg });
      setFConf({ raiz: '', arquivo: '', pasta: 'Para_protocolar/Prazos', obs: '' });
      await carregar();
    } catch (err) {
      setAviso({ tipo: 'erro', texto: err.message });
    }
  }

  async function registrarProtocolo(e) {
    e.preventDefault();
    setAviso({ tipo: '', texto: '' });
    try {
      const res = await apiFetch('/esteira/protocolo', { method: 'POST', body: fProt });
      setAviso({ tipo: 'ok', texto: res.msg });
      setFProt({ raiz: '', arquivo: '', pasta: 'Para_protocolar/Prazos', data: hoje, numero: '', obs: '' });
      await carregar();
    } catch (err) {
      setAviso({ tipo: 'erro', texto: err.message });
    }
  }

  if (erro) return <p className="text-sm text-red-700">{erro}</p>;

  return (
    <div className="space-y-5">
      <div className="grid grid-cols-3 gap-3">
        <button
          type="button"
          onClick={() => setAba('conferencias')}
          className={`text-left rounded-xl border p-3.5 cursor-pointer ${
            aba === 'conferencias' ? 'border-ma-brand bg-red-50/40' : 'border-ma-line bg-ma-surface'
          }`}
        >
          <div className="text-2xl font-bold">{conferencias.length}</div>
          <div className="text-xs text-ma-muted">conferências (_rev2)</div>
        </button>
        <button
          type="button"
          onClick={() => setAba('protocolos')}
          className={`text-left rounded-xl border p-3.5 cursor-pointer ${
            aba === 'protocolos' ? 'border-ma-brand bg-red-50/40' : 'border-ma-line bg-ma-surface'
          }`}
        >
          <div className="text-2xl font-bold text-emerald-700">{protocolos.length}</div>
          <div className="text-xs text-ma-muted">protocolos registrados</div>
        </button>
        <button
          type="button"
          onClick={() => setAba('eventos')}
          className={`text-left rounded-xl border p-3.5 cursor-pointer ${
            aba === 'eventos' ? 'border-ma-brand bg-red-50/40' : 'border-ma-line bg-ma-surface'
          }`}
        >
          <div className="text-2xl font-bold">{eventos.length}</div>
          <div className="text-xs text-ma-muted">eventos na esteira</div>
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
            <form onSubmit={registrarConferido} className="rounded-xl border border-ma-line bg-white p-4 space-y-3">
              <h2 className="font-semibold text-base">Registrar conferência (_rev2)</h2>
              <p className="text-xs text-ma-muted">
                Exclusivo para Controladoria, Coordenação e CEO. Grava auditoria imutável no Postgres.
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
                placeholder="Pasta (ex.: Para_protocolar/Prazos)"
                value={fConf.pasta}
                onChange={(e) => setFConf({ ...fConf, pasta: e.target.value })}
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
            <div className="rounded-xl border border-ma-line bg-ma-surface p-4 text-sm text-ma-muted">
              Apenas Controladoria, Coordenação e CEO registram conferência de forma (`_rev2`).
            </div>
          )}

          <section className="rounded-xl border border-ma-line bg-white p-4 space-y-2">
            <h2 className="font-semibold text-base">Últimas conferências</h2>
            {conferencias.length === 0 ? (
              <p className="text-sm text-ma-muted">Nenhuma conferência registrada ainda.</p>
            ) : (
              <ul className="divide-y divide-ma-line/60 text-sm">
                {conferencias.slice(0, 30).map((c, i) => (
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
            <form onSubmit={registrarProtocolo} className="rounded-xl border border-ma-line bg-white p-4 space-y-3">
              <h2 className="font-semibold text-base">Registrar protocolo</h2>
              <p className="text-xs text-ma-muted">
                O protocolo continua sendo feito por pessoa no PJe; aqui fica o registro oficial até a baixa no Juridiq.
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
            <div className="rounded-xl border border-ma-line bg-ma-surface p-4 text-sm text-ma-muted">
              Seu perfil apenas consulta registros de protocolo.
            </div>
          )}

          <section className="rounded-xl border border-ma-line bg-white p-4 space-y-2">
            <h2 className="font-semibold text-base">Protocolos registrados</h2>
            {protocolos.length === 0 ? (
              <p className="text-sm text-ma-muted">Nenhum protocolo registrado ainda.</p>
            ) : (
              <ul className="divide-y divide-ma-line/60 text-sm">
                {protocolos.slice(0, 30).map((p, i) => (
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
        <section className="rounded-xl border border-ma-line bg-white p-4 space-y-2">
          <h2 className="font-semibold text-base">Histórico de movimentações da esteira</h2>
          {eventos.length === 0 ? (
            <p className="text-sm text-ma-muted">
              Ainda não há eventos sincronizados da esteira no banco (a sincronização via Drive API entra na Fase 3).
            </p>
          ) : (
            <ul className="divide-y divide-ma-line/60 text-sm">
              {eventos.slice(0, 50).map((ev, i) => (
                <li key={i} className="py-2">
                  <span className="px-2 py-0.5 rounded-full text-xs font-semibold bg-ma-surface border border-ma-line mr-2">
                    {ev.acao}
                  </span>
                  <b>{ev.arquivo}</b> · <span className="text-xs text-ma-muted">{ev.quem} · {ev.quando}</span>
                  {ev.motivo && <div className="text-xs text-red-700 mt-0.5">Motivo: {ev.motivo}</div>}
                </li>
              ))}
            </ul>
          )}
        </section>
      )}
    </div>
  );
}