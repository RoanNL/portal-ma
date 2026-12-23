import { useEffect, useState } from 'react';
import { apiFetch } from '../api';
import OperacaoSetorView from '../components/OperacaoSetorView';

export default function ComercialPage({ onNavegar }) {
  const [aba, setAba] = useState('operacao');
  const [dados, setDados] = useState(null);
  const [erro, setErro] = useState('');
  const [busca, setBusca] = useState('');

  useEffect(() => {
    apiFetch('/privado/comercial-kommo.json')
      .then((res) => {
        setDados(res);
        setErro('');
      })
      .catch((e) => setErro(e.message));
  }, []);

  const etapas = dados?.etapas || [];
  const maxEtapa = Math.max(1, ...etapas.map((e) => e.total || 0));
  const q = busca.trim().toLowerCase();
  const retornos = (dados?.retornos_atrasados || []).filter(
    (r) => !q || `${r.lead} ${r.responsavel} ${r.etapa} ${r.area}`.toLowerCase().includes(q)
  );

  return (
    <div className="space-y-5">
      {/* Navegação interna do Comercial */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[var(--line)] pb-3">
        <div className="flex flex-wrap gap-2">
          {[
            ['operacao', 'Operação e Validações'],
            ['funil', 'Funil (Kommo)'],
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

        <button
          type="button"
          onClick={() => onNavegar('parceiros')}
          className="px-3 py-1.5 rounded-full border border-ma-line bg-white text-xs font-semibold text-[#161213] hover:border-ma-brand cursor-pointer"
        >
          Abrir banco de parceiros
        </button>
      </div>

      {aba === 'operacao' && (
        <OperacaoSetorView
          setor="comercial"
          categoriaInicial="proposta"
          tituloBanner="Comercial — Tarefas, Propostas, Follow-ups e Automação"
          descricaoBanner="Gerencie demandas comerciais, propostas para validação e alertas vindos das automações do Kommo em tempo real."
        />
      )}

      {aba === 'funil' && (
        <>
          {erro ? (
            <div className="ma-card bg-ma-surface text-sm">
              <b>Snapshot comercial (Kommo) indisponível:</b> {erro}
            </div>
          ) : !dados ? (
            <p className="text-sm text-ma-muted">Carregando funil comercial…</p>
          ) : (
            <div className="space-y-5">
              <div className="text-xs text-ma-muted">
                Fonte: <b>{dados.fonte || 'Kommo CRM'}</b> · atualizado em{' '}
                {dados.gerado_em?.replace('T', ' ')}
              </div>

              {/* KPIs */}
              <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                <div className="ma-tile">
                  <div className="n">{dados.resumo?.leads_hoje ?? 0}</div>
                  <div className="text-xs text-ma-muted mt-1">leads hoje</div>
                </div>
                <div className="ma-tile">
                  <div className="n">{dados.resumo?.leads_7d ?? 0}</div>
                  <div className="text-xs text-ma-muted mt-1">leads nos últimos 7 dias</div>
                </div>
                <div className="ma-tile">
                  <div className="n" style={{ color: 'var(--info)' }}>
                    {dados.resumo?.em_andamento ?? 0}
                  </div>
                  <div className="text-xs text-ma-muted mt-1">em andamento no funil</div>
                </div>
                <div className={`ma-tile ${retornos.length ? 'alert' : ''}`}>
                  <div className="n">{dados.resumo?.retornos_atrasados ?? retornos.length}</div>
                  <div className="text-xs text-ma-muted mt-1">retornos atrasados</div>
                </div>
              </div>

              {/* Barras do funil */}
              <section className="ma-card space-y-3">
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
              <section className="ma-card space-y-3">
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
                      <li
                        key={r.id || i}
                        className="py-2.5 flex flex-wrap items-center justify-between gap-2"
                      >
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
          )}
        </>
      )}
    </div>
  );
}