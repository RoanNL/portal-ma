import { useEffect, useState } from 'react';
import { apiFetch } from '../api';

export default function MeuDiaPage({ sessao, modo = 'meudia', onNavegar }) {
  const [projetos, setProjetos] = useState([]);
  const [prazosQ1, setPrazosQ1] = useState([]);
  const [checkinHoje, setCheckinHoje] = useState(null);
  const [form, setForm] = useState({ fiz: '', vou: '', trava: '' });
  const [salvando, setSalvando] = useState(false);
  const [carregando, setCarregando] = useState(true);

  const hojeIso = new Date().toISOString().slice(0, 10);
  const primeiroNome = (sessao.nome || '').split(' ')[0].toLowerCase();

  async function carregar() {
    const chamadas = [
      apiFetch('/privado/banco/projetos.json'),
      apiFetch('/privado/banco/checkins.json'),
      sessao.prazos ? apiFetch('/privado/painel-prazos.json') : Promise.resolve(null),
    ];
    const [rProj, rCi, rPrazos] = await Promise.allSettled(chamadas);

    if (rProj.status === 'fulfilled' && Array.isArray(rProj.value)) {
      const ativos = rProj.value.filter((p) => !['concluído', 'pausado'].includes(p.situacao));
      if (modo === 'meudia') {
        const meus = ativos.filter((p) => (p.responsavel || '').toLowerCase().includes(primeiroNome));
        setProjetos(meus.length ? meus : ativos.slice(0, 5));
      } else {
        setProjetos(ativos.slice(0, 8));
      }
    }

    if (rCi.status === 'fulfilled' && Array.isArray(rCi.value)) {
      const meuHoje = rCi.value
        .slice()
        .reverse()
        .find((c) => c.data === hojeIso && (c.pessoa || '').toLowerCase() === (sessao.nome || '').toLowerCase());
      setCheckinHoje(meuHoje || null);
    }

    if (rPrazos.status === 'fulfilled' && rPrazos.value) {
      const todos = (rPrazos.value.secoes || []).flatMap((s) => s.itens || []);
      const criticos = todos.filter((x) => x.quadrante === 'Q1');
      setPrazosQ1(criticos);
    }

    setCarregando(false);
  }

  useEffect(() => {
    carregar();
  }, [modo]);

  async function salvarCheckinRapido(e) {
    e.preventDefault();
    if (!form.fiz.trim() && !form.vou.trim() && !form.trava.trim()) return;
    setSalvando(true);
    try {
      await apiFetch('/banco?nome=checkins', {
        method: 'POST',
        body: {
          tipo: 'Daily (fiz, vou fazer, me trava)',
          pessoa: sessao.nome,
          data: hojeIso,
          ...form,
        },
      });
      setForm({ fiz: '', vou: '', trava: '' });
      await carregar();
    } finally {
      setSalvando(false);
    }
  }

  if (carregando) return <p className="text-sm text-ma-muted">Montando seu roteiro do dia…</p>;

  const rotuloModo =
    modo === 'coord'
      ? 'Roteiro da Coordenação Jurídica'
      : modo === 'coordctr'
      ? 'Roteiro da Controladoria e Sucesso'
      : `Roteiro de hoje — ${sessao.nome}`;

  return (
    <div className="space-y-5">
      <div className="rounded-xl border border-ma-line bg-ma-surface p-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="font-semibold text-base">{rotuloModo}</div>
          <div className="text-xs text-ma-muted">
            Perfil: <b>{sessao.perfil_nome}</b> · Aperte{' '}
            <kbd className="px-1.5 py-0.5 bg-white border border-ma-line rounded text-[11px]">Ctrl+K</kbd> para pular para qualquer módulo.
          </div>
        </div>
        <div className="flex flex-wrap gap-1.5">
          {sessao.prazos && (
            <button
              type="button"
              onClick={() => onNavegar('painelprazos')}
              className="px-3 py-1.5 rounded-full bg-white border border-ma-line text-xs font-semibold hover:border-ma-brand cursor-pointer"
            >
              Painel de prazos ({prazosQ1.length} Q1)
            </button>
          )}
          <button
            type="button"
            onClick={() => onNavegar('esteira')}
            className="px-3 py-1.5 rounded-full bg-white border border-ma-line text-xs font-semibold hover:border-ma-brand cursor-pointer"
          >
            Esteira de peças
          </button>
          <button
            type="button"
            onClick={() => onNavegar('biblioteca')}
            className="px-3 py-1.5 rounded-full bg-white border border-ma-line text-xs font-semibold hover:border-ma-brand cursor-pointer"
          >
            Biblioteca / POPs
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        {/* Check-in rápido do dia */}
        <section className="rounded-xl border border-ma-line bg-white p-4 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="font-semibold text-base">Check-in de hoje ({hojeIso})</h2>
            <button
              type="button"
              onClick={() => onNavegar('checkins')}
              className="text-xs text-ma-brand underline cursor-pointer"
            >
              Histórico completo
            </button>
          </div>

          {checkinHoje ? (
            <div className="rounded-lg bg-emerald-50 border border-emerald-200 p-3.5 text-sm space-y-1">
              <div className="text-xs font-semibold text-emerald-800">Check-in registrado hoje</div>
              {checkinHoje.fiz && <div><b>Fiz:</b> {checkinHoje.fiz}</div>}
              {checkinHoje.vou && <div><b>Vou fazer:</b> {checkinHoje.vou}</div>}
              {checkinHoje.trava && <div className="text-red-700"><b>Me trava:</b> {checkinHoje.trava}</div>}
            </div>
          ) : (
            <form onSubmit={salvarCheckinRapido} className="space-y-2.5">
              <input
                placeholder="1. O que fiz desde a última reunião?"
                value={form.fiz}
                onChange={(e) => setForm({ ...form, fiz: e.target.value })}
                className="w-full rounded-lg border border-ma-line px-3 py-2 text-sm"
              />
              <input
                placeholder="2. O que vou fazer hoje?"
                value={form.vou}
                onChange={(e) => setForm({ ...form, vou: e.target.value })}
                className="w-full rounded-lg border border-ma-line px-3 py-2 text-sm"
              />
              <input
                placeholder="3. Algo me trava? (opcional)"
                value={form.trava}
                onChange={(e) => setForm({ ...form, trava: e.target.value })}
                className="w-full rounded-lg border border-ma-line px-3 py-2 text-sm"
              />
              <button
                type="submit"
                disabled={salvando}
                className="px-4 py-2 rounded-lg bg-ma-brand text-white text-sm font-semibold cursor-pointer disabled:opacity-60"
              >
                {salvando ? 'Salvando…' : 'Registrar check-in do dia'}
              </button>
            </form>
          )}
        </section>

        {/* Projetos ativos */}
        <section className="rounded-xl border border-ma-line bg-white p-4 space-y-2">
          <div className="flex items-center justify-between">
            <h2 className="font-semibold text-base">Projetos ativos</h2>
            <button
              type="button"
              onClick={() => onNavegar('projetos')}
              className="text-xs text-ma-brand underline cursor-pointer"
            >
              Abrir projetos
            </button>
          </div>
          {projetos.length === 0 ? (
            <p className="text-sm text-ma-muted">Nenhum projeto ativo no banco.</p>
          ) : (
            <ul className="divide-y divide-ma-line/60 text-sm">
              {projetos.map((p) => {
                const etapas = p.etapas || [];
                const pct = etapas.length
                  ? Math.round((etapas.filter((e) => e.ok).length / etapas.length) * 100)
                  : 0;
                return (
                  <li key={p.id} className="py-2.5 flex items-center justify-between gap-2">
                    <div>
                      <div className="font-semibold">{p.titulo}</div>
                      <div className="text-xs text-ma-muted">
                        {p.setor} · {p.responsavel} · {p.situacao}
                      </div>
                    </div>
                    <span className="text-xs font-semibold text-ma-muted">{pct}%</span>
                  </li>
                );
              })}
            </ul>
          )}
        </section>
      </div>

      {/* Prazos críticos se o perfil tem acesso */}
      {sessao.prazos && (
        <section className="rounded-xl border border-ma-line bg-white p-4 space-y-2">
          <div className="flex items-center justify-between">
            <h2 className="font-semibold text-base">Prazos Q1 — Atenção imediata</h2>
            <button
              type="button"
              onClick={() => onNavegar('painelprazos')}
              className="text-xs text-ma-brand underline cursor-pointer"
            >
              Ver matriz completa
            </button>
          </div>
          {prazosQ1.length === 0 ? (
            <p className="text-sm text-ma-muted">Nenhum prazo Q1 no snapshot atual.</p>
          ) : (
            <ul className="divide-y divide-ma-line/60 text-sm">
              {prazosQ1.slice(0, 6).map((x, idx) => (
                <li key={x.id || idx} className="py-2">
                  <div className="font-semibold">{x.titulo}</div>
                  <div className="text-xs text-ma-muted">
                    {x.processo} · {x.quadro} {x.responsaveis ? `· ${x.responsaveis}` : ''}{' '}
                    {x.fatal ? `· fatal ${x.fatal}` : ''}
                  </div>
                </li>
              ))}
            </ul>
          )}
        </section>
      )}
    </div>
  );
}