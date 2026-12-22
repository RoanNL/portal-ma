import { useEffect, useState } from 'react';
import { apiFetch } from '../api';

export default function CheckinsPage({ sessao }) {
  const [aba, setAba] = useState('checkins');
  const [checkins, setCheckins] = useState([]);
  const [problemas, setProblemas] = useState([]);
  const [ci, setCi] = useState({ tipo: 'Daily (fiz, vou fazer, me trava)', fiz: '', vou: '', trava: '', humor: '' });
  const [pb, setPb] = useState({ onde: 'Portal', gravidade: 'média', texto: '' });
  const [aviso, setAviso] = useState('');

  async function carregar() {
    const [c, p] = await Promise.all([
      apiFetch('/privado/banco/checkins.json'),
      apiFetch('/privado/banco/problemas.json'),
    ]);
    setCheckins((c || []).slice().reverse());
    setProblemas((p || []).slice().reverse());
  }

  useEffect(() => {
    carregar();
  }, []);

  async function enviarCheckin(e) {
    e.preventDefault();
    if (!ci.fiz && !ci.vou && !ci.trava) return;
    await apiFetch('/banco?nome=checkins', {
      method: 'POST',
      body: { ...ci, pessoa: sessao.nome, data: new Date().toISOString().slice(0, 10) },
    });
    setCi({ ...ci, fiz: '', vou: '', trava: '', humor: '' });
    setAviso('Check-in registrado.');
    await carregar();
  }

  async function enviarProblema(e) {
    e.preventDefault();
    if (!pb.texto.trim()) return;
    await apiFetch('/banco?nome=problemas', {
      method: 'POST',
      body: { ...pb, pessoa: sessao.nome, situacao: 'aberto', pagina: '#checkins' },
    });
    setPb({ ...pb, texto: '' });
    setAviso('Problema registrado na fila.');
    await carregar();
  }

  async function resolverProblema(id) {
    await apiFetch('/banco?nome=problemas', {
      method: 'POST',
      body: { id, situacao: 'resolvido' },
    });
    await carregar();
  }

  return (
    <div className="space-y-5">
      <div className="flex gap-2">
        <button
          type="button"
          onClick={() => setAba('checkins')}
          className={`px-4 py-1.5 rounded-full text-sm font-semibold border cursor-pointer ${
            aba === 'checkins' ? 'bg-ma-brand text-white border-ma-brand' : 'border-ma-line bg-white'
          }`}
        >
          Check-ins ({checkins.length})
        </button>
        <button
          type="button"
          onClick={() => setAba('problemas')}
          className={`px-4 py-1.5 rounded-full text-sm font-semibold border cursor-pointer ${
            aba === 'problemas' ? 'bg-ma-brand text-white border-ma-brand' : 'border-ma-line bg-white'
          }`}
        >
          Relatos de problema ({problemas.filter((x) => x.situacao !== 'resolvido').length} abertos)
        </button>
      </div>

      {aviso && <p className="text-xs font-semibold text-emerald-700">{aviso}</p>}

      {aba === 'checkins' ? (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
          <form onSubmit={enviarCheckin} className="rounded-xl border border-ma-line bg-white p-4 space-y-3">
            <h2 className="font-semibold text-base">Registrar check-in</h2>
            <select
              value={ci.tipo}
              onChange={(e) => setCi({ ...ci, tipo: e.target.value })}
              className="w-full rounded-lg border border-ma-line px-3 py-2 text-sm"
            >
              <option>Daily (fiz, vou fazer, me trava)</option>
              <option>Correção de peça</option>
              <option>Meu desenvolvimento</option>
              <option>Reunião de setor</option>
            </select>
            <textarea
              rows={2}
              placeholder="1. O que fiz desde a última reunião"
              value={ci.fiz}
              onChange={(e) => setCi({ ...ci, fiz: e.target.value })}
              className="w-full rounded-lg border border-ma-line px-3 py-2 text-sm"
            />
            <textarea
              rows={2}
              placeholder="2. O que vou fazer hoje"
              value={ci.vou}
              onChange={(e) => setCi({ ...ci, vou: e.target.value })}
              className="w-full rounded-lg border border-ma-line px-3 py-2 text-sm"
            />
            <textarea
              rows={2}
              placeholder="3. O que me trava"
              value={ci.trava}
              onChange={(e) => setCi({ ...ci, trava: e.target.value })}
              className="w-full rounded-lg border border-ma-line px-3 py-2 text-sm"
            />
            <select
              value={ci.humor}
              onChange={(e) => setCi({ ...ci, humor: e.target.value })}
              className="w-full rounded-lg border border-ma-line px-3 py-2 text-sm"
            >
              <option value="">Como você está hoje? (opcional)</option>
              <option>Bem</option>
              <option>Normal</option>
              <option>Sobrecarregado</option>
              <option>Precisando de ajuda</option>
            </select>
            <button
              type="submit"
              className="px-4 py-2 rounded-lg bg-ma-brand text-white text-sm font-semibold cursor-pointer"
            >
              Enviar check-in
            </button>
          </form>

          <section className="rounded-xl border border-ma-line bg-white p-4 space-y-3">
            <h2 className="font-semibold text-base">Últimos check-ins</h2>
            {checkins.length === 0 ? (
              <p className="text-sm text-ma-muted">Nenhum check-in registrado ainda.</p>
            ) : (
              <ul className="divide-y divide-ma-line/60">
                {checkins.slice(0, 20).map((c) => (
                  <li key={c.id} className="py-2.5 text-sm space-y-1">
                    <div className="flex items-center gap-2 flex-wrap">
                      <b>{c.pessoa}</b>
                      <span className="text-xs text-ma-muted">{c.data} · {c.tipo}</span>
                      {c.humor && (
                        <span className="px-2 py-0.5 rounded-full text-xs bg-ma-surface border border-ma-line">
                          {c.humor}
                        </span>
                      )}
                    </div>
                    {c.fiz && <div><b>Fiz:</b> {c.fiz}</div>}
                    {c.vou && <div><b>Vou fazer:</b> {c.vou}</div>}
                    {c.trava && <div className="text-red-700"><b>Me trava:</b> {c.trava}</div>}
                  </li>
                ))}
              </ul>
            )}
          </section>
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
          <form onSubmit={enviarProblema} className="rounded-xl border border-ma-line bg-white p-4 space-y-3">
            <h2 className="font-semibold text-base">Relatar problema da automação / portal</h2>
            <div className="grid grid-cols-2 gap-2">
              <select
                value={pb.onde}
                onChange={(e) => setPb({ ...pb, onde: e.target.value })}
                className="rounded-lg border border-ma-line px-3 py-2 text-sm"
              >
                <option>Portal</option>
                <option>Card no Juridiq</option>
                <option>Peça feita pela IA</option>
                <option>Rotina do Claude</option>
                <option>Mensagem ao cliente (JuriChat)</option>
                <option>Cliente crítico</option>
                <option>Outro</option>
              </select>
              <select
                value={pb.gravidade}
                onChange={(e) => setPb({ ...pb, gravidade: e.target.value })}
                className="rounded-lg border border-ma-line px-3 py-2 text-sm"
              >
                <option value="baixa">Gravidade: baixa</option>
                <option value="média">Gravidade: média</option>
                <option value="alta">Gravidade: alta</option>
              </select>
            </div>
            <textarea
              rows={4}
              required
              placeholder="Descreva o que aconteceu (processo, card, tela)"
              value={pb.texto}
              onChange={(e) => setPb({ ...pb, texto: e.target.value })}
              className="w-full rounded-lg border border-ma-line px-3 py-2 text-sm"
            />
            <button
              type="submit"
              className="px-4 py-2 rounded-lg bg-ma-brand text-white text-sm font-semibold cursor-pointer"
            >
              Registrar problema
            </button>
          </form>

          <section className="rounded-xl border border-ma-line bg-white p-4 space-y-3">
            <h2 className="font-semibold text-base">Problemas relatados</h2>
            {problemas.length === 0 ? (
              <p className="text-sm text-ma-muted">Nenhum relato registrado.</p>
            ) : (
              <ul className="divide-y divide-ma-line/60">
                {problemas.slice(0, 20).map((p) => (
                  <li key={p.id} className="py-2.5 text-sm space-y-1">
                    <div className="flex items-center justify-between gap-2">
                      <div>
                        <span
                          className={`inline-block mr-2 px-2 py-0.5 rounded-full text-xs font-semibold ${
                            p.situacao === 'resolvido'
                              ? 'bg-emerald-100 text-emerald-800'
                              : p.gravidade === 'alta'
                              ? 'bg-red-100 text-red-800'
                              : 'bg-amber-100 text-amber-800'
                          }`}
                        >
                          {p.situacao === 'resolvido' ? 'resolvido' : p.gravidade}
                        </span>
                        <b>{p.onde}</b>
                      </div>
                      {p.situacao !== 'resolvido' && (
                        <button
                          type="button"
                          onClick={() => resolverProblema(p.id)}
                          className="px-2.5 py-0.5 rounded-full border border-ma-line text-xs hover:border-emerald-600 cursor-pointer"
                        >
                          Marcar resolvido
                        </button>
                      )}
                    </div>
                    <p>{p.texto}</p>
                    <div className="text-xs text-ma-muted">
                      {p.pessoa} · {p.criado_em?.replace('T', ' ')}
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </section>
        </div>
      )}
    </div>
  );
}