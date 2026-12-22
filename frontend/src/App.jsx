import { useCallback, useEffect, useState } from 'react';
import { Menu } from 'lucide-react';
import { apiFetch } from './api';
import { TITULOS_PAGINAS, montarMenu } from './config/menu';
import Sidebar from './components/Sidebar';
import LoginPage from './pages/LoginPage';

export default function App() {
  const [carregando, setCarregando] = useState(true);
  const [sessao, setSessao] = useState(null);
  const [trocaVoluntaria, setTrocaVoluntaria] = useState(false);
  const [perfilAtivo, setPerfilAtivo] = useState('ceo');
  const [pagina, setPagina] = useState('meudia');
  const [menuMobile, setMenuMobile] = useState(false);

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
        {/* Topo mobile */}
        <header className="md:hidden sticky top-0 z-30 bg-ma-side text-white px-4 py-3 flex items-center justify-between">
          <div className="font-bold">
            Portal <span className="text-[#ff5a5f]">MA</span>
          </div>
          <button
            type="button"
            onClick={() => setMenuMobile(true)}
            className="inline-flex items-center gap-1.5 text-xs border border-white/25 rounded-md px-2.5 py-1.5 cursor-pointer"
          >
            <Menu size={16} /> Menu
          </button>
        </header>

        <main className="flex-1 p-5 md:p-7 max-w-6xl w-full mx-auto">
          <div className="flex flex-wrap items-end justify-between gap-2 pb-4 mb-6 border-b border-ma-line">
            <div>
              <div className="text-xs font-semibold uppercase tracking-wider text-ma-brand">
                {subtitulo}
              </div>
              <h1 className="text-2xl md:text-3xl font-bold mt-0.5">{titulo}</h1>
            </div>
            <div className="text-xs text-ma-muted capitalize">{hoje}</div>
          </div>

          <section className="rounded-xl border border-ma-line bg-ma-surface p-5">
            <h2 className="font-semibold text-base mb-1">
              Módulo <code className="text-ma-brand">{pagina}</code> conectado ao novo front-end
            </h2>
            <p className="text-sm text-ma-muted">
              Sessão persistida no PostgreSQL como <b>{sessao.nome}</b> ({sessao.email}). Na
              próxima etapa (2.3b), esta área recebe os componentes reais de Acessos, Projetos,
              Compliance, Esteira, Painel de Prazos e Plano 2027.
            </p>
          </section>
        </main>
      </div>
    </div>
  );
}