import { useCallback, useEffect, useState } from 'react';
import { Menu, Search } from 'lucide-react';
import { apiFetch } from './api';
import { TITULOS_PAGINAS, montarMenu } from './config/menu';
import Sidebar from './components/Sidebar';
import BuscaModal from './components/BuscaModal';
import LoginPage from './pages/LoginPage';
import AcessosPage from './pages/AcessosPage';
import ProjetosPage from './pages/ProjetosPage';
import CompliancePage from './pages/CompliancePage';
import CheckinsPage from './pages/CheckinsPage';

export default function App() {
  const [carregando, setCarregando] = useState(true);
  const [sessao, setSessao] = useState(null);
  const [trocaVoluntaria, setTrocaVoluntaria] = useState(false);
  const [perfilAtivo, setPerfilAtivo] = useState('ceo');
  const [pagina, setPagina] = useState('meudia');
  const [menuMobile, setMenuMobile] = useState(false);
  const [buscaAberta, setBuscaAberta] = useState(false);

  const carregarSessao = useCallback(async () => {
    try {
      const s = await apiFetch('/sessao.json');
      setSessao(s);
      setPerfilAtivo(s.perfil);
      const inicial = montarMenu(s.perfil, s.acessos)[0]?.itens[0]?.id || 'meudia';
      setPagina(inicial);
      setTrocaVoluntaria(false);
    } catch {
      setSessao(null);
    } finally {
      setCarregando(false);
    }
  }, []);

  useEffect(() => {
    carregarSessao();
  }, [carregarSessao]);

  useEffect(() => {
    const onKey = (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        setBuscaAberta((v) => !v);
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, []);

  async function handleSair() {
    try {
      await apiFetch('/sair', { method: 'POST' });
    } catch {
      // ignora erro de rede ao encerrar
    }
    setSessao(null);
    setTrocaVoluntaria(false);
  }

  function handleTrocarPerfil(novoPerfil) {
    setPerfilAtivo(novoPerfil);
    const primeiro = montarMenu(novoPerfil, sessao?.acessos)[0]?.itens[0]?.id || 'meudia';
    setPagina(primeiro);
  }

  if (carregando) {
    return (
      <div className="min-h-screen grid place-items-center text-sm text-ma-muted">
        Carregando Portal MA…
      </div>
    );
  }

  if (!sessao) {
    return <LoginPage onSucesso={carregarSessao} />;
  }

  if (sessao.trocar || trocaVoluntaria) {
    return (
      <LoginPage
        modoTroca
        voluntario={trocaVoluntaria && !sessao.trocar}
        onSucesso={carregarSessao}
        onCancelarTroca={() => setTrocaVoluntaria(false)}
      />
    );
  }

  const [titulo, subtitulo] = TITULOS_PAGINAS[pagina] || ['Portal MA', ''];
  const hoje = new Date().toLocaleDateString('pt-BR', {
    weekday: 'long',
    day: 'numeric',
    month: 'long',
  });

  function renderConteudo() {
    switch (pagina) {
      case 'acessos':
        return <AcessosPage sessao={sessao} />;
      case 'projetos':
        return <ProjetosPage sessao={sessao} />;
      case 'compliance':
        return <CompliancePage sessao={sessao} />;
      case 'checkins':
        return <CheckinsPage sessao={sessao} />;
      default:
        return (
          <section className="rounded-xl border border-ma-line bg-ma-surface p-5 space-y-2">
            <h2 className="font-semibold text-base">
              Módulo <code className="text-ma-brand">{pagina}</code> (Etapa 2.3c)
            </h2>
            <p className="text-sm text-ma-muted">
              Já funcionam em tempo real com PostgreSQL: <b>Acessos e senhas</b>, <b>Projetos</b>,{' '}
              <b>Compliance</b> e <b>Check-ins / Problemas</b>. Use o menu lateral ou aperte{' '}
              <kbd className="px-1.5 py-0.5 bg-white border border-ma-line rounded text-xs">Ctrl+K</kbd>.
            </p>
          </section>
        );
    }
  }

  return (
    <div className="min-h-screen flex bg-white text-[#161213]">
      <Sidebar
        sessao={sessao}
        perfilAtivo={perfilAtivo}
        onTrocarPerfil={handleTrocarPerfil}
        paginaAtual={pagina}
        onNavegar={setPagina}
        onAbrirTrocaSenha={() => setTrocaVoluntaria(true)}
        onSair={handleSair}
        abertaMobile={menuMobile}
        onFecharMobile={() => setMenuMobile(false)}
      />

      <div className="flex-1 min-w-0 flex flex-col">
        <header className="md:hidden sticky top-0 z-30 bg-ma-side text-white px-4 py-3 flex items-center justify-between">
          <div className="font-bold">
            Portal <span className="text-[#ff5a5f]">MA</span>
          </div>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setBuscaAberta(true)}
              className="p-1.5 border border-white/25 rounded-md cursor-pointer"
              aria-label="Buscar"
            >
              <Search size={16} />
            </button>
            <button
              type="button"
              onClick={() => setMenuMobile(true)}
              className="inline-flex items-center gap-1.5 text-xs border border-white/25 rounded-md px-2.5 py-1.5 cursor-pointer"
            >
              <Menu size={16} /> Menu
            </button>
          </div>
        </header>

        <main className="flex-1 p-5 md:p-7 max-w-6xl w-full mx-auto">
          <div className="flex flex-wrap items-end justify-between gap-2 pb-4 mb-6 border-b border-ma-line">
            <div>
              <div className="text-xs font-semibold uppercase tracking-wider text-ma-brand">
                {subtitulo}
              </div>
              <h1 className="text-2xl md:text-3xl font-bold mt-0.5">{titulo}</h1>
            </div>
            <div className="flex items-center gap-3">
              <button
                type="button"
                onClick={() => setBuscaAberta(true)}
                className="hidden md:inline-flex items-center gap-2 px-3 py-1.5 rounded-full border border-ma-line text-xs text-ma-muted hover:border-ma-brand cursor-pointer"
              >
                <Search size={13} /> Buscar <kbd className="text-[10px] opacity-70">Ctrl K</kbd>
              </button>
              <div className="text-xs text-ma-muted capitalize">{hoje}</div>
            </div>
          </div>

          {renderConteudo()}
        </main>
      </div>

      <BuscaModal
        aberto={buscaAberta}
        onFechar={() => setBuscaAberta(false)}
        perfilAtivo={perfilAtivo}
        podeAcessos={sessao.acessos}
        onNavegar={setPagina}
      />
    </div>
  );
}