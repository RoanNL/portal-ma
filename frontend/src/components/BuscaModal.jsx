import { useEffect, useState } from 'react';
import { montarMenu, TITULOS_PAGINAS } from '../config/menu';

export default function BuscaModal({ aberto, onFechar, perfilAtivo, podeAcessos, onNavegar }) {
  const [q, setQ] = useState('');

  useEffect(() => {
    if (aberto) setQ('');
  }, [aberto]);

  if (!aberto) return null;

  const itens = montarMenu(perfilAtivo, podeAcessos).flatMap((g) =>
    g.itens.map((it) => ({
      id: it.id,
      grupo: g.titulo,
      label: it.label,
      desc: (TITULOS_PAGINAS[it.id] || [])[1] || '',
    }))
  );

  // remove duplicados mantendo primeira ocorrência
  const unicos = [...new Map(itens.map((i) => [i.id, i])).values()];
  const termo = q.trim().toLowerCase();
  const filtrados = unicos.filter(
    (i) => !termo || `${i.label} ${i.desc} ${i.grupo}`.toLowerCase().includes(termo)
  );

  function escolher(id) {
    onNavegar(id);
    onFechar();
  }

  return (
    <div
      className="fixed inset-0 z-50 bg-black/45 flex items-start justify-center pt-[10vh] p-4"
      onClick={onFechar}
    >
      <div
        className="w-full max-w-lg rounded-2xl bg-white shadow-2xl border border-ma-line p-3 space-y-2"
        onClick={(e) => e.stopPropagation()}
      >
        <input
          autoFocus
          type="search"
          value={q}
          onChange={(e) => setQ(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Escape') onFechar();
            if (e.key === 'Enter' && filtrados[0]) escolher(filtrados[0].id);
          }}
          placeholder="Ir para página ou módulo… (Enter abre, Esc fecha)"
          className="w-full rounded-xl border border-ma-line px-3.5 py-2.5 text-sm focus:outline-2 focus:outline-ma-brand"
        />
        <ul className="max-h-72 overflow-y-auto divide-y divide-ma-line/50">
          {filtrados.length === 0 ? (
            <li className="p-3 text-xs text-ma-muted">Nenhum módulo encontrado.</li>
          ) : (
            filtrados.map((i) => (
              <li key={i.id}>
                <button
                  type="button"
                  onClick={() => escolher(i.id)}
                  className="w-full text-left px-3 py-2 hover:bg-ma-surface rounded-lg cursor-pointer"
                >
                  <div className="text-sm font-semibold">{i.label}</div>
                  <div className="text-xs text-ma-muted">
                    {i.grupo}
                    {i.desc ? ` · ${i.desc}` : ''}
                  </div>
                </button>
              </li>
            ))
          )}
        </ul>
      </div>
    </div>
  );
}