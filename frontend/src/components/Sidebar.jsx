import { useEffect, useMemo, useState } from 'react';
import { ChevronRight, LogOut, KeyRound, X } from 'lucide-react';
import { PERFIS_LABELS, montarMenu } from '../config/menu';

export default function Sidebar({
  sessao,
  perfilAtivo,
  onTrocarPerfil,
  paginaAtual,
  onNavegar,
  onAbrirTrocaSenha,
  onSair,
  abertaMobile,
  onFecharMobile,
}) {
  const grupos = useMemo(
    () => montarMenu(perfilAtivo, sessao.acessos),
    [perfilAtivo, sessao.acessos]
  );

  const [grupoAberto, setGrupoAberto] = useState(grupos[0]?.id || null);

  // Mantém aberto o grupo que contém a página atual ao trocar de tela ou de perfil
  useEffect(() => {
    const dono = grupos.find((g) => g.itens.some((i) => i.id === paginaAtual));
    if (dono) {
      setGrupoAberto(dono.id);
    } else if (grupos[0]) {
      setGrupoAberto(grupos[0].id);
    }
  }, [grupos, paginaAtual]);

  // Trava o scroll da página de fundo quando o menu mobile está aberto
  useEffect(() => {
    if (!abertaMobile) return undefined;
    const anterior = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    return () => {
      document.body.style.overflow = anterior;
    };
  }, [abertaMobile]);

  function toggleGrupo(id) {
    setGrupoAberto((atual) => (atual === id ? null : id));
  }

  function selecionarPagina(id) {
    onNavegar(id);
    onFecharMobile();
  }

  const conteudo = (
    <aside className="w-64 max-w-[82vw] bg-ma-side text-[#e9e3e3] flex flex-col h-full max-h-dvh overflow-y-auto overscroll-contain ma-sidebar-scroll select-none">
      {/* Logo oficial do timbre (compacto para priorizar a navegação) */}
      <div className="shrink-0 border-b border-white/10">
        <div className="relative bg-white px-4 py-3 flex items-center justify-center">
          <img
            src="/logo.png"
            alt="Maximiliano Ataíde, Advocacia Trabalhista Individual e Coletiva"
            className="h-14 md:h-20 w-full object-contain"
          />
          <button
            type="button"
            onClick={onFecharMobile}
            className="md:hidden absolute top-2 right-2 p-1 text-neutral-600 hover:text-black cursor-pointer"
            aria-label="Fechar menu"
          >
            <X size={20} />
          </button>
        </div>
        <div className="px-4 py-2.5">
          <div className="font-serif-ma font-bold text-xl leading-tight text-white">
            Portal <span className="text-[#ff5a5f]">MA</span>
          </div>
          <div className="text-[11px] text-[#9b9193] leading-snug mt-0.5">
            Maximiliano Ataíde · Gestão estratégica
          </div>
        </div>
      </div>

      {/* Barra do usuário */}
      <div className="shrink-0 px-4 py-2.5 border-b border-white/10 text-xs">
        <div className="font-semibold text-sm text-white truncate">{sessao.nome}</div>
        <div className="text-[#9b9193] truncate">{sessao.perfil_nome}</div>
        <div className="flex items-center gap-3 mt-1.5">
          <button
            type="button"
            onClick={onAbrirTrocaSenha}
            className="inline-flex items-center gap-1 text-[#e9e3e3] hover:text-white underline cursor-pointer"
          >
            <KeyRound size={12} /> Trocar senha
          </button>
          <button
            type="button"
            onClick={onSair}
            className="inline-flex items-center gap-1 text-[#e9e3e3] hover:text-[#ff5a5f] underline cursor-pointer"
          >
            <LogOut size={12} /> Sair
          </button>
        </div>
      </div>

      {/* Seletor "Ver como" exclusivo do CEO */}
      {sessao.ceo && (
        <div className="shrink-0 px-4 py-2.5 border-b border-white/10">
          <label className="block text-[11px] uppercase tracking-wider text-[#9b9193] mb-1">
            Ver como
          </label>
          <select
            value={perfilAtivo}
            onChange={(e) => onTrocarPerfil(e.target.value)}
            className="w-full rounded-md bg-white/10 text-white text-xs px-2 py-1.5 border border-white/15 focus:outline-none focus:border-ma-brand"
          >
            {Object.entries(PERFIS_LABELS).map(([k, label]) => (
              <option key={k} value={k} className="bg-ma-side text-white">
                {label}
              </option>
            ))}
          </select>
        </div>
      )}

      {/* Menu em acordeão */}
      <nav className="flex-1 p-2.5 pb-6 space-y-1">
        {grupos.map((g) => {
          const aberto = grupoAberto === g.id;
          return (
            <div key={g.id}>
              <button
                type="button"
                onClick={() => toggleGrupo(g.id)}
                aria-expanded={aberto}
                className={`w-full flex items-center justify-between px-2.5 py-2 rounded-md text-sm font-semibold cursor-pointer transition ${
                  aberto ? 'bg-white/10 text-white' : 'text-[#e9e3e3] hover:bg-white/5'
                }`}
              >
                <span>{g.titulo}</span>
                <ChevronRight
                  size={15}
                  className={`transition-transform opacity-70 ${aberto ? 'rotate-90' : ''}`}
                />
              </button>
              {aberto && (
                <div className="mt-1 ml-3 pl-2 border-l border-white/15 space-y-0.5">
                  {g.itens.map((item) => {
                    const ativo = paginaAtual === item.id;
                    return (
                      <button
                        key={item.id}
                        type="button"
                        onClick={() => selecionarPagina(item.id)}
                        className={`ma-nav-item w-full text-left px-2.5 py-1.5 rounded-md text-xs cursor-pointer ${
                          ativo
                            ? 'ativo text-white font-semibold'
                            : 'text-[#d6cfcf] hover:bg-white/5 hover:text-white'
                        }`}
                      >
                        {item.label}
                      </button>
                    );
                  })}
                </div>
              )}
            </div>
          );
        })}
      </nav>
    </aside>
  );

  return (
    <>
      {/* Desktop */}
      <div className="hidden md:block md:sticky md:top-0 md:h-dvh md:shrink-0">{conteudo}</div>

      {/* Mobile Drawer */}
      {abertaMobile && (
        <div className="fixed inset-0 z-50 md:hidden flex">
          <div className="fixed inset-0 bg-black/50" onClick={onFecharMobile} />
          <div className="relative z-10 h-dvh">{conteudo}</div>
        </div>
      )}
    </>
  );
}