import OperacaoSetorView from '../components/OperacaoSetorView';

export default function FinanceiroPage({ sessao, onNavegar }) {
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-end gap-2">
        <button
          type="button"
          onClick={() => onNavegar('relatorios')}
          className="px-3 py-1.5 rounded-full border border-ma-line bg-white text-xs font-semibold text-[#161213] hover:border-ma-brand cursor-pointer"
        >
          Abrir relatórios financeiros
        </button>
        {sessao?.acessos && (
          <button
            type="button"
            onClick={() => onNavegar('acessos')}
            className="px-3 py-1.5 rounded-full border border-ma-line bg-white text-xs font-semibold text-[#161213] hover:border-ma-brand cursor-pointer"
          >
            Gestão de acessos e senhas
          </button>
        )}
      </div>

      <OperacaoSetorView
        setor="financeiro"
        categoriaInicial="aprovacao"
        tituloBanner="Administrativo-Financeiro — Aprovações, Rotinas e Automação"
        descricaoBanner="Acesso restrito ao CEO e à Coordenação Administrativo-Financeira. Acompanhe tarefas internas, pagamentos para aprovação e entregas das rotinas automáticas em tempo real."
      />
    </div>
  );
}