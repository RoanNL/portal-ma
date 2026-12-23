import { useEffect, useRef, useState } from 'react';
import { apiFetch } from '../api';

const ERROS_SSO = {
  estado_invalido: 'A sessão de login com o Google expirou. Tente novamente.',
  email_nao_verificado: 'Sua conta Google não possui e-mail verificado.',
  email_invalido: 'Não foi possível identificar o e-mail da conta Google.',
  dominio_nao_permitido:
    'Use o e-mail corporativo do escritório (@mataide.adv.br ou @mataidejuridico.adv.br).',
  falha_google: 'Não foi possível comunicar com o Google agora. Tente novamente ou use e-mail e senha.',
  nao_cadastrado: 'Este e-mail ainda não está cadastrado no Portal MA. Fale com o Administrativo (Lucas).',
  bloqueado: 'Acesso bloqueado. Fale com o Administrativo (Lucas) para desbloquear.',
};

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
  const [googleSso, setGoogleSso] = useState(false);
  const [dominiosSso, setDominiosSso] = useState([]);

  const emailRef = useRef(null);
  const senhaRef = useRef(null);
  const atualRef = useRef(null);
  const novaRef = useRef(null);

  useEffect(() => {
    if (!modoTroca) {
      const params = new URLSearchParams(window.location.search);
      const erroSso = params.get('erro_sso');
      if (erroSso) {
        setMsg({
          tipo: 'erro',
          texto: ERROS_SSO[erroSso] || 'Não foi possível entrar com o Google.',
        });
        params.delete('erro_sso');
        const novaQuery = params.toString();
        const novaUrl = `${window.location.pathname}${novaQuery ? `?${novaQuery}` : ''}${window.location.hash}`;
        window.history.replaceState({}, '', novaUrl);
      } else {
        setMsg({ tipo: '', texto: '' });
      }
      emailRef.current?.focus();
    } else if (voluntario) {
      setMsg({ tipo: '', texto: '' });
      atualRef.current?.focus();
    } else {
      setMsg({ tipo: '', texto: '' });
      novaRef.current?.focus();
    }
  }, [modoTroca, voluntario]);

  useEffect(() => {
    if (modoTroca) return;
    let ativo = true;
    apiFetch('/auth/config')
      .then((cfg) => {
        if (!ativo || !cfg) return;
        setGoogleSso(Boolean(cfg.google_sso));
        setDominiosSso(Array.isArray(cfg.dominios_permitidos) ? cfg.dominios_permitidos : []);
      })
      .catch(() => {});
    return () => {
      ativo = false;
    };
  }, [modoTroca]);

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

            {googleSso && (
              <div className="mb-4">
                <a
                  href="/auth/google/login"
                  className="w-full py-2.5 px-3 rounded-[10px] border border-[#ddd3d3] bg-white hover:bg-[#f6f2f2] text-[#1d1718] font-semibold text-[15px] flex items-center justify-center gap-2.5 no-underline transition-colors"
                >
                  <svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true">
                    <path
                      fill="#4285F4"
                      d="M23.49 12.27c0-.82-.07-1.61-.21-2.36H12v4.47h6.44a5.5 5.5 0 0 1-2.39 3.61v3h3.87c2.26-2.08 3.57-5.15 3.57-8.72z"
                    />
                    <path
                      fill="#34A853"
                      d="M12 24c3.24 0 5.95-1.07 7.93-2.91l-3.87-3c-1.07.72-2.45 1.15-4.06 1.15-3.12 0-5.77-2.11-6.71-4.95H1.29v3.1A12 12 0 0 0 12 24z"
                    />
                    <path
                      fill="#FBBC05"
                      d="M5.29 14.29A7.2 7.2 0 0 1 4.91 12c0-.8.14-1.57.38-2.29v-3.1H1.29A12 12 0 0 0 0 12c0 1.94.46 3.77 1.29 5.39l4-3.1z"
                    />
                    <path
                      fill="#EA4335"
                      d="M12 4.76c1.76 0 3.34.61 4.59 1.79l3.44-3.44C17.95 1.19 15.24 0 12 0A12 12 0 0 0 1.29 6.61l4 3.1c.94-2.84 3.59-4.95 6.71-4.95z"
                    />
                  </svg>
                  <span>Entrar com Google Workspace</span>
                </a>
                {dominiosSso.length > 0 && (
                  <p className="text-[12px] text-center text-[#6b6062] mt-1.5 mb-0">
                    Contas {dominiosSso.map((d) => `@${d}`).join(' e ')}
                  </p>
                )}
                <div className="flex items-center gap-2 my-4 text-[12px] text-[#6b6062]">
                  <span className="flex-1 h-px bg-[#ddd3d3]" />
                  <span>ou com e-mail e senha</span>
                  <span className="flex-1 h-px bg-[#ddd3d3]" />
                </div>
              </div>
            )}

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