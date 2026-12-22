import { useEffect, useState } from 'react';
import { apiFetch } from '../api';

const Q_STYLE = {
  Q1: 'border-l-red-600 bg-red-50/40',
  Q2: 'border-l-amber-500 bg-amber-50/40',
  Q3: 'border-l-blue-600 bg-blue-50/40',
  Q4: 'border-l-neutral-400 bg-ma-surface',
};

const Q_NOME = {
  Q1: 'Fazer agora',
  Q2: 'Agendar',
  Q3: 'Delegar',
  Q4: 'Baixar ou descartar',
};

export default function PainelPrazosPage() {
  const [dados, setDados] = useState(null);
  const [erro, setErro] = useState('');
  const [secaoId, setSecaoId] = useState('');
  const [quad, setQuad] = useState('');
  const [quadro, setQuadro] = useState('');
  const [busca, setBusca] = useState('');
  const [ordem, setOrdem] = useState('ref');

  useEffect(() => {
    apiFetch('/privado/painel-prazos.json')
      .then((res) => {
        setDados(res);
        setSecaoId(res.secoes?.[0]?.id || '');
      })
      .catch((e) => setErro(e.message));
  }, []);

  if (erro) {
    return (
      <div className="rounded-xl border border-ma-line bg-ma-surface p-5 text-sm">
        <b>Sem snapshot do Painel de Prazos:</b> {erro}
      </div>
    );
  }
  if (!dados) return <p className="text-sm text-ma-muted">Carregando painel de prazos…</p>;

  const secao = dados.secoes.find((s) => s.id === secaoId) || dados.secoes[0];
  const todos = secao?.itens || [];
  const quadros = [...new Set(todos.map((x) => x.quadro).filter(Boolean))].sort();
  const q = busca.trim().toLowerCase();

  let itens = todos.filter(
    (x) =>
      (!quad || x.quadrante === quad) &&
      (!quadro || x.quadro === quadro) &&
      (!q || `${x.titulo} ${x.processo} ${x.partes} ${x.responsaveis}`.toLowerCase().includes(q))
  );
  if (ordem === 'q') {
    itens = [...itens].sort(
      (a, b) => a.quadrante.localeCompare(b.quadrante) || (a.ref ?? 9999) - (b.ref ?? 9999)
    );
  }

  return (
    <div className="space-y-5">
      <div className="text-xs text-ma-muted space-y-1">
        <div>
          Fonte: <b>{dados.fonte}</b> · gerado em {dados.gerado_em?.replace('T', ' ')}
          {dados.conferencia_pje ? ` · PJe: ${dados.conferencia_pje}` : ''}
        </div>
        {dados.regra?.dia_util && <div>Dias úteis: {dados.regra.dia_util}</div>}
      </div>

      {/* Matriz de Eisenhower */}
      <section className="rounded-xl border border-ma-line bg-white p-4 space-y-3">
        <h2 className="font-semibold text-base">Matriz de Eisenhower (clique para filtrar)</h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          {['Q1', 'Q2', 'Q3', 'Q4'].map((k) => {
            const ativo = quad === k;
            return (
              <button
                key={k}
                type="button"
                onClick={() => setQuad(ativo ? '' : k)}
                className={`text-left rounded-xl border border-ma-line border-l-4 p-3.5 cursor-pointer transition ${
                  Q_STYLE[k]
                } ${ativo ? 'ring-2 ring-ma-brand' : ''}`}
              >
                <div className="text-2xl font-bold">{dados.matriz?.[k] ?? 0}</div>
                <div className="text-sm font-semibold">
                  {k} · {Q_NOME[k]}
                </div>
                <div className="text-xs text-ma-muted">{dados.quadrantes?.[k]}</div>
              </button>
            );
          })}
        </div>
      </section>

      {/* Abas das seções */}
      <div className="flex flex-wrap gap-2">
        {dados.secoes.map((s) => (
          <button
            key={s.id}
            type="button"
            onClick={() => setSecaoId(s.id)}
            className={`px-3.5 py-1.5 rounded-full text-xs font-semibold border cursor-pointer ${
              s.id === secao?.id ? 'bg-ma-brand text-white border-ma-brand' : 'bg-white border-ma-line'
            }`}
          >
            {s.titulo} ({s.total})
          </button>
        ))}
      </div>

      {/* Filtros */}
      <div className="flex flex-wrap gap-2 items-center">
        <input
          type="search"
          value={busca}
          onChange={(e) => setBusca(e.target.value)}
          placeholder="Buscar processo, cliente, título ou pessoa"
          className="flex-1 min-w-56 rounded-lg border border-ma-line px-3 py-1.5 text-sm"
        />
        <select
          value={quadro}
          onChange={(e) => setQuadro(e.target.value)}
          className="rounded-lg border border-ma-line px-3 py-1.5 text-sm bg-white"
        >
          <option value="">Todos os quadros</option>
          {quadros.map((b) => (
            <option key={b} value={b}>
              {b}
            </option>
          ))}
        </select>
        <select
          value={ordem}
          onChange={(e) => setOrdem(e.target.value)}
          className="rounded-lg border border-ma-line px-3 py-1.5 text-sm bg-white"
        >
          <option value="ref">Ordem: prazo de referência</option>
          <option value="q">Ordem: quadrante, depois prazo</option>
        </select>
        {quad && (
          <button
            type="button"
            onClick={() => setQuad('')}
            className="px-3 py-1.5 rounded-lg border border-ma-line text-xs cursor-pointer"
          >
            Limpar {quad}
          </button>
        )}
      </div>

      {/* Lista de cards */}
      <section className="rounded-xl border border-ma-line bg-white p-4 space-y-2">
        <div className="flex items-baseline justify-between">
          <h2 className="font-semibold text-base">{secao?.titulo}</h2>
          <span className="text-xs text-ma-muted">{itens.length} card(s)</span>
        </div>
        {secao?.explica && <p className="text-xs text-ma-muted">{secao.explica}</p>}

        {itens.length === 0 ? (
          <p className="text-sm text-ma-muted py-3">Nenhum card nesta seção com os filtros atuais.</p>
        ) : (
          <ul className="divide-y divide-ma-line/70">
            {itens.slice(0, 120).map((x, idx) => (
              <li key={x.id || idx} className="py-3 text-sm space-y-1">
                <div className="flex flex-wrap gap-1.5 items-center text-xs">
                  <span className="px-2 py-0.5 rounded-full font-semibold bg-ma-surface border border-ma-line">
                    {x.quadrante} · {Q_NOME[x.quadrante]}
                  </span>
                  {x.ref !== null && x.ref !== undefined && (
                    <span
                      className={`px-2 py-0.5 rounded-full font-semibold ${
                        x.ref <= 2 ? 'bg-red-100 text-red-800' : 'bg-ma-surface text-ma-muted'
                      }`}
                    >
                      {x.ref < 0 ? `passou há ${Math.round(-x.ref)} d.ú.` : x.ref === 0 ? 'hoje' : `em ${Math.round(x.ref)} d.ú.`}
                    </span>
                  )}
                  {x.fatal && <span className="px-2 py-0.5 rounded-full bg-amber-100 text-amber-900">fatal {x.fatal}</span>}
                  {x.situacao_pje && <span className="px-2 py-0.5 rounded-full bg-blue-100 text-blue-900">PJe: {x.situacao_pje}</span>}
                </div>
                <div className="font-semibold">
                  {x.processo || 'Card sem processo ligado'}
                  {x.partes ? ` · ${x.partes}` : ''}
                </div>
                <div>{x.titulo}</div>
                <div className="text-xs text-ma-muted">
                  {x.quadro}
                  {x.coluna ? ` · ${x.coluna}` : ''}
                  {x.responsaveis ? ` · ${x.responsaveis}` : ''}
                </div>
                {x.problema && <div className="text-xs text-red-700"><b>Problema:</b> {x.problema}</div>}
                {x.verificar && <div className="text-xs text-emerald-800"><b>O que verificar:</b> {x.verificar}</div>}
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}