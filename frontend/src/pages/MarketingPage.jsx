import OperacaoSetorView from '../components/OperacaoSetorView';

export default function MarketingPage() {
  return (
    <OperacaoSetorView
      setor="marketing"
      categoriaInicial="criativo"
      tituloBanner="Marketing — Tarefas, Temas e Criativos (Manual + Automação)"
      descricaoBanner="Centralize pautas, criativos gerados pela automação e tarefas do setor. Itens prontos entram na fila de validação do CEO e da Coordenação de Marketing em tempo real."
    />
  );
}