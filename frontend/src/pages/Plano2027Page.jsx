import { useEffect, useState } from 'react';
import { apiFetch } from '../api';

export default function Plano2027Page({ sessao }) {
  const [dados, setDados] = useState(null);
  const [erro, setErro] = useState('');

  useEffect(() => {
    apiFetch('/privado/plano2027.json')
      .then(setDados)
      .catch((e) => setErro(e.message));
  }, []);

  if (erro) {
    return (
      <div className="rounded-xl border border-ma-line bg-ma-surface p-5 text-sm">
        <b>Plano 2027 indisponível:</b> {erro}
      </div>
    );
  }
  if (!dados) return <p className="text-sm text-ma-muted">Carregando Plano 2027…</p>;

  const metas = dados.metas || {};
  const ceo = sessao.ceo ? dados.ceo : null;

  return (
    <div className="space-y-5">
      <p className="text-xs text-ma-muted">
        Fonte: <b>{dados.fonte || 'Plano 2027'}</b> · atualizado em {dados.gerado_em?.replace('T', ' ')}.{' '}
        {ceo ? 'Visão completa com valores (CEO).' : 'Visão de metas por frente (sem valores financeiros).'}
      </p>

      {(metas.prioridades || []).length > 0 && (
        <section className="rounded-xl border border-ma-line bg-white p-4">
          <h2 className="font-semibold text-base mb-2">Prioridades — Começa em janeiro</h2>
          <ol className="list-decimal pl-5 space-y-1 text-sm">
            {metas.prioridades.map((p, i) => (
              <li key={i}>{p}</li>
            ))}
          </ol>
        </section>
      )}

      {(metas.frentes || []).length > 0 && (
        <section className="rounded-xl border border-ma-line bg-white p-4 space-y-3">
          <h2 className="font-semibold text-base">Frentes com dono e meta</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
            {metas.frentes.map((f, i) => (
              <div key={i} className="rounded-lg border border-ma-line bg-ma-surface p-3.5 space-y-1.5 text-sm">
                <h3 className="font-bold text-ma-brand">{f.frente}</h3>
                <p><b>Meta:</b> {f.meta}</p>
                {(f.acoes || []).length > 0 && (
                  <ul className="list-disc pl-4 text-xs text-ma-muted space-y-0.5">
                    {f.acoes.map((a, j) => (
                      <li key={j}>{a}</li>
                    ))}
                  </ul>
                )}
                <div className="text-xs pt-1"><b>Dono:</b> {f.dono}</div>
              </div>
            ))}
          </div>
        </section>
      )}

      {(metas.metas_acao || []).length > 0 && (
        <section className="rounded-xl border border-ma-line bg-white p-4">
          <h2 className="font-semibold text-base mb-2">Metas de ação</h2>
          <div className="overflow-x-auto">
            <table className="w-full text-sm border-collapse">
              <thead>
                <tr className="border-b border-ma-line text-left text-xs uppercase text-ma-muted">
                  <th className="py-2 pr-3">O quê</th>
                  <th className="py-2 pr-3">Meta</th>
                  <th className="py-2">Dono</th>
                </tr>
              </thead>
              <tbody>
                {metas.metas_acao.map((m, i) => (
                  <tr key={i} className="border-b border-ma-line/60">
                    <td className="py-2 pr-3">{m.o_que}</td>
                    <td className="py-2 pr-3 font-semibold">{m.valor}</td>
                    <td className="py-2">{m.dono}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      {ceo && (
        <section className="rounded-xl border-2 border-ma-brand/40 bg-white p-4 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="font-semibold text-base">Números financeiros do Plano (R$ mil)</h2>
            <span className="px-2 py-0.5 rounded-full text-xs font-semibold bg-red-100 text-red-800">
              só o CEO
            </span>
          </div>
          {(ceo.meses || []).length > 0 && (
            <div className="overflow-x-auto">
              <table className="w-full text-xs border-collapse">
                <thead>
                  <tr className="border-b border-ma-line text-left uppercase text-ma-muted">
                    <th className="py-1.5 pr-3">Mês</th>
                    <th className="py-1.5 pr-3">Faturamento</th>
                    <th className="py-1.5 pr-3">Custo</th>
                    <th className="py-1.5 pr-3">Resultado</th>
                    <th className="py-1.5 pr-3">Contratos</th>
                    <th className="py-1.5">Caixa</th>
                  </tr>
                </thead>
                <tbody>
                  {ceo.meses.map((m, i) => (
                    <tr key={i} className="border-b border-ma-line/60">
                      <td className="py-1.5 pr-3 font-semibold">{m.mes}</td>
                      <td className="py-1.5 pr-3">{m.faturamento}</td>
                      <td className="py-1.5 pr-3">{m.custo}</td>
                      <td className="py-1.5 pr-3">{m.resultado}</td>
                      <td className="py-1.5 pr-3">{m.contratos}</td>
                      <td className="py-1.5">{m.caixa}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      )}
    </div>
  );
}