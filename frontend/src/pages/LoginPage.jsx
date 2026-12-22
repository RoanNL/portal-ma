import { useEffect, useRef, useState } from 'react';
import { apiFetch } from '../api';

export default function LoginPage({
  modoTroca = false,
  voluntario = false,
  onSucesso,
  onCancelarTroca,
}) {
  const [email, setEmail] = useState('');
  const [senha, setSenha] = useState('');
  const [atual, setAtual] = useState('');
  const [nova, setNova] = useState('');
  const [confirma, setConfirma] = useState('');
  const [msg, setMsg] = useState({ tipo: '', texto: '' });
  const [carregando, setCarregando] = useState(false);

  const emailRef = useRef(null);
  const senhaRef = useRef(null);
  const atualRef = useRef(null);
  const novaRef = useRef(null);

  useEffect(() => {
    setMsg({ tipo: '', texto: '' });
    if (!modoTroca) {
      emailRef.current?.focus();
    } else if (voluntario) {
      atualRef.current?.focus();
    } else {
      novaRef.current?.focus();
    }
  }, [modoTroca, voluntario]);

  async function handleLogin(e) {
    e.preventDefault();
    setCarregando(true);
    setMsg({ tipo: 'erro', texto: 'Conferindo…' });
    try {
      await apiFetch('/entrar', { method: 'POST', body: { email, senha } });
      setMsg({ tipo: '', texto: '' });
      await onSucesso();
    } catch (err) {
      setMsg({ tipo: 'erro', texto: err.message || 'Não foi possível entrar.' });
      setSenha('');
      senhaRef.current?.focus();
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
    setMsg({ tipo: 'erro', texto: 'Salvando…' });
    try {
      const res = await apiFetch('/trocar-senha', {
        method: 'POST',
        body: { atual, nova, confirma },
      });
      setMsg({ tipo: 'ok', texto: res.msg || 'Senha salva.' });
      setTimeout(() => onSucesso(), 900);
    } catch (err) {
      setMsg({ tipo: 'erro', texto: err.message || 'Não foi possível salvar.' });
    } finally {
      setCarregando(false);
    }
  }

  const inputClass =
    'w-full bg-white text-[#1d1718] border border-[#ddd3d3] rounded-[10px] px-3 py-[11px] text-[16px] leading-[1.45] focus:outline-2 focus:outline-[#cc1414] focus:outline-offset-[1px] focus:border-transparent';

  return (
    <div
      className="relative min-h-screen flex items-center justify-center text-[#1d1718] text-[16px] leading-[1.45]"
      style={{
        fontFamily: '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif',
        backgroundColor: '#f6f2f2',
        backgroundImage: 'url(/logo.png)',
        backgroundRepeat: 'no-repeat',
        backgroundPosition: 'center 40%',
        backgroundSize: 'min(80vw, 720px)',
        colorScheme: 'light',
      }}
    >
      {/* Véu translúcido idêntico ao body::before do entrar.html */}
      <div
        aria-hidden="true"
        className="fixed inset-0 z-0"
        style={{ background: 'rgba(246, 242, 242, 0.93)' }}
      />

      <main
        className="relative z-10 bg-white border border-[#ddd3d3] rounded-[16px] px-[26px] py-[28px]"
        style={{
          width: 'min(92vw, 400px)',
          boxShadow: '0 10px 40px rgba(20, 16, 18, 0.12)',
        }}
      >
        <img
          src="/logo.png"
          alt="Maximiliano Ataíde Advocacia"
          className="block w-[220px] max-w-[80%] mx-auto mb-[14px]"
        />

        {!modoTroca ? (
          <form onSubmit={handleLogin} autoComplete="on">
            <h1 className="text-[20px] font-bold text-center text-[#1d1718] m-0 mb-1">
              Portal MA
            </h1>
            <p className="text-[14.5px] text-center text-[#6b6062] m-0 mb-[18px]">
              Entre com o e-mail de cadastro do Juridiq.
            </p>

            <label
              htmlFor="email"
              className="block font-semibold text-[14px] text-[#1d1718] mt-3 mb-1"
            >
              E-mail
            </label>
            <input
              ref={emailRef}
              id="email"
              type="email"
              autoComplete="username"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className={inputClass}
            />

            <label
              htmlFor="senha"
              className="block font-semibold text-[14px] text-[#1d1718] mt-3 mb-1"
            >
              Senha
            </label>
            <input
              ref={senhaRef}
              id="senha"
              type="password"
              autoComplete="current-password"
              required
              value={senha}
              onChange={(e) => setSenha(e.target.value)}
              className={inputClass}
            />

            <p className="text-[13px] text-[#6b6062] mt-[6px] mb-0">
              No 1º acesso, a senha é a sua data de nascimento (ddmmaaaa).
            </p>

            <button
              type="submit"
              disabled={carregando}
              className="w-full mt-[18px] py-3 px-3 border-0 rounded-[10px] bg-[#cc1414] text-white font-bold text-[16px] cursor-pointer disabled:opacity-60"
            >
              Entrar
            </button>

            <p
              role="status"
              className={`min-h-[1.4em] mt-3 mb-0 text-[14px] ${
                msg.tipo === 'ok' ? 'text-[#1e7a3c]' : 'text-[#b3261e]'
              }`}
            >
              {msg.texto}
            </p>
          </form>
        ) : (
          <form onSubmit={handleTrocar}>
            <h1 className="text-[20px] font-bold text-center text-[#1d1718] m-0 mb-1">
              {voluntario ? 'Trocar a senha' : 'Crie a sua senha'}
            </h1>
            <p className="text-[14.5px] text-center text-[#6b6062] m-0 mb-[18px]">
              {voluntario
                ? 'Digite a senha atual e a nova.'
                : 'Antes de abrir o portal, troque a senha do 1º acesso.'}
            </p>

            {voluntario && (
              <div>
                <label
                  htmlFor="atual"
                  className="block font-semibold text-[14px] text-[#1d1718] mt-3 mb-1"
                >
                  Senha atual
                </label>
                <input
                  ref={atualRef}
                  id="atual"
                  type="password"
                  autoComplete="current-password"
                  required
                  value={atual}
                  onChange={(e) => setAtual(e.target.value)}
                  className={inputClass}
                />
              </div>
            )}

            <label
              htmlFor="nova"
              className="block font-semibold text-[14px] text-[#1d1718] mt-3 mb-1"
            >
              Senha nova
            </label>
            <input
              ref={novaRef}
              id="nova"
              type="password"
              autoComplete="new-password"
              minLength={8}
              required
              value={nova}
              onChange={(e) => setNova(e.target.value)}
              className={inputClass}
            />

            <label
              htmlFor="conf"
              className="block font-semibold text-[14px] text-[#1d1718] mt-3 mb-1"
            >
              Repita a senha nova
            </label>
            <input
              id="conf"
              type="password"
              autoComplete="new-password"
              minLength={8}
              required
              value={confirma}
              onChange={(e) => setConfirma(e.target.value)}
              className={inputClass}
            />

            <p className="text-[13px] text-[#6b6062] mt-[6px] mb-0">
              Pelo menos 8 caracteres. Não use a data de nascimento.
            </p>

            <button
              type="submit"
              disabled={carregando}
              className="w-full mt-[18px] py-3 px-3 border-0 rounded-[10px] bg-[#cc1414] text-white font-bold text-[16px] cursor-pointer disabled:opacity-60"
            >
              Salvar senha
            </button>

            <p
              role="status"
              className={`min-h-[1.4em] mt-3 mb-0 text-[14px] ${
                msg.tipo === 'ok' ? 'text-[#1e7a3c]' : 'text-[#b3261e]'
              }`}
            >
              {msg.texto}
            </p>

            {voluntario && (
              <p className="text-[13px] text-[#6b6062] mt-[6px] mb-0">
                <button
                  type="button"
                  onClick={onCancelarTroca}
                  className="text-[#cc1414] underline bg-transparent border-0 p-0 cursor-pointer font-normal"
                >
                  Voltar ao portal
                </button>
              </p>
            )}
          </form>
        )}
      </main>
    </div>
  );
}