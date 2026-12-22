import { useEffect, useState } from 'react';
import { apiFetch } from '../api';

const fmtData = (iso) => {
  if (!iso) return 'nunca entrou';
  const [d, h] = iso.split('T');
  const [a, m, dd] = d.split('-');
  return `${dd}/${m}/${a}${h ? ' ' + h.slice(0, 5) : ''}`;
};

export default function AcessosPage({ sessao }) {
  const [dados, setDados] = useState(null);
  const [busca, setBusca] = useState('');
  const [aviso, setAviso] = useState({ tipo: '', texto: '' });
  const [erro, setErro] = useState('');

  async function carregar() {
    try {
      const res = await apiFetch('/privado/acessos.json');
      setDados(res);
      setErro('');
    } catch (e) {
      setErro(e.message);
    }
  }

  useEffect(() => {
    carregar();
  }, []);

  async function executar(acao, email, nome, perfil = null) {
    const textos = {
      redefinir: `Voltar a senha de ${nome} para a data de nascimento?`,
      bloquear: `Bloquear o acesso de ${nome}?`,
      desbloquear: `Desbloquear o acesso de ${nome}?`,
      perfil: `Trocar o perfil de ${nome} para "${dados?.perfis?.[perfil] || perfil}"?`,
    };
    if (!window.confirm(textos[acao])) return;
    try {
      const res = await apiFetch(`/acessos/${acao}`, {
        method: 'POST',
        body: { email, perfil },
      });
      setAviso({ tipo: 'ok', texto: res.msg });
      await carregar();
    } catch (e) {
      setAviso({ tipo: 'erro', texto: e.message });
    }
  }

  if (erro) return <p className="text-sm text-red-700">{erro}</p>;
  if (!dados) return <p className="text-sm text-ma-muted">Carregando acessos…</p>;

  const q = busca.trim().toLowerCase();
  const usuarios = dados.usuarios.filter(
    (u) => !q || `${u.nome} ${u.email} ${u.perfil_nome}`.toLowerCase().includes(q)
  );
  const totalBloq = dados.usuarios.filter((u) => u.bloqueado).length;
  const totalTrocou = dados.usuarios.filter((u) => u.trocou).length;

  return (
    <div className="space-y-5">
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        <div className="rounded-xl border border-ma-line bg-ma-surface p-3.5">
          <div className="text-2xl font-bold">{dados.usuarios.length}</div>
          <div className="text-xs text-ma-muted">usuários cadastrados</div>
        </div>
        <div className="rounded-xl border border-ma-line bg-ma-surface p-3.5">
          <div className="text-2xl font-bold text-emerald-700">{totalTrocou}</div>
          <div className="text-xs text-ma-muted">já criaram senha própria</div>
        </div>
        <div className="rounded-xl border border-ma-line bg-ma-surface p-3.5">
          <div className={`text-2xl font-bold ${totalBloq ? 'text-red-700' : ''}`}>{totalBloq}</div>
          <div className="text-xs text-ma-muted">bloqueados</div>
        </div>
        <div className="rounded-xl border border-ma-line bg-ma-surface p-3.5">
          <div className="text-2xl font-bold">{dados.registro.length}</div>
          <div className="text-xs text-ma-muted">eventos na auditoria</div>
        </div>
      </div>

      {aviso.texto && (
        <div
          className={`rounded-lg px-4 py-2.5 text-sm font-medium ${
            aviso.tipo === 'ok' ? 'bg-emerald-50 text-emerald-800 border border-emerald-200' : 'bg-red-50 text-red-800 border border-red-200'
          }`}
        >
          {aviso.texto}
        </div>
      )}

      <section className="rounded-xl border border-ma-line bg-white p-4 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="font-semibold text-base">Quem tem acesso ({usuarios.length})</h2>
          <input
            type="search"
            value={busca}
            onChange={(e) => setBusca(e.target.value)}
            placeholder="Buscar nome, e-mail ou perfil"
            className="rounded-lg border border-ma-line px-3 py-1.5 text-sm w-full sm:w-72"
          />
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-sm border-collapse">
            <thead>
              <tr className="border-b border-ma-line text-left text-xs uppercase text-ma-muted">
                <th className="py-2 pr-3">Pessoa</th>
                <th className="py-2 pr-3">E-mail</th>
                <th className="py-2 pr-3">Perfil</th>
                <th className="py-2 pr-3">Último acesso</th>
                <th className="py-2 pr-3">Situação</th>
                <th className="py-2">Ações</th>
              </tr>
            </thead>
            <tbody>
              {usuarios.map((u) => {
                const euMesmo = u.email === sessao.email;
                const bloqueadoAlterar = u.perfil === 'ceo' && !sessao.ceo;
                return (
                  <tr
                    key={u.email || u.nome}
                    className={`border-b border-ma-line/70 ${u.bloqueado ? 'bg-red-50/70' : ''}`}
                  >
                    <td className="py-2.5 pr-3">
                      <div className="font-semibold">{u.nome}</div>
                      {u.funcao && <div className="text-xs text-ma-muted">{u.funcao}</div>}
                    </td>
                    <td className="py-2.5 pr-3 text-xs">{u.email || '—'}</td>
                    <td className="py-2.5 pr-3">
                      <select
                        value={u.perfil}
                        disabled={u.sem_email || bloqueadoAlterar}
                        onChange={(e) => executar('perfil', u.email, u.nome, e.target.value)}
                        className="rounded-md border border-ma-line px-2 py-1 text-xs bg-white disabled:opacity-60"
                      >
                        {Object.entries(dados.perfis)
                          .filter(([k]) => sessao.ceo || k !== 'ceo' || u.perfil === 'ceo')
                          .map(([k, label]) => (
                            <option key={k} value={k}>
                              {label}
                            </option>
                          ))}
                      </select>
                    </td>
                    <td className="py-2.5 pr-3 text-xs text-ma-muted">{fmtData(u.ultimo_acesso)}</td>
                    <td className="py-2.5 pr-3">
                      <span
                        className={`inline-block px-2 py-0.5 rounded-full text-xs font-semibold ${
                          u.bloqueado
                            ? 'bg-red-100 text-red-800'
                            : u.trocou
                            ? 'bg-emerald-100 text-emerald-800'
                            : 'bg-amber-100 text-amber-800'
                        }`}
                      >
                        {u.bloqueado ? 'bloqueado' : u.trocou ? 'ativo' : '1º acesso'}
                      </span>
                    </td>
                    <td className="py-2.5">
                      {!u.sem_email && !bloqueadoAlterar && (
                        <div className="flex flex-wrap gap-1.5">
                          <button
                            type="button"
                            disabled={!u.tem_nascimento}
                            onClick={() => executar('redefinir', u.email, u.nome)}
                            className="px-2.5 py-1 rounded-full border border-ma-line text-xs hover:border-ma-brand cursor-pointer disabled:opacity-40"
                          >
                            Redefinir senha
                          </button>
                          {u.bloqueado ? (
                            <button
                              type="button"
                              onClick={() => executar('desbloquear', u.email, u.nome)}
                              className="px-2.5 py-1 rounded-full border border-emerald-600 text-emerald-700 text-xs cursor-pointer"
                            >
                              Desbloquear
                            </button>
                          ) : (
                            !euMesmo && (
                              <button
                                type="button"
                                onClick={() => executar('bloquear', u.email, u.nome)}
                                className="px-2.5 py-1 rounded-full border border-red-600 text-red-700 text-xs cursor-pointer"
                              >
                                Bloquear
                              </button>
                            )
                          )}
                        </div>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </section>

      <section className="rounded-xl border border-ma-line bg-white p-4 space-y-2">
        <h2 className="font-semibold text-base">Registro de auditoria (últimos eventos)</h2>
        <div className="overflow-x-auto max-h-72">
          <table className="w-full text-xs border-collapse">
            <thead>
              <tr className="border-b border-ma-line text-left uppercase text-ma-muted">
                <th className="py-1.5 pr-3">Quando</th>
                <th className="py-1.5 pr-3">Quem</th>
                <th className="py-1.5 pr-3">Ação</th>
                <th className="py-1.5 pr-3">Alvo</th>
                <th className="py-1.5">Detalhe</th>
              </tr>
            </thead>
            <tbody>
              {dados.registro.slice(0, 60).map((r, idx) => (
                <tr key={idx} className="border-b border-ma-line/60">
                  <td className="py-1.5 pr-3 whitespace-nowrap">{fmtData(r.quando)}</td>
                  <td className="py-1.5 pr-3 font-medium">{r.quem}</td>
                  <td className="py-1.5 pr-3">{r.acao}</td>
                  <td className="py-1.5 pr-3">{r.alvo}</td>
                  <td className="py-1.5 text-ma-muted">{r.detalhe}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}