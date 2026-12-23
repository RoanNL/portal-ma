export const PERFIS_LABELS = {
  ceo: 'CEO',
  coord: 'Coordenador geral',
  ctr: 'Coordenação de Controladoria e Sucesso',
  cfin: 'Coordenação Administrativo-Financeira',
  ccom: 'Coordenação Comercial',
  cmkt: 'Coordenação de Marketing',
  lider: 'Líder de setor',
  adv: 'Advogado',
  est: 'Estagiário',
  colab: 'Colaborador',
};

export const TITULOS_PAGINAS = {
  ceo: ['Início do CEO', 'Roteiro estratégico e decisões'],
  coord: ['Coordenação jurídica', 'Roteiro operacional do dia'],
  coordctr: ['Coordenação de Controladoria', 'Controladoria e Sucesso do Cliente'],
  meudia: ['Meu dia', 'Tarefas prioritárias e check-ins'],
  acessos: ['Acessos e senhas', 'Gestão de usuários, bloqueios e auditoria'],
  painelprazos: ['Painel de prazos', 'Matriz de Eisenhower e prazos críticos'],
  plano2027: ['Plano 2027', 'Metas por frente, dono e acompanhamento'],
  esteira: ['Esteira de peças', 'Conferências, validações e registros de protocolo'],
  projetos: ['Gestão de projetos', 'Projetos, etapas e bonificação'],
  compliance: ['Compliance', 'Checklist de conformidade e LGPD'],
  parceiros: ['Banco de parceiros', 'Parceiros por especialidade e encaminhamentos'],
  checkins: ['Check-ins e problemas', 'Registro diário do Scrum e relatos de automação'],
  estrategico: ['Painel Estratégico', 'Cruzamentos, análise de setores e desempenho da equipe'],
  comercial: ['Comercial', 'Operação, validações e funil (Kommo)'],
  relatorios: ['Relatórios gerais', 'Execuções e indicadores privados'],
  marketing: ['Marketing', 'Tarefas, temas, criativos e fila de validação'],
  financeiro: ['Administrativo e Financeiro', 'Aprovações, pagamentos, rotinas e automação'],
  biblioteca: ['Biblioteca e manuais', 'POPs, Método MA e capacitação'],
  escritorio: ['Conhecendo o escritório', 'Organograma, funções e fluxogramas'],
  metodo: ['Método MA', 'Padrões do escritório — Doença ocupacional e Acidente'],
};

const JURIDICO = new Set(['ceo', 'coord', 'ctr', 'lider', 'adv', 'est']);
const PRAZOS = new Set(['ceo', 'coord', 'ctr', 'lider', 'adv']);
const PLANO = new Set(['ceo', 'coord', 'ctr', 'cfin', 'ccom', 'cmkt', 'lider']);

export function montarMenu(perfil, podeAcessos = false) {
  const grupos = [];
  const vistos = new Set();

  const addGrupo = (id, titulo, itens) => {
    const unicos = itens.filter((item) => {
      if (vistos.has(item.id)) return false;
      vistos.add(item.id);
      return true;
    });
    if (unicos.length > 0) {
      grupos.push({ id, titulo, itens: unicos });
    }
  };

  // 1. Gestão e Estratégia (CEO) ou Rotina inicial (demais perfis)
  if (perfil === 'ceo') {
    const gestaoCeo = [
      { id: 'ceo', label: 'Roteiro de hoje' },
      { id: 'estrategico', label: 'Painel Estratégico' },
      { id: 'plano2027', label: 'Plano 2027' },
      { id: 'relatorios', label: 'Relatórios gerais' },
    ];
    if (podeAcessos) gestaoCeo.push({ id: 'acessos', label: 'Acessos e senhas' });
    addGrupo('ceo_grp', 'CEO e Gestão', gestaoCeo);

    addGrupo('rotina_grp', 'Rotina e Equipe', [
      { id: 'meudia', label: 'Meu dia' },
      { id: 'checkins', label: 'Check-ins e relatos' },
      { id: 'projetos', label: 'Projetos' },
      { id: 'compliance', label: 'Compliance e LGPD' },
    ]);
  } else {
    const meuDia = [];
    if (perfil === 'coord') meuDia.push({ id: 'coord', label: 'Roteiro da coordenação' });
    if (perfil === 'ctr') meuDia.push({ id: 'coordctr', label: 'Roteiro Controladoria' });
    meuDia.push({ id: 'meudia', label: 'Meu dia' });
    meuDia.push({ id: 'checkins', label: 'Check-ins e relatos' });
    if (PLANO.has(perfil)) {
      meuDia.push({ id: 'estrategico', label: 'Painel Estratégico' });
      meuDia.push({ id: 'plano2027', label: 'Plano 2027: metas' });
    }
    addGrupo('meudia_grp', 'Meu dia', meuDia);
  }

  // 2. Operação jurídica
  if (JURIDICO.has(perfil)) {
    const op = [];
    if (PRAZOS.has(perfil)) op.push({ id: 'painelprazos', label: 'Painel de prazos' });
    op.push({ id: 'esteira', label: 'Esteira de peças' });
    if (perfil !== 'est' && perfil !== 'ceo') op.push({ id: 'relatorios', label: 'Relatórios' });
    addGrupo('operacao_grp', 'Operação jurídica', op);
  }

  // 3. Marketing
  if (['ceo', 'coord', 'cmkt'].includes(perfil)) {
    addGrupo('marketing_grp', 'Marketing', [
      { id: 'marketing', label: 'Tarefas e Criativos' },
    ]);
  }

  // 4. Comercial
  if (['ceo', 'coord', 'ccom'].includes(perfil)) {
    addGrupo('comercial_grp', 'Comercial', [
      { id: 'comercial', label: 'Operação e Funil' },
      { id: 'parceiros', label: 'Banco de parceiros' },
    ]);
  }

  // 5. Administrativo e Financeiro
  if (['ceo', 'cfin'].includes(perfil)) {
    const adm = [{ id: 'financeiro', label: 'Operação e Aprovações' }];
    if (perfil === 'cfin') {
      adm.push({ id: 'relatorios', label: 'Relatórios financeiros' });
      if (podeAcessos) adm.push({ id: 'acessos', label: 'Acessos e senhas' });
    }
    addGrupo('adm_grp', 'Administrativo e Financeiro', adm);
  }
  return grupos;
}