import { useEffect, useState } from 'react';
import { apiFetch } from '../api';

export default function ComercialPage({ onNavegar }) {
  const [dados, setDados] = useState(null);
  const [erro, setErro] = useState('');
  const [busca, setBusca] = useState('');

  useEffect(() => {
    apiFetch('/privado/comercial-kommo.json')
      .then(setDados)
      .catch((e) => setErro(e.message));
  }, []);

  if (erro) {
    return (
      <div className="rounded-xl border border-ma-line bg-ma-surface p-5 text-sm">
        <b>Snapshot comercial (Kommo) indisponível:</b> {erro}
      </div>
    );
  }
  if (!dados) return <p className="text-sm text-ma-muted">Carregando funil comercial…</p>;

  const etapas = dados.etapas || [];
  const maxEtapa = Math.max(1, ...etapas.map((e) => e.total || 0));
  const q = busca.trim().toLowerCase();
  const retornos = (dados.retornos_atrasados || []).filter(
    (r) => !q || `${r.lead} ${r.responsavel} ${r.etapa} ${r.area}`.toLowerCase().includes(q)
  );

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-ma-muted">
        <div>
          Fonte: <b>{dados.fonte || 'Kommo CRM'}</b> · atualizado em {dados.gerado_em?.replace('T', ' ')}
        </div>
        <button
          type="button"
          onClick={() => onNavegar('parceiros')}
          className="px-3 py-1 rounded-full border border-ma-line text-xs font-semibold text-[#161213] hover:border-ma-brand cursor-pointer"
        >
          Abrir banco de parceiros
        </button>
      </div>

      {/* KPIs */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        <div className="rounded-xl border border-ma-line bg-ma-surface p-3.5">
          <div className="text-2xl font-bold">{dados.resumo?.leads_hoje ?? 0}</div>
          <div className="text-xs text-ma-muted">leads hoje</div>
        </div>
        <div className="rounded-xl border border-ma-line bg-ma-surface p-3.5">
          <div className="text-2xl font-bold">{dados.resumo?.leads_7d ?? 0}</div>
          <div className="text-xs text-ma-muted">leads nos últimos 7 dias</div>
        </div>
        <div className="rounded-xl border border-ma-line bg-ma-surface p-3.5">
          <div className="text-2xl font-bold text-blue-700">{dados.resumo?.em_andamento ?? 0}</div>
          <div className="text-xs text-ma-muted">em andamento no funil</div>
        </div>
        <div className="rounded-xl border border-ma-line bg-ma-surface p-3.5">
          <div className={`text-2xl font-bold ${retornos.length ? 'text-red-700' : ''}`}>
            {dados.resumo?.retornos_atrasados ?? retornos.length}
          </div>
          <div className="text-xs text-ma-muted">retornos atrasados</div>
        </div>
      </div>

      {/* Barras do funil */}
      <section className="rounded-xl border border-ma-line bg-white p-4 space-y-3">
        <h2 className="font-semibold text-base">Distribuição por etapa do funil</h2>
        <div className="space-y-2.5">
          {etapas.map((et, i) => {
            const pct = Math.round(((et.total || 0) / maxEtapa) * 100);
            return (
              <div key={i} className="space-y-1">
                <div className="flex justify-between text-xs">
                  <span className="font-medium">{et.nome}</span>
                  <span className="font-semibold">{et.total}</span>
                </div>
                <div className="h-2 rounded-full bg-ma-surface overflow-hidden">
                  <div className="h-full bg-ma-brand rounded-full" style={{ width: `${pct}%` }} />
                </div>
              </div>
            );
          })}
        </div>
      </section>

      {/* Retornos atrasados */}
      <section className="rounded-xl border border-ma-line bg-white p-4 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="font-semibold text-base">Retornos atrasados ({retornos.length})</h2>
          <input
            type="search"
            value={busca}
            onChange={(e) => setBusca(e.target.value)}
            placeholder="Filtrar lead, área ou responsável"
            className="rounded-lg border border-ma-line px-3 py-1.5 text-sm w-full sm:w-64"
          />
        </div>
        {retornos.length === 0 ? (
          <p className="text-sm text-ma-muted">Nenhum retorno atrasado encontrado.</p>
        ) : (
          <ul className="divide-y divide-ma-line/60 text-sm">
            {retornos.map((r, i) => (
              <li key={r.id || i} className="py-2.5 flex flex-wrap items-center justify-between gap-2">
                <div>
                  <div className="font-semibold">{r.lead}</div>
                  <div className="text-xs text-ma-muted">
                    {r.etapa} · {r.area} · Resp.: <b>{r.responsavel}</b>
                  </div>
                </div>
                <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-red-100 text-red-800">
                  {r.dias_sem_retorno} dia(s) sem retorno
                </span>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}