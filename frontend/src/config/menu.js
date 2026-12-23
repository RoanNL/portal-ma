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
  comercial: ['Funil comercial (Kommo)', 'Leads, etapas e retornos'],
  relatorios: ['Relatórios gerais', 'Execuções e indicadores privados'],
  biblioteca: ['Biblioteca e manuais', 'POPs, Método MA e capacitação'],
  escritorio: ['Conhecendo o escritório', 'Organograma, funções e fluxogramas'],
  metodo: ['Método MA', 'Padrões do escritório — Doença ocupacional e Acidente'],
};

const JURIDICO = new Set(['ceo', 'coord', 'ctr', 'lider', 'adv', 'est']);
const PRAZOS = new Set(['ceo', 'coord', 'ctr', 'lider', 'adv']);
const PLANO = new Set(['ceo', 'coord', 'ctr', 'cfin', 'ccom', 'cmkt', 'lider']);

export function montarMenu(perfil, podeAcessos = false) {
  const grupos = [];

  // 1. Meu dia
  const meuDia = [];
  if (perfil === 'ceo') meuDia.push({ id: 'ceo', label: 'Roteiro de hoje' });
  if (perfil === 'coord') meuDia.push({ id: 'coord', label: 'Roteiro da coordenação' });
  if (perfil === 'ctr') meuDia.push({ id: 'coordctr', label: 'Roteiro Controladoria' });
  meuDia.push({ id: 'meudia', label: 'Meu dia' });
  meuDia.push({ id: 'checkins', label: 'Check-ins e relatos' });
  if (PLANO.has(perfil) && perfil !== 'ceo') {
    meuDia.push({ id: 'plano2027', label: 'Plano 2027: metas' });
    meuDia.push({ id: 'estrategico', label: 'Painel Estratégico' });
  }
  grupos.push({ id: 'meudia_grp', titulo: 'Meu dia', itens: meuDia });

  // 2. CEO
  if (perfil === 'ceo') {
    const itensCeo = [
      { id: 'estrategico', label: 'Painel Estratégico' },
      { id: 'plano2027', label: 'Plano 2027 (CEO)' },
      { id: 'relatorios', label: 'Relatórios gerais' },
      { id: 'projetos', label: 'Projetos' },
      { id: 'compliance', label: 'Compliance' },
    ];
    if (podeAcessos) itensCeo.push({ id: 'acessos', label: 'Acessos e senhas' });
    grupos.push({ id: 'ceo_grp', titulo: 'CEO e Gestão', itens: itensCeo });
  }

  // 3. Operação jurídica
  if (JURIDICO.has(perfil)) {
    const op = [];
    if (PRAZOS.has(perfil)) op.push({ id: 'painelprazos', label: 'Painel de prazos' });
    op.push({ id: 'esteira', label: 'Esteira de peças' });
    if (perfil !== 'est') op.push({ id: 'relatorios', label: 'Relatórios' });
    grupos.push({ id: 'operacao_grp', titulo: 'Operação jurídica', itens: op });
  }

  // 4. Comercial
  if (['ceo', 'ccom'].includes(perfil)) {
    grupos.push({
      id: 'comercial_grp',
      titulo: 'Comercial',
      itens: [
        { id: 'comercial', label: 'Funil (Kommo)' },
        { id: 'parceiros', label: 'Banco de parceiros' },
      ],
    });
  }

  // 5. Administrativo e Financeiro
  if (['ceo', 'cfin'].includes(perfil)) {
    const adm = [{ id: 'relatorios', label: 'Relatórios financeiros' }];
    if (podeAcessos && perfil !== 'ceo') adm.push({ id: 'acessos', label: 'Acessos e senhas' });
    grupos.push({ id: 'adm_grp', titulo: 'Administrativo e Financeiro', itens: adm });
  }

  // 6. Biblioteca e Escritório (todos)
  grupos.push({
    id: 'bib_grp',
    titulo: 'Biblioteca e Escritório',
    itens: [
      { id: 'escritorio', label: 'Organograma e Fluxogramas' },
      { id: 'metodo', label: 'Método MA' },
      { id: 'biblioteca', label: 'POPs, Manuais e Cursos' },
      { id: 'projetos', label: 'Projetos' },
      { id: 'compliance', label: 'Compliance e LGPD' },
    ],
  });

  return grupos;
}