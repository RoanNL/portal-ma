import { useState } from 'react';
import { apiFetch } from '../api';

export default function LoginPage({ modoTroca = false, voluntario = false, onSucesso, onCancelarTroca }) {
  const [email, setEmail] = useState('');
  const [senha, setSenha] = useState('');
  const [atual, setAtual] = useState('');
  const [nova, setNova] = useState('');
  const [confirma, setConfirma] = useState('');
  const [msg, setMsg] = useState({ tipo: '', texto: '' });
  const [carregando, setCarregando] = useState(false);

  async function handleLogin(e) {
    e.preventDefault();
    setCarregando(true);
    setMsg({ tipo: '', texto: 'Conferindo…' });
    try {
      await apiFetch('/entrar', { method: 'POST', body: { email, senha } });
      await onSucesso();
    } catch (err) {
      setMsg({ tipo: 'erro', texto: err.message });
      setSenha('');
    } finally {
      setCarregando(false);
    }
  }

  async function handleTrocar(e) {
    e.preventDefault();
    if (nova !== confirma) {
      setMsg({ tipo: 'erro', texto: 'As duas senhas novas não são iguais.' });
      return;
    }
    setCarregando(true);
    setMsg({ tipo: '', texto: 'Salvando…' });
    try {
      const res = await apiFetch('/trocar-senha', {
        method: 'POST',
        body: { atual, nova, confirma },
      });
      setMsg({ tipo: 'ok', texto: res.msg || 'Senha salva.' });
      setTimeout(() => onSucesso(), 700);
    } catch (err) {
      setMsg({ tipo: 'erro', texto: err.message });
    } finally {
      setCarregando(false);
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-[#f6f2f2] p-4">
      <div className="w-full max-w-md bg-white border border-ma-line rounded-2xl p-7 shadow-lg">
        <div className="flex items-center justify-center gap-3 mb-5">
          <div className="w-11 h-11 rounded-lg bg-gradient-to-br from-ma-brand to-black text-white font-serif font-bold text-xl grid place-items-center">
            MA
          </div>
          <div>
            <h1 className="text-xl font-bold leading-tight">
              Portal <span className="text-ma-brand">MA</span>
            </h1>
            <p className="text-xs text-ma-muted">Maximiliano Ataíde Advocacia</p>
          </div>
        </div>

        {!modoTroca ? (
          <form onSubmit={handleLogin} className="space-y-4">
            <p className="text-sm text-center text-ma-muted">
              Entre com o e-mail de cadastro do escritório.
            </p>
            <div>
              <label className="block text-sm font-semibold mb-1" htmlFor="email">
                E-mail
              </label>
              <input
                id="email"
                type="email"
                required
                autoFocus
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full rounded-lg border border-ma-line px-3 py-2.5 text-sm focus:outline-2 focus:outline-ma-brand"
                placeholder="nome@mataide.adv.br"
              />
            </div>
            <div>
              <label className="block text-sm font-semibold mb-1" htmlFor="senha">
                Senha
              </label>
              <input
                id="senha"
                type="password"
                required
                value={senha}
                onChange={(e) => setSenha(e.target.value)}
                className="w-full rounded-lg border border-ma-line px-3 py-2.5 text-sm focus:outline-2 focus:outline-ma-brand"
              />
              <p className="text-xs text-ma-muted mt-1">
                No 1º acesso, a senha é a data de nascimento (ddmmaaaa).
              </p>
            </div>
            <button
              type="submit"
              disabled={carregando}
              className="w-full bg-ma-brand hover:bg-[#a80f0f] text-white font-semibold py-2.5 rounded-lg cursor-pointer disabled:opacity-60 transition"
            >
              {carregando ? 'Entrando…' : 'Entrar'}
            </button>
          </form>
        ) : (
          <form onSubmit={handleTrocar} className="space-y-4">
            <div className="text-center">
              <h2 className="text-lg font-bold">
                {voluntario ? 'Trocar senha' : 'Crie a sua senha'}
              </h2>
              <p className="text-sm text-ma-muted">
                {voluntario
                  ? 'Digite a senha atual e escolha a nova.'
                  : 'Antes de abrir o portal, troque a senha do 1º acesso.'}
              </p>
            </div>
            {voluntario && (
              <div>
                <label className="block text-sm font-semibold mb-1">Senha atual</label>
                <input
                  type="password"
                  required
                  value={atual}
                  onChange={(e) => setAtual(e.target.value)}
                  className="w-full rounded-lg border border-ma-line px-3 py-2.5 text-sm"
                />
              </div>
            )}
            <div>
              <label className="block text-sm font-semibold mb-1">Senha nova</label>
              <input
                type="password"
                required
                minLength={8}
                value={nova}
                onChange={(e) => setNova(e.target.value)}
                className="w-full rounded-lg border border-ma-line px-3 py-2.5 text-sm"
              />
            </div>
            <div>
              <label className="block text-sm font-semibold mb-1">Repita a senha nova</label>
              <input
                type="password"
                required
                minLength={8}
                value={confirma}
                onChange={(e) => setConfirma(e.target.value)}
                className="w-full rounded-lg border border-ma-line px-3 py-2.5 text-sm"
              />
              <p className="text-xs text-ma-muted mt-1">
                Mínimo de 8 caracteres. Não use a data de nascimento.
              </p>
            </div>
            <button
              type="submit"
              disabled={carregando}
              className="w-full bg-ma-brand hover:bg-[#a80f0f] text-white font-semibold py-2.5 rounded-lg cursor-pointer disabled:opacity-60"
            >
              {carregando ? 'Salvando…' : 'Salvar senha'}
            </button>
            {voluntario && (
              <button
                type="button"
                onClick={onCancelarTroca}
                className="w-full text-sm text-ma-brand underline cursor-pointer"
              >
                Voltar ao portal
              </button>
            )}
          </form>
        )}

        {msg.texto && (
          <p
            role="status"
            className={`mt-4 text-sm text-center font-medium ${
              msg.tipo === 'ok' ? 'text-emerald-700' : msg.tipo === 'erro' ? 'text-red-700' : 'text-ma-muted'
            }`}
          >
            {msg.texto}
          </p>
        )}
      </div>
    </div>
  );
}