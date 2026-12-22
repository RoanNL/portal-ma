import { useEffect, useState } from 'react';
import { apiFetch } from '../api';

export default function CeoPage({ onNavegar }) {
  const [decisoes, setDecisoes] = useState([]);
  const [prazosQ1, setPrazosQ1] = useState([]);
  const [projetosRisco, setProjetosRisco] = useState([]);
  const [problemasAbertos, setProblemasAbertos] = useState([]);
  const [form, setForm] = useState({ titulo: '', processo: '', opcao: '', para: '', texto: '' });
  const [aviso, setAviso] = useState({ tipo: '', texto: '' });
  const [carregando, setCarregando] = useState(true);

  async function carregar() {
    const [rDec, rPrazos, rProj, rProb] = await Promise.allSettled([
      apiFetch('/privado/decisoes.json'),
      apiFetch('/privado/painel-prazos.json'),
      apiFetch('/privado/banco/projetos.json'),
      apiFetch('/privado/banco/problemas.json'),
    ]);

    if (rDec.status === 'fulfilled' && rDec.value) {
      setDecisoes(Object.values(rDec.value).reverse());
    }
    if (rPrazos.status === 'fulfilled' && rPrazos.value) {
      const todos = (rPrazos.value.secoes || []).flatMap((s) => s.itens || []);
      setPrazosQ1(todos.filter((x) => x.quadrante === 'Q1'));
    }
    if (rProj.status === 'fulfilled' && Array.isArray(rProj.value)) {
      setProjetosRisco(rProj.value.filter((p) => ['em risco', 'atrasado'].includes(p.situacao)));
    }
    if (rProb.status === 'fulfilled' && Array.isArray(rProb.value)) {
      setProblemasAbertos(rProb.value.filter((p) => p.situacao !== 'resolvido'));
    }
    setCarregando(false);
  }

  useEffect(() => {
    carregar();
  }, []);

  async function registrarDecisao(e) {
    e.preventDefault();
    if (!form.titulo.trim() || !form.opcao.trim()) return;
    setAviso({ tipo: '', texto: '' });
    try {
      const id = `dec-${Date.now()}`;
      await apiFetch('/decisao', {
        method: 'POST',
        body: {
          id,
          titulo: form.titulo.trim(),
          processo: form.processo.trim(),
          opcao: form.opcao.trim(),
          para: form.para.trim(),
          texto: form.texto.trim(),
        },
      });
      setForm({ titulo: '', processo: '', opcao: '', para: '', texto: '' });
      setAviso({ tipo: 'ok', texto: 'Decisão registrada no PostgreSQL com auditoria.' });
      await carregar();
    } catch (err) {
      setAviso({ tipo: 'erro', texto: err.message });
    }
  }

  async function cancelarDecisao(d) {
    if (!window.confirm(`Cancelar a decisão "${d.titulo || d.id}"?`)) return;
    try {
      await apiFetch('/decisao', {
        method: 'POST',
        body: { id: d.id, cancelar: true, titulo: d.titulo },
      });
      setAviso({ tipo: 'ok', texto: 'Decisão cancelada.' });
      await carregar();
    } catch (err) {
      setAviso({ tipo: 'erro', texto: err.message });
    }
  }

  if (carregando) return <p className="text-sm text-ma-muted">Carregando painel do CEO…</p>;

  return (
    <div className="space-y-5">
      {/* KPIs clicáveis */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        <button
          type="button"
          onClick={() => onNavegar('painelprazos')}
          className="text-left rounded-xl border border-ma-line bg-ma-surface p-3.5 hover:border-ma-brand cursor-pointer"
        >
          <div className={`text-2xl font-bold ${prazosQ1.length ? 'text-red-700' : ''}`}>
            {prazosQ1.length}
          </div>
          <div className="text-xs text-ma-muted">prazos Q1 (fazer agora)</div>
        </button>

        <button
          type="button"
          onClick={() => onNavegar('projetos')}
          className="text-left rounded-xl border border-ma-line bg-ma-surface p-3.5 hover:border-ma-brand cursor-pointer"
        >
          <div className={`text-2xl font-bold ${projetosRisco.length ? 'text-amber-700' : ''}`}>
            {projetosRisco.length}
          </div>
          <div className="text-xs text-ma-muted">projetos em risco / atraso</div>
        </button>

        <button
          type="button"
          onClick={() => onNavegar('checkins')}
          className="text-left rounded-xl border border-ma-line bg-ma-surface p-3.5 hover:border-ma-brand cursor-pointer"
        >
          <div className={`text-2xl font-bold ${problemasAbertos.length ? 'text-red-700' : ''}`}>
            {problemasAbertos.length}
          </div>
          <div className="text-xs text-ma-muted">problemas em aberto</div>
        </button>

        <div className="rounded-xl border border-ma-line bg-ma-surface p-3.5">
          <div className="text-2xl font-bold">{decisoes.length}</div>
          <div className="text-xs text-ma-muted">decisões ativas</div>
        </div>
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

      {/* Decisões e delegações do CEO */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <form onSubmit={registrarDecisao} className="rounded-xl border border-ma-line bg-white p-4 space-y-3">
          <h2 className="font-semibold text-base">Registrar decisão / delegação</h2>
          <input
            required
            placeholder="Assunto ou decisão (ex.: Autorizar acordo processo X)"
            value={form.titulo}
            onChange={(e) => setForm({ ...form, titulo: e.target.value })}
            className="w-full rounded-lg border border-ma-line px-3 py-2 text-sm"
          />
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
            <input
              required
              placeholder="Direcionamento / opção escolhida"
              value={form.opcao}
              onChange={(e) => setForm({ ...form, opcao: e.target.value })}
              className="rounded-lg border border-ma-line px-3 py-2 text-sm"
            />
            <input
              placeholder="Delegar para (pessoa ou setor)"
              value={form.para}
              onChange={(e) => setForm({ ...form, para: e.target.value })}
              className="rounded-lg border border-ma-line px-3 py-2 text-sm"
            />
          </div>
          <input
            placeholder="Nº do processo (opcional)"
            value={form.processo}
            onChange={(e) => setForm({ ...form, processo: e.target.value })}
            className="w-full rounded-lg border border-ma-line px-3 py-2 text-sm"
          />
          <textarea
            rows={2}
            placeholder="Detalhes ou instrução complementar"
            value={form.texto}
            onChange={(e) => setForm({ ...form, texto: e.target.value })}
            className="w-full rounded-lg border border-ma-line px-3 py-2 text-sm"
          />
          <button
            type="submit"
            className="px-4 py-2 rounded-lg bg-ma-brand text-white text-sm font-semibold cursor-pointer hover:bg-[#a80f0f]"
          >
            Gravar decisão
          </button>
        </form>

        <section className="rounded-xl border border-ma-line bg-white p-4 space-y-2">
          <h2 className="font-semibold text-base">Fila de decisões do CEO</h2>
          {decisoes.length === 0 ? (
            <p className="text-sm text-ma-muted">Nenhuma decisão registrada ainda.</p>
          ) : (
            <ul className="divide-y divide-ma-line/60 text-sm max-h-80 overflow-y-auto">
              {decisoes.map((d) => (
                <li key={d.id} className="py-2.5 space-y-1">
                  <div className="flex items-center justify-between gap-2">
                    <div className="font-semibold">{d.titulo || d.id}</div>
                    <span className="px-2 py-0.5 rounded-full text-xs font-semibold bg-ma-surface border border-ma-line">
                      {d.estado}
                    </span>
                  </div>
                  <div className="text-xs">
                    <b>Opção:</b> {d.opcao}
                    {d.para ? ` · Para: ${d.para}` : ''}
                    {d.processo ? ` · Proc.: ${d.processo}` : ''}
                  </div>
                  {d.texto && <div className="text-xs text-ma-muted">{d.texto}</div>}
                  <div className="flex items-center justify-between text-xs text-ma-muted pt-0.5">
                    <span>{d.quando?.replace('T', ' ')}</span>
                    {['enviado', 'falta'].includes(d.estado) && (
                      <button
                        type="button"
                        onClick={() => cancelarDecisao(d)}
                        className="text-red-700 underline cursor-pointer"
                      >
                        Cancelar
                      </button>
                    )}
                  </div>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>

      {/* Radar rápido: Q1 + problemas */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <section className="rounded-xl border border-ma-line bg-white p-4 space-y-2">
          <div className="flex items-center justify-between">
            <h2 className="font-semibold text-base">Prazos críticos (Q1)</h2>
            <button
              type="button"
              onClick={() => onNavegar('painelprazos')}
              className="text-xs text-ma-brand underline cursor-pointer"
            >
              Abrir painel completo
            </button>
          </div>
          {prazosQ1.length === 0 ? (
            <p className="text-sm text-ma-muted">Nenhum prazo Q1 no snapshot atual.</p>
          ) : (
            <ul className="divide-y divide-ma-line/60 text-sm">
              {prazosQ1.slice(0, 5).map((p, i) => (
                <li key={p.id || i} className="py-2">
                  <div className="font-semibold">{p.titulo}</div>
                  <div className="text-xs text-ma-muted">
                    {p.processo} · {p.quadro} {p.fatal ? `· fatal ${p.fatal}` : ''}
                  </div>
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="rounded-xl border border-ma-line bg-white p-4 space-y-2">
          <div className="flex items-center justify-between">
            <h2 className="font-semibold text-base">Problemas abertos</h2>
            <button
              type="button"
              onClick={() => onNavegar('checkins')}
              className="text-xs text-ma-brand underline cursor-pointer"
            >
              Ver todos
            </button>
          </div>
          {problemasAbertos.length === 0 ? (
            <p className="text-sm text-ma-muted">Nenhum relato aberto no momento.</p>
          ) : (
            <ul className="divide-y divide-ma-line/60 text-sm">
              {problemasAbertos.slice(0, 5).map((p) => (
                <li key={p.id} className="py-2">
                  <span className="px-2 py-0.5 rounded-full text-xs font-semibold bg-amber-100 text-amber-900 mr-2">
                    {p.gravidade}
                  </span>
                  <b>{p.onde}:</b> {p.texto}
                  <div className="text-xs text-ma-muted">{p.pessoa}</div>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </div>
  );
}