import { useEffect, useState } from 'react';
import { apiFetch } from '../api';

export default function ParceirosPage({ sessao }) {
  const [lista, setLista] = useState([]);
  const [novoPar, setNovoPar] = useState({ nome: '', area: '', contato: '', obs: '' });
  const [novoEnc, setNovoEnc] = useState({ cliente: '', area: '', motivo: '', autorizou: false });
  const [msg, setMsg] = useState('');

  async function carregar() {
    const data = await apiFetch('/privado/banco/parceiros.json');
    setLista(data || []);
  }

  useEffect(() => {
    carregar();
  }, []);

  const parceiros = lista.filter((x) => x.tipo !== 'encaminhamento');
  const encaminhamentos = lista.filter((x) => x.tipo === 'encaminhamento').slice().reverse();

  async function salvarParceiro(e) {
    e.preventDefault();
    if (!novoPar.nome.trim() || !novoPar.area.trim()) return;
    await apiFetch('/banco?nome=parceiros', {
      method: 'POST',
      body: { ...novoPar, tipo: 'parceiro', situacao: 'ativo', pessoa: sessao.nome },
    });
    setNovoPar({ nome: '', area: '', contato: '', obs: '' });
    setMsg('Parceiro cadastrado.');
    await carregar();
  }

  async function salvarEncaminhamento(e) {
    e.preventDefault();
    if (!novoEnc.cliente.trim()) return;
    if (!novoEnc.autorizou) {
      setMsg('LGPD: só encaminhe com autorização do cliente marcada.');
      return;
    }
    await apiFetch('/banco?nome=parceiros', {
      method: 'POST',
      body: {
        ...novoEnc,
        area: novoEnc.area || parceiros[0]?.area || 'Geral',
        tipo: 'encaminhamento',
        situacao: 'enviado',
        pessoa: sessao.nome,
      },
    });
    setNovoEnc({ cliente: '', area: '', motivo: '', autorizou: false });
    setMsg('Encaminhamento registrado.');
    await carregar();
  }

  async function mudarStatus(id, situacao) {
    await apiFetch('/banco?nome=parceiros', { method: 'POST', body: { id, situacao } });
    await carregar();
  }

  return (
    <div className="space-y-5">
      <div className="rounded-xl border border-blue-200 bg-blue-50 p-3.5 text-sm text-blue-950">
        <b>Regra LGPD:</b> nenhum caso é compartilhado com parceiro sem autorização expressa do cliente.
      </div>
      {msg && <p className="text-xs font-semibold text-ma-brand">{msg}</p>}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <section className="rounded-xl border border-ma-line bg-white p-4 space-y-3">
          <h2 className="font-semibold text-base">Parceiros por especialidade ({parceiros.length})</h2>
          <form onSubmit={salvarParceiro} className="grid grid-cols-1 sm:grid-cols-2 gap-2">
            <input
              required
              placeholder="Nome do parceiro"
              value={novoPar.nome}
              onChange={(e) => setNovoPar({ ...novoPar, nome: e.target.value })}
              className="rounded-lg border border-ma-line px-3 py-1.5 text-sm"
            />
            <input
              required
              placeholder="Especialidade (ex.: Saúde, Bancário)"
              value={novoPar.area}
              onChange={(e) => setNovoPar({ ...novoPar, area: e.target.value })}
              className="rounded-lg border border-ma-line px-3 py-1.5 text-sm"
            />
            <input
              placeholder="Contato"
              value={novoPar.contato}
              onChange={(e) => setNovoPar({ ...novoPar, contato: e.target.value })}
              className="rounded-lg border border-ma-line px-3 py-1.5 text-sm"
            />
            <button
              type="submit"
              className="rounded-lg bg-ma-brand text-white text-sm font-semibold py-1.5 cursor-pointer"
            >
              Cadastrar parceiro
            </button>
          </form>

          <ul className="divide-y divide-ma-line/60 text-sm">
            {parceiros.map((p) => (
              <li key={p.id} className="py-2">
                <b>{p.area}:</b> {p.nome}{' '}
                <span className="text-xs text-ma-muted">
                  {p.contato ? `· ${p.contato}` : ''} {p.obs ? `· ${p.obs}` : ''}
                </span>
              </li>
            ))}
          </ul>
        </section>

        <section className="rounded-xl border border-ma-line bg-white p-4 space-y-3">
          <h2 className="font-semibold text-base">Encaminhamentos ({encaminhamentos.length})</h2>
          <form onSubmit={salvarEncaminhamento} className="space-y-2">
            <input
              required
              placeholder="Nome do cliente"
              value={novoEnc.cliente}
              onChange={(e) => setNovoEnc({ ...novoEnc, cliente: e.target.value })}
              className="w-full rounded-lg border border-ma-line px-3 py-1.5 text-sm"
            />
            <input
              placeholder="Especialidade"
              value={novoEnc.area}
              onChange={(e) => setNovoEnc({ ...novoEnc, area: e.target.value })}
              className="w-full rounded-lg border border-ma-line px-3 py-1.5 text-sm"
            />
            <input
              placeholder="Demanda / motivo"
              value={novoEnc.motivo}
              onChange={(e) => setNovoEnc({ ...novoEnc, motivo: e.target.value })}
              className="w-full rounded-lg border border-ma-line px-3 py-1.5 text-sm"
            />
            <label className="flex items-center gap-2 text-xs">
              <input
                type="checkbox"
                checked={novoEnc.autorizou}
                onChange={(e) => setNovoEnc({ ...novoEnc, autorizou: e.target.checked })}
                className="accent-ma-brand"
              />
              Cliente autorizou o compartilhamento dos dados (LGPD)
            </label>
            <button
              type="submit"
              className="px-4 py-1.5 rounded-lg bg-ma-brand text-white text-sm font-semibold cursor-pointer"
            >
              Registrar encaminhamento
            </button>
          </form>

          <ul className="divide-y divide-ma-line/60 text-sm">
            {encaminhamentos.map((x) => (
              <li key={x.id} className="py-2.5 space-y-1">
                <div>
                  <span className="px-2 py-0.5 rounded-full text-xs font-semibold bg-ma-surface border border-ma-line mr-2">
                    {x.situacao}
                  </span>
                  <b>{x.cliente}</b> → {x.area}
                </div>
                <div className="text-xs text-ma-muted">{x.motivo}</div>
                <div className="flex flex-wrap gap-1">
                  {['enviado', 'aceito', 'atendido', 'recusado'].map((s) => (
                    <button
                      key={s}
                      type="button"
                      onClick={() => mudarStatus(x.id, s)}
                      className="px-2 py-0.5 rounded-full border border-ma-line text-xs cursor-pointer hover:border-ma-brand"
                    >
                      {s}
                    </button>
                  ))}
                </div>
              </li>
            ))}
          </ul>
        </section>
      </div>
    </div>
  );
}