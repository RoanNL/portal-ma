import { useEffect, useState } from 'react';
import { apiFetch } from '../api';

const SITUACOES = ['proposto', 'em andamento', 'em risco', 'atrasado', 'concluído', 'pausado'];

export default function ProjetosPage({ sessao }) {
  const [lista, setLista] = useState([]);
  const [carregando, setCarregando] = useState(true);
  const [form, setForm] = useState({
    titulo: '',
    setor: 'Geral',
    responsavel: sessao.nome,
    inicio: '',
    fim: '',
    indicador: '',
    etapasTexto: '',
  });
  const [msg, setMsg] = useState('');

  async function carregar() {
    try {
      const data = await apiFetch('/privado/banco/projetos.json');
      setLista(data || []);
    } finally {
      setCarregando(false);
    }
  }

  useEffect(() => {
    carregar();
  }, []);

  async function criarProjeto(e) {
    e.preventDefault();
    if (!form.titulo.trim() || !form.responsavel.trim()) {
      setMsg('Preencha título e responsável.');
      return;
    }
    const etapas = form.etapasTexto
      .split('\n')
      .map((s) => s.trim())
      .filter(Boolean)
      .map((t) => ({ t, ok: false }));

    await apiFetch('/banco?nome=projetos', {
      method: 'POST',
      body: {
        titulo: form.titulo.trim(),
        setor: form.setor.trim() || 'Geral',
        responsavel: form.responsavel.trim(),
        inicio: form.inicio || null,
        fim: form.fim || null,
        indicador: form.indicador.trim(),
        etapas,
        situacao: 'proposto',
        origem: `Criado no Portal MA por ${sessao.nome}`,
      },
    });
    setForm({ ...form, titulo: '', indicador: '', etapasTexto: '' });
    setMsg('Projeto criado no PostgreSQL.');
    await carregar();
  }

  async function alternarEtapa(proj, idx) {
    const etapas = (proj.etapas || []).map((et, i) => (i === idx ? { ...et, ok: !et.ok } : et));
    await apiFetch('/banco?nome=projetos', {
      method: 'POST',
      body: {
        id: proj.id,
        etapas,
        situacao: proj.situacao === 'proposto' ? 'em andamento' : proj.situacao,
        mexeu: sessao.nome,
      },
    });
    await carregar();
  }

  async function mudarSituacao(proj, situacao) {
    await apiFetch('/banco?nome=projetos', {
      method: 'POST',
      body: { id: proj.id, situacao, mexeu: sessao.nome },
    });
    await carregar();
  }

  async function definirBonus(proj, bonus) {
    await apiFetch('/banco?nome=projetos', {
      method: 'POST',
      body: { id: proj.id, bonus, bonus_em: new Date().toISOString().slice(0, 10) },
    });
    await carregar();
  }

  return (
    <div className="space-y-5">
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        <div className="rounded-xl border border-ma-line bg-ma-surface p-3.5">
          <div className="text-2xl font-bold">{lista.length}</div>
          <div className="text-xs text-ma-muted">projetos no banco</div>
        </div>
        <div className="rounded-xl border border-ma-line bg-ma-surface p-3.5">
          <div className="text-2xl font-bold text-blue-700">
            {lista.filter((p) => p.situacao === 'em andamento').length}
          </div>
          <div className="text-xs text-ma-muted">em andamento</div>
        </div>
        <div className="rounded-xl border border-ma-line bg-ma-surface p-3.5">
          <div className="text-2xl font-bold text-red-700">
            {lista.filter((p) => ['atrasado', 'em risco'].includes(p.situacao)).length}
          </div>
          <div className="text-xs text-ma-muted">em risco / atrasados</div>
        </div>
        <div className="rounded-xl border border-ma-line bg-ma-surface p-3.5">
          <div className="text-2xl font-bold text-emerald-700">
            {lista.filter((p) => p.situacao === 'concluído').length}
          </div>
          <div className="text-xs text-ma-muted">concluídos</div>
        </div>
      </div>

      <form onSubmit={criarProjeto} className="rounded-xl border border-ma-line bg-white p-4 space-y-3">
        <h2 className="font-semibold text-base">Novo projeto (1 a 3 meses)</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          <input
            required
            placeholder="Título do projeto"
            value={form.titulo}
            onChange={(e) => setForm({ ...form, titulo: e.target.value })}
            className="rounded-lg border border-ma-line px-3 py-2 text-sm"
          />
          <input
            placeholder="Setor"
            value={form.setor}
            onChange={(e) => setForm({ ...form, setor: e.target.value })}
            className="rounded-lg border border-ma-line px-3 py-2 text-sm"
          />
          <input
            required
            placeholder="Responsável"
            value={form.responsavel}
            onChange={(e) => setForm({ ...form, responsavel: e.target.value })}
            className="rounded-lg border border-ma-line px-3 py-2 text-sm"
          />
          <input
            type="date"
            value={form.inicio}
            onChange={(e) => setForm({ ...form, inicio: e.target.value })}
            className="rounded-lg border border-ma-line px-3 py-2 text-sm"
          />
          <input
            type="date"
            value={form.fim}
            onChange={(e) => setForm({ ...form, fim: e.target.value })}
            className="rounded-lg border border-ma-line px-3 py-2 text-sm"
          />
          <input
            placeholder="Indicador / meta a atingir"
            value={form.indicador}
            onChange={(e) => setForm({ ...form, indicador: e.target.value })}
            className="rounded-lg border border-ma-line px-3 py-2 text-sm"
          />
        </div>
        <textarea
          rows={2}
          placeholder="Etapas (uma por linha)"
          value={form.etapasTexto}
          onChange={(e) => setForm({ ...form, etapasTexto: e.target.value })}
          className="w-full rounded-lg border border-ma-line px-3 py-2 text-sm"
        />
        <div className="flex items-center gap-3">
          <button
            type="submit"
            className="px-4 py-2 rounded-lg bg-ma-brand text-white text-sm font-semibold cursor-pointer hover:bg-[#a80f0f]"
          >
            Criar projeto
          </button>
          {msg && <span className="text-xs text-emerald-700 font-medium">{msg}</span>}
        </div>
      </form>

      <div className="space-y-3">
        {carregando ? (
          <p className="text-sm text-ma-muted">Carregando projetos…</p>
        ) : lista.length === 0 ? (
          <p className="text-sm text-ma-muted">Nenhum projeto cadastrado ainda.</p>
        ) : (
          lista.map((p) => {
            const etapas = p.etapas || [];
            const feitas = etapas.filter((x) => x.ok).length;
            const pct = etapas.length ? Math.round((feitas / etapas.length) * 100) : 0;
            return (
              <div key={p.id} className="rounded-xl border border-ma-line bg-white p-4 space-y-3">
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div>
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className="px-2 py-0.5 rounded-full text-xs font-semibold bg-ma-surface border border-ma-line">
                        {p.situacao}
                      </span>
                      <h3 className="font-bold text-base">{p.titulo}</h3>
                    </div>
                    <p className="text-xs text-ma-muted mt-0.5">
                      {p.setor} · Responsável: <b>{p.responsavel}</b>
                      {p.fim ? ` · até ${p.fim}` : ''}
                      {p.indicador ? ` · Meta: ${p.indicador}` : ''}
                    </p>
                  </div>
                  <div className="text-xs font-semibold text-ma-muted">{pct}% concluído</div>
                </div>

                <div className="h-1.5 rounded-full bg-ma-surface overflow-hidden">
                  <div className="h-full bg-emerald-600 transition-all" style={{ width: `${pct}%` }} />
                </div>

                {etapas.length > 0 && (
                  <ul className="space-y-1.5">
                    {etapas.map((et, idx) => (
                      <li key={idx} className="text-sm">
                        <label className="inline-flex items-center gap-2 cursor-pointer">
                          <input
                            type="checkbox"
                            checked={!!et.ok}
                            onChange={() => alternarEtapa(p, idx)}
                            className="accent-ma-brand"
                          />
                          <span className={et.ok ? 'line-through text-ma-muted' : ''}>{et.t}</span>
                        </label>
                      </li>
                    ))}
                  </ul>
                )}

                <div className="flex flex-wrap items-center gap-1.5 pt-2 border-t border-ma-line/60">
                  {SITUACOES.map((s) => (
                    <button
                      key={s}
                      type="button"
                      onClick={() => mudarSituacao(p, s)}
                      className={`px-2.5 py-1 rounded-full text-xs border cursor-pointer ${
                        p.situacao === s
                          ? 'bg-ma-brand text-white border-ma-brand'
                          : 'border-ma-line hover:border-ma-muted'
                      }`}
                    >
                      {s}
                    </button>
                  ))}

                  {sessao.ceo && p.situacao === 'concluído' && (
                    <div className="ml-auto flex items-center gap-1.5 text-xs">
                      <span className="font-semibold">Bônus ({p.bonus}):</span>
                      <button
                        type="button"
                        onClick={() => definirBonus(p, 'liberado')}
                        className="px-2.5 py-1 rounded-full border border-emerald-600 text-emerald-700 cursor-pointer"
                      >
                        Liberar
                      </button>
                      <button
                        type="button"
                        onClick={() => definirBonus(p, 'não atingido')}
                        className="px-2.5 py-1 rounded-full border border-red-600 text-red-700 cursor-pointer"
                      >
                        Não atingiu
                      </button>
                    </div>
                  )}
                </div>
              </div>
            );
          })
        )}
      </div>
    </div>
  );
}