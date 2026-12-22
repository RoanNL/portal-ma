import { useEffect, useState } from 'react';
import { apiFetch } from '../api';
import {
  GraficoBarrasHorizontais,
  GraficoColunas,
  GraficoCurva,
  GraficoGauge,
  GraficoPizza,
} from '../components/GraficosMA';

export default function RelatoriosPage({ sessao }) {
  const [dados, setDados] = useState(null);
  const [erro, setErro] = useState('');

  useEffect(() => {
    apiFetch('/privado/relatorios.json')
      .then(setDados)
      .catch((e) => setErro(e.message));
  }, []);

  if (erro) {
    return (
      <div className="ma-card text-sm">
        <b>Sem snapshot de relatórios:</b> {erro}
      </div>
    );
  }
  if (!dados) return <p className="text-sm text-ma-muted">Carregando relatórios e gráficos…</p>;

  const podeValores = ['ceo', 'cfin'].includes(sessao.perfil);
  const g = dados.graficos || {};

  return (
    <div className="space-y-6">
      <p className="text-xs text-ma-muted">
        {podeValores
          ? 'Visão completa (CEO / Financeiro): valores em R$ liberados pelo servidor.'
          : 'Visão operacional: qualquer linha com R$ foi filtrada automaticamente no back-end.'}
      </p>

      {/* 1. KPIs + Velocímetros */}
      {(g.kpis || []).length > 0 && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3.5">
          {g.kpis.map((k, i) => (
            <div key={i} className={`ma-tile ${k.alerta ? 'alert' : ''}`}>
              <div className="n">{k.valor}</div>
              <div className="text-xs text-ma-muted mt-1">{k.label}</div>
            </div>
          ))}
        </div>
      )}

      {(g.gauges || []).length > 0 && (
        <section className="ma-card space-y-3">
          <h2 className="font-serif-ma text-lg font-semibold">Indicadores de meta (velocímetros)</h2>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 pt-1">
            {g.gauges.map((m, i) => (
              <GraficoGauge key={i} percentual={m.percentual} titulo={m.titulo} detalhe={m.detalhe} />
            ))}
          </div>
        </section>
      )}

      {/* 2. Relatório geral das execuções */}
      {dados.execucoes && (
        <section className="ma-card border-t-4 border-t-[var(--brand)] space-y-2">
          <h2 className="font-serif-ma text-lg font-semibold">
            {dados.execucoes.titulo || 'Relatório geral das execuções'}
          </h2>
          <div className="text-xs text-ma-muted">
            Atualizado em {dados.execucoes.atualizado?.replace('T', ' ')} ·{' '}
            {dados.execucoes.pendentes ?? 0} pendentes · {dados.execucoes.feitos ?? 0} feitos
          </div>
          <ul className="list-disc pl-5 text-sm space-y-1">
            {(dados.execucoes.resumo || []).map((linha, i) => (
              <li key={i}>{linha}</li>
            ))}
          </ul>
        </section>
      )}

      {/* 3. Pizzas (Donut) */}
      {((g.pizza_tarefas || []).length > 0 || (g.pizza_carteiras || []).length > 0) && (
        <div className="space-y-3">
          <h2 className="font-serif-ma text-xl font-semibold">Pizzas: quanto cada parte pesa</h2>
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            {(g.pizza_tarefas || []).length > 0 && (
              <section className="ma-card space-y-3">
                <h3 className="font-serif-ma text-base font-semibold">
                  Tarefas de execução: em dia ou vencidas <small className="font-sans text-xs text-ma-muted font-normal">Juridiq</small>
                </h3>
                <GraficoPizza dados={g.pizza_tarefas} rotuloCentro="tarefas" />
              </section>
            )}
            {(g.pizza_carteiras || []).length > 0 && (
              <section className="ma-card space-y-3">
                <h3 className="font-serif-ma text-base font-semibold">
                  Execuções por carteira <small className="font-sans text-xs text-ma-muted font-normal">processos</small>
                </h3>
                <GraficoPizza dados={g.pizza_carteiras} rotuloCentro="processos" />
              </section>
            )}
          </div>
        </div>
      )}

      {/* 4. Curvas + Colunas Verticais */}
      {(g.curva_mensal || (g.colunas_entregas || []).length > 0) && (
        <div className="space-y-3">
          <h2 className="font-serif-ma text-xl font-semibold">Curvas e colunas: evolução no tempo</h2>
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            {g.curva_mensal && (
              <section className="ma-card space-y-3">
                <h3 className="font-serif-ma text-base font-semibold">
                  Entradas vs. concluídas <small className="font-sans text-xs text-ma-muted font-normal">por mês</small>
                </h3>
                <GraficoCurva labels={g.curva_mensal.labels} series={g.curva_mensal.series} />
              </section>
            )}
            {(g.colunas_entregas || []).length > 0 && (
              <section className="ma-card space-y-3">
                <h3 className="font-serif-ma text-base font-semibold">
                  Peças protocoladas por mês <small className="font-sans text-xs text-ma-muted font-normal">colunas verticais</small>
                </h3>
                <GraficoColunas dados={g.colunas_entregas} />
              </section>
            )}
          </div>
        </div>
      )}

      {/* 5. Barras horizontais comparativas */}
      {((g.barras_setores || []).length > 0 || (g.barras_fases || []).length > 0) && (
        <div className="space-y-3">
          <h2 className="font-serif-ma text-xl font-semibold">Barras: comparações por setor e fase</h2>
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            {(g.barras_setores || []).length > 0 && (
              <section className="ma-card space-y-3">
                <h3 className="font-serif-ma text-base font-semibold">Onde estão os problemas hoje</h3>
                <GraficoBarrasHorizontais linhas={g.barras_setores} legendaA="críticos / vencidas" legendaB="em dia / atenção" />
              </section>
            )}
            {(g.barras_fases || []).length > 0 && (
              <section className="ma-card space-y-3">
                <h3 className="font-serif-ma text-base font-semibold">Execuções por fase</h3>
                <GraficoBarrasHorizontais linhas={g.barras_fases} />
              </section>
            )}
          </div>
        </div>
      )}

      {/* 6. Petições das coletivas */}
      {(dados.peticoes || []).length > 0 && (
        <section className="ma-card space-y-2">
          <h2 className="font-serif-ma text-lg font-semibold">Petições das coletivas para validar</h2>
          <ul className="divide-y divide-[var(--line)] text-sm">
            {dados.peticoes.map((p, i) => (
              <li key={p.id || i} className="py-2.5">
                <div className="font-semibold">{p.acao}</div>
                <div className="text-xs text-ma-muted">
                  {p.processo} · {p.grupos} {p.valor ? `· ${p.valor}` : ''}
                </div>
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}