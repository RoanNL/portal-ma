import { useState } from 'react';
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
  const grupos = montarMenu(perfilAtivo, sessao.acessos);
  const [grupoAberto, setGrupoAberto] = useState(grupos[0]?.id || null);

  function toggleGrupo(id) {
    setGrupoAberto((atual) => (atual === id ? null : id));
  }

  function selecionarPagina(id) {
    onNavegar(id);
    onFecharMobile();
  }

  const conteudo = (
    <aside className="w-64 bg-ma-side text-[#e9e3e3] flex flex-col h-full select-none">
      {/* Cabeçalho da marca */}
      <div className="p-4 border-b border-white/10 flex items-center justify-between">
        <div className="flex items-center gap-2.5">
          <div className="w-9 h-9 rounded-md bg-gradient-to-br from-ma-brand to-black text-white font-serif font-bold grid place-items-center">
            MA
          </div>
          <div>
            <div className="font-bold text-base leading-tight">
              Portal <span className="text-[#ff5a5f]">MA</span>
            </div>
            <div className="text-[11px] text-[#9b9193]">Gestão estratégica</div>
          </div>
        </div>
        <button
          type="button"
          onClick={onFecharMobile}
          className="md:hidden p-1 text-[#9b9193] hover:text-white cursor-pointer"
          aria-label="Fechar menu"
        >
          <X size={20} />
        </button>
      </div>

      {/* Barra do usuário */}
      <div className="px-4 py-3 border-b border-white/10 text-xs">
        <div className="font-semibold text-sm text-white truncate">{sessao.nome}</div>
        <div className="text-[#9b9193] truncate">{sessao.perfil_nome}</div>
        <div className="flex items-center gap-3 mt-2">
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
        <div className="px-4 py-2.5 border-b border-white/10">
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
      <nav className="flex-1 overflow-y-auto p-2.5 space-y-1">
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
                        className={`w-full text-left px-2.5 py-1.5 rounded-md text-xs transition cursor-pointer ${
                          ativo
                            ? 'bg-ma-brand/25 text-white font-semibold border-l-2 border-ma-brand'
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
      <div className="hidden md:block md:sticky md:top-0 md:h-screen">{conteudo}</div>

      {/* Mobile Drawer */}
      {abertaMobile && (
        <div className="fixed inset-0 z-50 md:hidden flex">
          <div className="fixed inset-0 bg-black/50" onClick={onFecharMobile} />
          <div className="relative z-10 h-full">{conteudo}</div>
        </div>
      )}
    </>
  );
}