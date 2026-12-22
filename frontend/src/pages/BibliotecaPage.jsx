import { useEffect, useState } from 'react';
import { apiFetch } from '../api';

export default function BibliotecaPage() {
  const [dados, setDados] = useState(null);
  const [erro, setErro] = useState('');
  const [aba, setAba] = useState('manuais');
  const [busca, setBusca] = useState('');
  const [filtroArea, setFiltroArea] = useState('');

  useEffect(() => {
    apiFetch('/privado/biblioteca.json')
      .then(setDados)
      .catch((e) => setErro(e.message));
  }, []);

  if (erro) {
    return (
      <div className="rounded-xl border border-ma-line bg-ma-surface p-5 text-sm">
        <b>Biblioteca indisponível:</b> {erro}
      </div>
    );
  }
  if (!dados) return <p className="text-sm text-ma-muted">Carregando biblioteca…</p>;

  const q = busca.trim().toLowerCase();
  const manuais = (dados.manuais || []).filter(
    (m) =>
      (!filtroArea || m.area === filtroArea) &&
      (!q || `${m.titulo} ${m.area} ${m.descricao}`.toLowerCase().includes(q))
  );
  const cursos = (dados.cursos || []).filter(
    (c) =>
      (!filtroArea || c.area === filtroArea) &&
      (!q || `${c.titulo} ${c.area} ${c.publico} ${c.descricao}`.toLowerCase().includes(q))
  );
  const nota = dados.nota_tecnica || [];

  const areas = [
    ...new Set(
      (aba === 'cursos' ? dados.cursos || [] : dados.manuais || [])
        .map((x) => x.area)
        .filter(Boolean)
    ),
  ].sort();

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap gap-2">
        {[
          ['manuais', `POPs e Manuais (${(dados.manuais || []).length})`],
          ['cursos', `Cursos e Capacitação (${(dados.cursos || []).length})`],
          ['nota', `Nota Técnica (${nota.length})`],
        ].map(([id, label]) => (
          <button
            key={id}
            type="button"
            onClick={() => {
              setAba(id);
              setFiltroArea('');
            }}
            className={`px-4 py-1.5 rounded-full text-xs font-semibold border cursor-pointer ${
              aba === id ? 'bg-ma-brand text-white border-ma-brand' : 'bg-white border-ma-line'
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      {aba !== 'nota' && (
        <div className="flex flex-wrap gap-2">
          <input
            type="search"
            value={busca}
            onChange={(e) => setBusca(e.target.value)}
            placeholder="Buscar por título, setor ou assunto"
            className="flex-1 min-w-56 rounded-lg border border-ma-line px-3 py-1.5 text-sm"
          />
          <select
            value={filtroArea}
            onChange={(e) => setFiltroArea(e.target.value)}
            className="rounded-lg border border-ma-line px-3 py-1.5 text-sm bg-white"
          >
            <option value="">Todas as áreas</option>
            {areas.map((a) => (
              <option key={a} value={a}>
                {a}
              </option>
            ))}
          </select>
        </div>
      )}

      {aba === 'manuais' && (
        <section className="rounded-xl border border-ma-line bg-white p-4">
          {manuais.length === 0 ? (
            <p className="text-sm text-ma-muted">Nenhum manual encontrado.</p>
          ) : (
            <ul className="divide-y divide-ma-line/60 text-sm">
              {manuais.map((m, i) => (
                <li key={i} className="py-3 flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <div className="flex items-center gap-2 flex-wrap">
                      {m.area && (
                        <span className="px-2 py-0.5 rounded-full text-xs font-semibold bg-ma-surface border border-ma-line">
                          {m.area}
                        </span>
                      )}
                      <span className="font-semibold">{m.titulo}</span>
                    </div>
                    {m.descricao && <div className="text-xs text-ma-muted mt-0.5">{m.descricao}</div>}
                  </div>
                  {m.link && (
                    <a
                      href={m.link}
                      target="_blank"
                      rel="noreferrer"
                      className="px-3 py-1 rounded-full border border-ma-line text-xs font-semibold text-ma-brand hover:border-ma-brand"
                    >
                      Abrir documento
                    </a>
                  )}
                </li>
              ))}
            </ul>
          )}
        </section>
      )}

      {aba === 'cursos' && (
        <section className="rounded-xl border border-ma-line bg-white p-4">
          {cursos.length === 0 ? (
            <p className="text-sm text-ma-muted">Nenhum curso encontrado.</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm border-collapse">
                <thead>
                  <tr className="border-b border-ma-line text-left text-xs uppercase text-ma-muted">
                    <th className="py-2 pr-3">Curso / Trilha</th>
                    <th className="py-2 pr-3">Área</th>
                    <th className="py-2 pr-3">Público / Carga</th>
                    <th className="py-2">Acesso</th>
                  </tr>
                </thead>
                <tbody>
                  {cursos.map((c, i) => (
                    <tr key={i} className="border-b border-ma-line/60">
                      <td className="py-2.5 pr-3">
                        <div className="font-semibold">{c.titulo}</div>
                        {c.descricao && <div className="text-xs text-ma-muted">{c.descricao}</div>}
                      </td>
                      <td className="py-2.5 pr-3 text-xs">{c.area || 'Geral'}</td>
                      <td className="py-2.5 pr-3 text-xs text-ma-muted">{c.publico || '—'}</td>
                      <td className="py-2.5 text-xs">
                        {c.link ? (
                          <a
                            href={c.link}
                            target="_blank"
                            rel="noreferrer"
                            className="text-ma-brand underline font-semibold"
                          >
                            Acessar
                          </a>
                        ) : (
                          '—'
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      )}

      {aba === 'nota' && (
        <section className="rounded-xl border border-ma-line bg-white p-4 space-y-2">
          <h2 className="font-semibold text-base">Como não quebrar a automação</h2>
          <div className="overflow-x-auto">
            <table className="w-full text-sm border-collapse">
              <thead>
                <tr className="border-b border-ma-line text-left text-xs uppercase text-ma-muted">
                  <th className="py-2 pr-3">Regra / Padrão</th>
                  <th className="py-2 pr-3">Como fazer</th>
                  <th className="py-2">O que quebra se mudar</th>
                </tr>
              </thead>
              <tbody>
                {nota.map((n, i) => (
                  <tr key={i} className="border-b border-ma-line/60">
                    <td className="py-2.5 pr-3 font-semibold">{n.regra}</td>
                    <td className="py-2.5 pr-3">{n.como}</td>
                    <td className="py-2.5 text-xs text-red-700">{n.impacto}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </div>
  );
}