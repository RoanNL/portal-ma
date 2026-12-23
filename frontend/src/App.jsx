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
import EsteiraPage from './pages/EsteiraPage';
import PainelPrazosPage from './pages/PainelPrazosPage';
import Plano2027Page from './pages/Plano2027Page';
import ParceirosPage from './pages/ParceirosPage';
import RelatoriosPage from './pages/RelatoriosPage';
import CeoPage from './pages/CeoPage';
import MeuDiaPage from './pages/MeuDiaPage';
import ComercialPage from './pages/ComercialPage';
import BibliotecaPage from './pages/BibliotecaPage';
import EscritorioPage from './pages/EscritorioPage';
import EstrategicoPage from './pages/EstrategicoPage';
import MarketingPage from './pages/MarketingPage';
import FinanceiroPage from './pages/FinanceiroPage';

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

  useEffect(() => {
    window.scrollTo({ top: 0, behavior: 'instant' });
  }, [pagina]);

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
      case 'ceo':
        return <CeoPage onNavegar={setPagina} />;
      case 'meudia':
      case 'coord':
      case 'coordctr':
        return <MeuDiaPage sessao={sessao} modo={pagina} onNavegar={setPagina} />;
      case 'comercial':
        return <ComercialPage onNavegar={setPagina} />;
      case 'biblioteca':
        return <BibliotecaPage />;
      case 'acessos':
        return <AcessosPage sessao={sessao} />;
      case 'projetos':
        return <ProjetosPage sessao={sessao} />;
      case 'compliance':
        return <CompliancePage sessao={sessao} />;
      case 'checkins':
        return <CheckinsPage sessao={sessao} />;
      case 'esteira':
        return <EsteiraPage sessao={sessao} />;
      case 'painelprazos':
        return <PainelPrazosPage />;
      case 'plano2027':
        return <Plano2027Page sessao={sessao} />;
      case 'parceiros':
        return <ParceirosPage sessao={sessao} />;
      case 'relatorios':
        return <RelatoriosPage sessao={sessao} />;
      case 'marketing':
        return <MarketingPage />;
      case 'financeiro':
        return <FinanceiroPage sessao={sessao} onNavegar={setPagina} />;
      case 'escritorio':
        return <EscritorioPage key="escritorio" modo="escritorio" />;
      case 'estrategico':
        return <EstrategicoPage />;
      case 'metodo':
        return <EscritorioPage key="metodo" modo="metodo" />;
      default:
        return <MeuDiaPage sessao={sessao} modo="meudia" onNavegar={setPagina} />;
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

        <main className="flex-1 ma-main p-5 md:p-7 max-w-6xl w-full mx-auto">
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

          <footer className="mt-10 pt-4 border-t border-[var(--line)] text-xs text-ma-muted flex flex-wrap gap-x-5 gap-y-1.5">
         <span>Maximiliano Ataíde · Advocacia Trabalhista Individual e Coletiva</span>
         <span>Comercial (clientes novos): +55 75 98166-2442</span>
         <span>Relacionamento e sucesso do cliente: +55 75 99293-1308</span>
         <a href="/apresentacao.html" target="_blank" rel="noreferrer" className="text-ma-brand underline ml-auto">
           Como usar o painel ↗
         </a>
       </footer>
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