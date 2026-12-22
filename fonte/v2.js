/* Portal MA v2 (16/12/2026), etapas 1 e 2 da proposta v4:
   1. Menu em acordeão por perfil (seção 1): toca abre, toca de novo fecha, abrir um fecha o outro.
      Cada perfil vê só o que a tabela "Quem vê o quê" manda. Nenhuma página foi apagada: o que não está
      no menu continua no link e no Ctrl+K.
   2. Esteira de peças (seção 3): lista ao vivo das 4 pastas (rota /privado/esteira.json do servidor),
      Abrir no Word, Salvar revisão (com a trava ao validar no _rev2) e Devolver para correção.
   Carregado depois do v1.js. Não muda dados nem regras: só a navegação e os botões da esteira. */
(() => {
  const $ = (s, r = document) => r.querySelector(s);
  const tira = s => String(s || '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().trim();
  const SENIOR = new Set(['adv', 'lider', 'coord', 'ctr', 'ceo']), JUR = new Set([...SENIOR, 'est']);
  const quem = () => LS('pessoa') || PNOME[PERFIL] || PERFIS[PERFIL][0];
  const br = iso => { if (!iso) return ''; const [d, h] = String(iso).split('T'); const [a, m, dd] = d.split('-'); return `${dd}/${m}${h ? ' ' + h.slice(0, 5) : ''}` };

  /* ---------- páginas novas do menu ---------- */
  MODS.push({ id: 'esteira', x: '_', t: 'Esteira de peças', e: '1ª revisão, 2ª revisão, devolvidas e para protocolar' },
    { id: 'audiencias', x: '_', t: 'Audiências e perícias', e: 'Compromissos de audiência e perícia' },
    { id: 'memoriais', x: '_', t: 'Memoriais e sustentações', e: 'Memoriais, sustentações orais e despachos com o relator' });
  window.V1IDS = [...(window.V1IDS || []), 'esteira', 'audiencias', 'memoriais'];
  const filtraComp = async re => {
    const d = document.createElement('div'); d.innerHTML = await V.compromissos();
    d.querySelectorAll('details[data-k^="cmp-"]').forEach(x => { if (!re.test(x.dataset.k)) x.remove() }); d.querySelectorAll('.v1ks').forEach(x => x.remove());
    return d.querySelector('details') ? d.innerHTML : '<p class="empty">Sem compromissos deste tipo no quadro.</p>'
  };
  V.audiencias = () => filtraComp(/audi[eê]ncia|per[ií]cia/i);
  V.memoriais = () => filtraComp(/memorial|sustenta|despacho/i);

  /* ---------- 1. menu em acordeão por perfil ---------- */
  const MEUDIA = p => {
    const r = { ceo: 'ceo', coord: 'coord', ctr: 'coordctr' }[p]; const L = [];
    if (r) L.push([r, 'Roteiro de hoje']); L.push(['meudia', r ? 'O que eu entrego hoje' : 'Meu dia'], ['inicio', 'Reunião do dia']);
    if (p !== 'ceo') L.push(['porpessoa', 'Minhas tarefas']);
    if (JUR.has(p) && p !== 'ceo') L.push(['minhaspecas', 'Minhas peças'], ['minhascorrecoes', 'Minhas correções (DEV)'], ['meuscompromissos', 'Meus compromissos']);
    L.push(['meusprojetos', 'Meus projetos']);
    if (p !== 'ceo') L.push(['meudesempenho', 'Meu desempenho'], ['meudesenv', 'Meu desenvolvimento'], ['minharotina', 'O que esperam de mim']);
    return ['Meu dia', L]
  };
  const GESTAO = ['@gestao', 'Gestão', [['scrum', 'Reuniões e atas'], ['dash', 'Indicadores por setor'], ['pessoas', 'Pessoas'], ['projetos', 'Projetos'], ['aprendizado', 'Revisões e aprendizado'], ['automacoes', 'Saúde das automações'], ['porpessoa', 'Tarefas de cada pessoa'], ['feito', 'Feito e não feito'], ['divisao', 'Divisão e rodízio'], ['fontes', 'Fontes de dados']]];
  const CEO = ['CEO', [['pauta', 'Pauta e reunião de líderes'], ['acordos', 'Dinheiro: acordos e valores'], ['receita', 'Dinheiro: receita por área'], ['mapaexec', 'Execuções grandes e coletivas'], ['casos', 'Casos estratégicos'], ['estrategia', 'Planejamento 2027'], ['ceoaval', 'Minha avaliação e desenvolvimento'], GESTAO]];
  const SET = [['sprazos', 'Prazos'], ['sexec', 'Execuções'], ['sacord', 'Acordos'], ['sinic', 'Iniciais'], ['audiencias', 'Audiências'], ['memoriais', 'Memoriais e sustentações'], ['esteira', 'Esteira de peças']];
  const OPER_TODA = ['Operação jurídica', [['coord', 'Coordenação jurídica'], ['controladoria', 'Controladoria'], ...SET, ['compromissos', 'Todos os compromissos'], ['filas', 'Filas'], ['precedentes', 'Precedentes e teses']]];
  const MKT = ['Marketing', [['smkt', 'Marketing'], ['marketing', 'Aprovação e checklist da OAB']]];
  const COM = ['Comercial', [['scom', 'Comercial'], ['comercial', 'Funil (Kommo)'], ['frente', 'Frente Sindical'], ['sindicatos', 'Banco de sindicatos'], ['parceiros', 'Banco de parceiros']]];
  const SUC = ['Relacionamento e Sucesso do Cliente', [['ssuc', 'Sucesso do Cliente'], ['dset-sucesso', 'Painel do Sucesso'], ['cliente', 'Portal do Cliente (acessos)']]];
  const ADM = ['Administrativo e Financeiro', [['sfin', 'Financeiro'], ['sadm', 'Administrativo'], ['financeiro', 'Fechamento do mês']]];
  const BIB = ['Biblioteca', [['manuais', 'POPs e manuais'], ['manual', 'Aprenda a usar o Portal'], ['capacitacao', 'Cursos e capacitação'], ['metodo', 'Método MA'], ['meu', 'Propósito e compliance'], ['compliance', 'Compliance'], ['bemvindo', 'Início da equipe'], ['escritorio', 'Organograma, funções e fluxogramas']]];
  const ARV = {
    ceo: [MEUDIA('ceo'), CEO, OPER_TODA, MKT, COM, SUC, ADM, BIB],
    coord: [MEUDIA('coord'), ['Operação jurídica', OPER_TODA[1].filter(x => x[0] !== 'coord')], BIB],
    ctr: [MEUDIA('ctr'), ['Operação jurídica', [['controladoria', 'Controladoria'], ['dset-controladoria', 'Painel da Controladoria'], ['esteira', 'Esteira de peças']]], SUC, BIB],
    cfin: [MEUDIA('cfin'), ADM, BIB],
    ccom: [MEUDIA('ccom'), COM, BIB],
    cmkt: [MEUDIA('cmkt'), MKT, BIB],
    lider: [MEUDIA('lider'), ['Operação jurídica', [...SET, ['dash', 'Indicadores do setor']]], BIB],
    adv: [MEUDIA('adv'), ['Operação jurídica', SET], BIB],
    est: [MEUDIA('est'), ['Operação jurídica', [['esteira', 'Esteira de peças']]], BIB],
    colab: [MEUDIA('colab'), BIB]
  };
  for (const k of Object.keys(PERFIS)) if (ARV[k]) PERFIS[k][1] = ARV[k];   // mesmo formato: 1º item do 1º grupo continua sendo a página inicial do perfil

  const ABERTOS = new Set(LS('menu_aberto') || []);
  const link = ([id, t]) => `<a href="#${id}" data-id="${id}">${esc(t)}<span class="cnt v2c" data-v2c="${id}" hidden></span></a><div class="sub" data-sub="${id}"></div>`;   // número só do que espera ação (v4 §1)
  const grupo = ([nome, L], k, nv) => `<div class="v2g v2n${nv}" data-g="${k}"><button type="button" class="v2t" aria-expanded="${ABERTOS.has(k)}" data-v2g="${k}"><span>${esc(nome)}</span><i aria-hidden="true">›</i></button><div class="v2p"${ABERTOS.has(k) ? '' : ' hidden'}>${L.map((it, j) => it[2] ? grupo([it[1], it[2]], k + '.' + j, nv + 1) : link(it)).join('')}</div></div>`;
  const abre = (g, sim) => { const b = g.querySelector(':scope>.v2t'), p = g.querySelector(':scope>.v2p'); b.setAttribute('aria-expanded', sim); p.hidden = !sim; if (sim) ABERTOS.add(g.dataset.g); else { ABERTOS.delete(g.dataset.g); g.querySelectorAll('.v2g').forEach(x => abre(x, false)) } };
  const guarda = () => LS('menu_aberto', [...ABERTOS]);
  const menuV2 = () => {
    nav.innerHTML = `<label class="vercomo">Ver como <select id="verComo">${Object.entries(PERFIS).map(([k, [n]]) => `<option value="${k}"${k === PERFIL ? ' selected' : ''}>${esc(n)}</option>`).join('')}</select></label>`
      + PERFIS[PERFIL][1].map((g, i) => grupo(g, 'p' + i, 0)).join(''); doAtivo(); contarEsteira()
  };
  const doAtivo = () => {
    const h = decodeURIComponent((location.hash || '#' + PERFIS[PERFIL][1][0][1][0][0]).slice(1));
    const a = [...nav.querySelectorAll('a[data-id]')].find(x => x.dataset.id === h); nav.querySelectorAll('a[data-id]').forEach(x => x.classList.toggle('on', x === a)); if (!a) return;
    const cad = []; let g = a.closest('.v2g'); while (g) { cad.push(g); g = g.parentElement.closest('.v2g') }
    nav.querySelectorAll(':scope>.v2g').forEach(t => { if (!cad.includes(t)) abre(t, false) }); cad.forEach(x => abre(x, true)); guarda()
  };
  nav.addEventListener('click', e => {
    const b = e.target.closest('[data-v2g]'); if (!b) return; e.preventDefault(); const g = b.parentElement, ab = b.getAttribute('aria-expanded') === 'true';
    if (!ab) { const irm = g.parentElement.closest('.v2g'); (irm ? [...irm.querySelector(':scope>.v2p').children] : [...nav.children]).filter(x => x !== g && x.classList.contains('v2g')).forEach(x => abre(x, false)) }
    abre(g, !ab); guarda()
  });
  nav.addEventListener('change', e => { if (e.target.id === 'verComo') { ABERTOS.clear(); menuV2() } });   // roda depois do montaMenu do index
  window.addEventListener('hashchange', () => setTimeout(doAtivo, 0));

  /* ---------- 2. esteira de peças ---------- */
  const ET = { rev1: ['info', 'REV1 · 1ª revisão'], rev2: ['warn', 'REV2 · 2ª revisão'], devolvida: ['bad', 'DEV · devolvida'], protocolar: ['ok', 'PROT · para protocolar'] };
  const SS = () => window.SESSAO || {}; const CTR = () => !!SS().controladoria;   // final (17/12/2026): Conferido só para a Controladoria (servidor confere de novo)
  /* cadência (decisão de 16/12/2026, proposta v4 §3.2): cards antigos D-5 REV1, D-4 REV2, D-3 Conferido, D-2 protocolo; D-0 proibido.
     Cards novos: 15 dias D-10 a D-7; 8 dias D-7 a D-4; 5 dias D-5 a D-2. O card do Juridiq ainda não traz o tamanho do prazo: a tela usa a dos antigos. */
  let FERIADOS = null;
  const lerFeriados = async () => { if (FERIADOS) return FERIADOS; FERIADOS = new Set(); try { const r = await fetch('feriados.json', { cache: 'no-store' }); if (r.ok) { const d = await r.json(); for (const k of Object.keys(d.datas || {})) FERIADOS.add(k) } } catch (x) { } return FERIADOS };
  const isoDia = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
  const ehDiaUtil = d => d.getDay() % 6 !== 0 && !(FERIADOS && FERIADOS.has(isoDia(d)));
  const duAntes = (dt, n) => { const d = new Date(dt); let k = 0, g = 0; while (k < n && g++ < 400) { d.setDate(d.getDate() - 1); if (ehDiaUtil(d)) k++ } return d };
  const ddmm = d => `${String(d.getDate()).padStart(2, '0')}/${String(d.getMonth() + 1).padStart(2, '0')}`;
  const CADENCIAS = {
    15: [['REV1', 10], ['REV2', 9], ['Conferido', 8], ['Protocolo', 7]],
    8: [['REV1', 7], ['REV2', 6], ['Conferido', 5], ['Protocolo', 4]],
    5: [['REV1', 5], ['REV2', 4], ['Conferido', 3], ['Protocolo', 2]]
  };
  const detectarPrazoDias = (Q, rad, l) => {
    const mapa = (Q.prazos_dias || {})[rad];
    if (CADENCIAS[mapa]) return mapa;
    const m = /\b(?:prazo\s*(?:de\s*)?)?(15|8|5)\s*(?:dias?(?:\s+[uú]teis)?|d\.?[uú]\.?)\b/i.exec([l[0], l[4], l[6]].join(' '));
    return m && CADENCIAS[+m[1]] ? +m[1] : 0;
  };
  const cadencia = (F, x) => {
    const f = F[x.processo]; if (!f || !f.dt) return ''; const pd = f.prazoDias || 0, E = CADENCIAS[pd] || CADENCIAS[5];
    const feito = x.etapa === 'rev1' ? 0 : x.etapa === 'devolvida' ? 1 : x.etapa === 'rev2' ? (x.rev2 ? (x.conferido ? 3 : 2) : 1) : x.protocolo ? 4 : x.conferido ? 3 : 2;
    const h = new Date(); h.setHours(12, 0, 0, 0);
    const rot = pd ? `${pd}d` : 'padrão (5d)';
    return `<div class="w v2cad">Cadência (${rot}): ${E.map(([n, d], i) => { const dt = duAntes(f.dt, d), at = i >= feito && dt < h, ok = i < feito; return `<span class="chip ${ok ? 'ok' : at ? 'bad' : 'neutral'}" title="${ok ? 'feito' : at ? 'atrasada' : 'a fazer'}">${n} até ${ddmm(dt)} (D-${d})${at ? ' · atrasada' : ''}</span>` }).join(' ')}</div>`
  };
  const VER = { ia: 'IA', rev: '_rev', dev: '_dev', devrev: '_dev_rev', rev2: '_rev2' };
  let EST = null, ESTerro = '';
  const lerEsteira = async forca => { try { const r = await fetch('privado/esteira.json' + (forca ? '?f=1' : ''), { cache: 'no-store' }); if (!r.ok) throw Error('HTTP ' + r.status); EST = await r.json(); ESTerro = ''; setTimeout(contarEsteira, 0) } catch (x) { EST = null; ESTerro = x.message } return EST };
  let FATAL = null;
  const fatais = async () => {
    await lerFeriados(); if (FATAL) return FATAL; FATAL = {}; try {
      const Q = await fetch('quadro.json').then(r => r.json());
      for (const S of Object.values(Q.setores)) for (const l of S.linhas) {
        const m = /(\d{7}-\d{2})/.exec(l[1] || ''), d = /(\d\d)\/(\d\d)\/(\d{4})/.exec(l[0] || ''); if (!m || !d) continue;
        const h = new Date(); h.setHours(12, 0, 0, 0); const dt = new Date(+d[3], d[2] - 1, +d[1], 12), dias = Math.round((dt - h) / 864e5); const o = FATAL[m[1]];   /* final (17/12/2026): vale a data mais próxima de hoje para a frente; sem ela, a última que passou */
        if (!o || (dias >= 0 && (o.dias < 0 || dias < o.dias)) || (dias < 0 && o.dias < 0 && dias > o.dias)) FATAL[m[1]] = { dias, dt, data: `${d[1]}/${d[2]}`, proc: l[1], quem: l[5] || '', prazoDias: detectarPrazoDias(Q, m[1], l) }
      }
    } catch (x) { } return FATAL
  };
  const cad = (F, x) => {
    const f = F[x.processo]; if (!f) return ''; const t = f.dias < 0 ? `passou há ${-f.dias} d` : f.dias === 0 ? 'D-0 hoje' : `D-${f.dias}`;
    return `<span class="chip ${f.dias <= 2 ? 'bad' : f.dias <= 5 ? 'warn' : 'neutral'}" title="Fatal do escritório no card do Juridiq">fatal ${esc(f.data)} · ${t}</span>`
  };
  const sen = () => SENIOR.has(PERFIL);
  const meu = x => { const n = tira(quem()); return !!n && !!x.pessoa && (tira(x.pessoa) === n || tira(x.pessoa).startsWith(n + ' ') || n.startsWith(tira(x.pessoa) + ' ') || tira(x.pessoa).split(' ')[0] === n.split(' ')[0]) };
  const visiveis = L => PERFIL === 'est' ? L.filter(x => x.etapa === 'rev1' || x.etapa === 'devolvida') : L;
  const precisaDeMim = x => PERFIL === 'est' ? ((x.etapa === 'rev1' && x.atual === 'ia') || (x.etapa === 'devolvida' && x.atual === 'dev')) && meu(x)
    : sen() ? (x.etapa === 'rev2' && /aguarda|falta|barrada/.test(x.estado)) || (x.etapa === 'devolvida' && x.atual === 'devrev') || (x.etapa === 'devolvida' && x.atual === 'dev' && meu(x)) : false;
  const botoes = x => {
    const b = [`<button type="button" class="btn v1mini" data-v2ver="${esc(x.rel)}">Ver</button>`];
    if (x.rev2 && x.rev2 !== x.rel) b.push(`<button type="button" class="btn v1mini" data-v2ver="${esc(x.rev2)}">Prévia do _rev2</button>`);
    (x.pdfs || []).slice(-2).forEach(p => b.push(`<button type="button" class="btn v1mini" data-v2ver="${esc(p.rel)}">PDF ${esc(VER[p.v] || '')}</button>`));
    if (x.etapa === 'protocolar') b.push(`<button type="button" class="btn v1mini" data-v2doc="${esc(x.rel)}">Abrir o .docx no Mac</button>`);
    if (CTR() && (x.etapa === 'rev2' || x.etapa === 'protocolar') && x.rev2 && !x.conferido) b.push(`<button type="button" class="btn v1mini primary" data-v2conferido="${esc(x.rel)}">Conferido</button>`);
    if (x.etapa === 'protocolar' && (SENIOR.has(PERFIL) || CTR()) && !x.protocolo) b.push(`<button type="button" class="btn v1mini primary" data-v2prot="${esc(x.rel)}">Registrar protocolo</button>`);
    if (x.etapa !== 'protocolar' && JUR.has(PERFIL)) { b.push(`<button type="button" class="btn v1mini primary" data-v2abrir="${esc(x.rel)}">Abrir no Word</button>`, `<button type="button" class="btn v1mini" data-v2salvar="${esc(x.rel)}">Salvar revisão</button>`) }
    if (x.etapa === 'rev2' && sen() && x.atual !== 'rev2' && x.atual !== 'dev') b.push(`<button type="button" class="btn v1mini" data-v2dev="${esc(x.rel)}">Devolver para correção</button>`);
    return `<div class="v2bt">${b.join('')}</div><p class="w v2msg" role="status"></p>`
  };
  const item = (x, F) => `<li class="v2pc" data-rel="${esc(x.rel)}"><div>${(ET[x.etapa] ? `<span class="chip ${ET[x.etapa][0]}">${ET[x.etapa][1]}</span>` : '')} <span class="chip neutral">${esc(x.estado)}</span> ${cad(F, x)} <b>${esc(x.peca || 'Peça')}</b> · ${esc(x.pessoa || 'sem pessoa')}</div>
  <div>${x.processo ? `Processo ${esc((F[x.processo] || {}).proc || x.processo)}` : 'Nome sem número do processo'}${x.setor ? ` · ${esc(x.setor)}${x.tipo ? '/' + esc(x.tipo) : ''}${x.modalidade ? '/' + esc(x.modalidade) : ''}` : ''}</div>
  <div><b>${esc(x.partes || x.raiz)}</b></div>${x.motivo ? `<div class="v2mot">Motivo da devolução: ${esc(x.motivo)}</div>` : ''}
  <div class="w">Versões: ${x.versoes.map(v => `<span class="chip ${v.v === 'rev2' ? 'ok' : v.v === 'dev' ? 'bad' : 'neutral'}" title="${esc(v.arquivo)}">${VER[v.v]} ${esc(br(v.quando))}</span>`).join(' ')}</div>${cadencia(F, x)}
  ${x.conferido ? `<div class="w"><span class="chip ok">Conferido</span> por ${esc(x.conferido.quem)} em ${esc(br(x.conferido.quando))}${x.conferido.obs ? ' · ' + esc(x.conferido.obs) : ''}</div>` : ''}
  ${x.protocolo ? `<div class="w"><span class="chip ok">Protocolo registrado</span> em ${esc(br(x.protocolo.data_protocolo))} por ${esc(x.protocolo.quem)}${x.protocolo.numero ? ' · nº ' + esc(x.protocolo.numero) : ''}. Falta a baixa do card PROT no Juridiq, por pessoa.</div>` : ''}${botoes(x)}</li>`;
  let FIL = LS('esteira_filtro') || {};
  const blocoAlertas = T => {
    const A = T.filter(x => x.pendencia); if (!A.length) return '';
    A.sort((a, b) => (a.pendencia.sufixo === '_rev2' ? 0 : 1) - (b.pendencia.sufixo === '_rev2' ? 0 : 1) || (b.pendencia.horas || 0) - (a.pendencia.horas || 0));
    return card('Atenção: revisões paradas sem salvar ou barradas', `<ul class="v1l">${A.slice(0, 20).map(x => {
      const p = x.pendencia;
      const tp = p.status === 'barrada' ? 'barrada pela trava' : 'aberta sem Salvar revisão';
      const hr = p.horas !== null && p.horas !== undefined ? ` · há ${p.horas}h` : '';
      return `<li><span class="chip bad">${esc(p.sufixo || 'cópia')} · ${tp}</span> <b>${esc(x.partes || x.raiz)}</b>${x.processo ? ` · ${esc(x.processo)}` : ''}<br><span class="w">Por ${esc(p.quem || '—')} em ${esc(br(p.quando))}${hr}. O Guardião das 23h não move enquanto não passar em Salvar revisão.</span>${(p.erros || []).length ? `<div class="v2mot">${p.erros.map(esc).join(' · ')}</div>` : ''}</li>`
    }).join('')}</ul>`, `${A.length} cópia(s) parada(s)`)
  };
  V.esteira = async () => {
    if (!JUR.has(PERFIL)) return '<p class="empty">A esteira de peças é da operação jurídica. O seu perfil não revisa peças.</p>';
    const E = await lerEsteira(!!FIL._f); FIL._f = 0;
    if (!E) return card('Esteira de peças', `<p class="empty">A lista ao vivo não respondeu (${esc(ESTerro)}). Ela precisa do servidor novo deste Mac: feche e abra de novo o atalho "Portal MA".</p>`);
    const F = await fatais(), T = visiveis(E.pecas), setores = [...new Set(T.map(x => x.setor).filter(Boolean))].sort(), pessoas = [...new Set(T.map(x => x.pessoa).filter(Boolean))].sort((a, b) => a.localeCompare(b, 'pt'));
    const et = FIL.et && (PERFIL !== 'est' || ['rev1', 'devolvida'].includes(FIL.et)) ? FIL.et : (PERFIL === 'est' ? 'rev1' : 'rev2');
    const q = tira(FIL.q), L = T.filter(x => x.etapa === et && (!FIL.s || x.setor === FIL.s) && (!FIL.p || x.pessoa === FIL.p) && (!FIL.so || precisaDeMim(x)) && (!q || tira(x.raiz + ' ' + x.pasta + ' ' + x.pessoa).includes(q)));
    const abas = Object.entries(ET).filter(([k]) => PERFIL !== 'est' || k === 'rev1' || k === 'devolvida').map(([k, [c, n]]) => `<button type="button" class="v2aba${k === et ? ' on' : ''}" data-v2et="${k}">${n} <b>${T.filter(x => x.etapa === k).length}</b></button>`).join('');
    const kp = Object.entries(ET).filter(([k]) => PERFIL !== 'est' || k === 'rev1' || k === 'devolvida').map(([k, [c, t]]) => { const n = T.filter(x => x.etapa === k).length; return `<button type="button" class="v2kp${k === et ? ' on' : ''}${k === 'devolvida' && n ? ' bad' : ''}" data-v2et="${k}"><b>${n}</b><span>${esc(t)}</span></button>` }).join('');
    return `<div class="v2kps">${kp}</div>${blocoAlertas(T)}${et === 'protocolar' ? filaSemana(T, F) : ''}<p class="w">${et === 'protocolar' ? filaSemana(T, F) : ''}<p class="w">Lido agora das pastas de 02_PRAZOS_E_PROTOCOLO (${esc(br(E.gerado_em))}). ${PERFIL === 'est' ? 'Você salva <b>_rev</b>; na peça devolvida, <b>_dev_rev</b>.' : 'Você salva <b>_rev2</b>, que passa pela trava ao validar. Na peça devolvida, quem corrige salva <b>_dev_rev</b>.'} O portal nunca apaga nem move: às 23h o Guardião leva cada peça à próxima pasta.</p>
  <div class="v2abas">${abas}</div>
  <div class="v2f"><input type="search" data-v2q placeholder="Buscar cliente, processo ou peça" value="${esc(FIL.q || '')}">
   <select data-v2s><option value="">Todos os setores</option>${setores.map(s => `<option${s === FIL.s ? ' selected' : ''}>${esc(s)}</option>`).join('')}</select>
   <select data-v2p><option value="">Todas as pessoas</option>${pessoas.map(s => `<option${s === FIL.p ? ' selected' : ''}>${esc(s)}</option>`).join('')}</select>
   <label class="v2chk"><input type="checkbox" data-v2so${FIL.so ? ' checked' : ''}> Só o que espera por mim</label>
   <button type="button" class="btn v1mini" data-v2atual>Atualizar</button></div>
  ${card(`${ET[et][1]}`, L.length ? `<ul class="v1l">${L.slice(0, 150).map(x => item(x, F)).join('')}</ul>` : '<p class="empty">Nenhuma peça aqui agora.</p>', `${L.length} peça(s)${L.length > 150 ? ' · mostrando 150; use a busca' : ''}`)}`
  };
  /* fila de protocolo da semana: Para_protocolar com fatal até sexta (ou vencido), na ordem do fatal */
  const filaSemana = (T, F) => {
    const h = new Date(); h.setHours(12, 0, 0, 0); const sex = new Date(h); sex.setDate(h.getDate() + ((5 - h.getDay() + 7) % 7));
    const P = T.filter(x => x.etapa === 'protocolar'), ord = (a, b) => F[a.processo].dt - F[b.processo].dt, C = P.filter(x => F[x.processo] && F[x.processo].dias >= 0 && F[x.processo].dt <= sex).sort(ord),
      V = P.filter(x => F[x.processo] && F[x.processo].dias < 0).sort(ord), SB = P.filter(x => x.protocolo && F[x.processo]), sem = P.filter(x => !F[x.processo]).length;
    const li = x => { const f = F[x.processo]; return `<li><span class="chip ${f.dias < 0 ? 'bad' : f.dias <= 2 ? 'bad' : 'warn'}">${f.dias < 0 ? 'data do card ' + esc(f.data) + ' (passou)' : 'fatal ' + esc(f.data)}</span> ${x.protocolo ? '<span class="chip warn">protocolado · falta baixa no Juridiq</span>' : x.conferido ? '<span class="chip info">conferido</span>' : '<span class="chip neutral">falta conferir</span>'} <b>${esc(x.peca || 'Peça')}</b> · ${esc(x.partes || x.raiz)} · ${esc(f.proc)}<span class="w"> · ${esc(f.quem || x.pessoa || '')}</span></li>` };
    return (SB.length ? card('Protocolos registrados ainda abertos no Juridiq', `<ul class="v1l">${SB.map(x => `<li><span class="chip warn">dar baixa no PROT</span> <b>${esc(x.partes || x.raiz)}</b> · ${esc(F[x.processo].proc)}<br><span class="w">Protocolado em ${esc(br(x.protocolo.data_protocolo))} por ${esc(x.protocolo.quem)}${x.protocolo.numero ? ' · nº ' + esc(x.protocolo.numero) : ''}. Anexe o comprovante e conclua o card no Juridiq.</span></li>`).join('')}</ul>`, `${SB.length} pendente(s) de baixa`) : '')
      + card('Fila de protocolo da semana', (C.length ? `<ul class="v1l">${C.map(li).join('')}</ul>` : '<p class="empty">Nenhuma peça em Para_protocolar com fatal de hoje até sexta.</p>')
        + (V.length ? `<details class="gp" data-k="fila-vencida"><summary><b>Data do card já passou</b> <span class="w">${V.length} peça(s): conferir no PJe se foi protocolada e acertar o card</span></summary><ul class="v1l">${V.map(li).join('')}</ul></details>` : ''),
        `${C.length} de hoje até sexta${V.length ? ` · ${V.length} com a data passada` : ''}${sem ? ` · ${sem} sem card no quadro` : ''}`)
  };
  const reabre = () => { LS('esteira_filtro', FIL); show(true) };
  document.addEventListener('click', e => {
    const a = e.target.closest('[data-v2et]'); if (a) { FIL.et = a.dataset.v2et; reabre(); return }
    if (e.target.closest('[data-v2atual]')) { FIL._f = 1; reabre() }
  });
  document.addEventListener('change', e => { const t = e.target; if (t.matches('[data-v2s]')) FIL.s = t.value; else if (t.matches('[data-v2p]')) FIL.p = t.value; else if (t.matches('[data-v2so]')) FIL.so = t.checked; else return; reabre() });
  let tq; document.addEventListener('input', e => { if (!e.target.matches('[data-v2q]')) return; clearTimeout(tq); tq = setTimeout(() => { FIL.q = e.target.value; const p = e.target.selectionStart; reabre(); setTimeout(() => { const i = $('[data-v2q]'); if (i) { i.focus(); i.setSelectionRange(p, p) } }, 60) }, 450) });

  const post = async (url, o) => {
    const r = await fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(o) }); let j = {}; try { j = await r.json() } catch (x) { }
    if (!r.ok) { const er = Error(j.erro || (r.status === 404 || r.status === 501 ? 'O servidor deste Mac ainda não tem este botão. Feche e abra de novo o atalho "Portal MA".' : 'HTTP ' + r.status)); er.erros = j.erros; throw er } return j
  };
  const msg = (li, t, tom = '') => { const m = li && li.querySelector('.v2msg'); if (m) { m.className = 'w v2msg ' + tom; m.innerHTML = t } };
  document.addEventListener('click', async e => {
    const v = e.target.closest('[data-v2ver]'); if (v) { window.open('privado/peca?c=' + encodeURIComponent(v.dataset.v2ver), '_blank', 'noopener'); return }
    const dc = e.target.closest('[data-v2doc]'); if (dc) { dc.disabled = true; try { const r = await fetch('abrir?c=' + encodeURIComponent(dc.dataset.v2doc), { method: 'POST' }); dc.textContent = r.ok ? 'Aberto no Mac' : 'Não abriu' } catch (x) { dc.textContent = 'Não abriu' } return }
    const cf = e.target.closest('[data-v2conferido]'); if (cf) {
      const li = cf.closest('[data-rel]'); if (!confirm('Registrar a conferência de forma deste _rev2 (tripla verificação, sem vermelho, Word e PDF)?')) return; cf.disabled = true; msg(li, 'Registrando…');
      try { const j = await post('esteira/conferido', { rel: cf.dataset.v2conferido }); msg(li, esc(j.msg), 'v2ok'); setTimeout(() => { FIL._f = 1; reabre() }, 2000) } catch (x) { msg(li, `<b>${esc(x.message)}</b>${x.erros ? `<ul>${x.erros.map(t => `<li>${esc(t)}</li>`).join('')}</ul>` : ''}`, 'v2erro'); cf.disabled = false } return
    }
    const pr = e.target.closest('[data-v2prot]'); if (pr) { protocolo(pr.dataset.v2prot, pr.closest('[data-rel]')); return }
    const ab = e.target.closest('[data-v2abrir]'), sv = e.target.closest('[data-v2salvar]'), dv = e.target.closest('[data-v2dev]'); const b = ab || sv || dv; if (!b) return;
    const li = b.closest('[data-rel]'), rel = b.dataset.v2abrir || b.dataset.v2salvar || b.dataset.v2dev;
    if (dv) { devolver(rel, li); return }
    b.disabled = true; msg(li, ab ? 'Abrindo…' : 'Conferindo a revisão…');
    try { const j = await post(ab ? 'esteira/abrir' : 'esteira/salvar', { rel, perfil: PERFIL, quem: quem() }); msg(li, esc(j.msg), 'v2ok'); if (sv) setTimeout(() => { FIL._f = 1; reabre() }, 2500) }
    catch (x) { msg(li, `<b>${esc(x.message)}</b>${x.erros ? `<ul>${x.erros.map(t => `<li>${esc(t)}</li>`).join('')}</ul>` : ''}`, 'v2erro') }
    b.disabled = false
  });

  /* Devolver para correção: pessoa (quem tem pasta em Em_confeccao) e motivo em uma linha */
  const MD = document.createElement('div'); MD.id = 'v2modal'; MD.hidden = true; document.body.appendChild(MD);
  const devolver = (rel, li) => {
    const P = (EST && EST.pessoas) || [], x = EST && EST.pecas.find(p => p.rel === rel); MD.hidden = false;
    MD.innerHTML = `<div class="v1box" role="dialog" aria-modal="true"><button type="button" class="v1x" data-v2fecha aria-label="Fechar">×</button><h2>Devolver para correção</h2>
  <p class="w">${esc(x ? x.raiz : rel)}</p><p class="w">O portal cria a cópia <b>_dev</b> e abre no Word para você marcar. Às 23h ela vai para a pasta de quem corrige.</p>
  <label>Quem corrige <select data-v2pe><option value="">Escolha</option>${P.map(n => `<option>${esc(n)}</option>`).join('')}</select></label>
  <label>Motivo, em uma linha <input data-v2mo maxlength="300" placeholder="Ex.: falta impugnar o cálculo da ré"></label>
  <div class="gr"><button type="button" class="btn primary" data-v2conf>Devolver</button></div><p class="w" data-v2dm role="status"></p></div>`;
    MD.querySelector('[data-v2pe]').focus(); MD.dataset.rel = rel; MD._li = li
  };
  MD.addEventListener('click', async e => {
    if (e.target === MD || e.target.closest('[data-v2fecha]')) { MD.hidden = true; return }
    const c = e.target.closest('[data-v2conf]'); if (!c) return; const m = MD.querySelector('[data-v2dm]'), pe = MD.querySelector('[data-v2pe]').value, mo = MD.querySelector('[data-v2mo]').value.trim();
    if (!pe) { m.textContent = 'Escolha quem vai corrigir.'; return } if (!mo) { m.textContent = 'Escreva o motivo em uma linha.'; return }
    c.disabled = true; m.textContent = 'Devolvendo…';
    try { const j = await post('esteira/devolver', { rel: MD.dataset.rel, perfil: PERFIL, quem: quem(), pessoa: pe, motivo: mo }); MD.hidden = true; msg(MD._li, esc(j.msg), 'v2ok') }
    catch (x) { m.textContent = x.message; c.disabled = false }
  });
  document.addEventListener('keydown', e => { if (e.key === 'Escape' && !MD.hidden) MD.hidden = true });
  /* Registrar protocolo: grava em Portal_MA_bancos/protocolos.json (quem e quando). Não mexe no Juridiq: a baixa do PROT é por pessoa. */
  const protocolo = (rel, li) => {
    const x = EST && EST.pecas.find(p => p.rel === rel), hj = new Date(), iso = `${hj.getFullYear()}-${String(hj.getMonth() + 1).padStart(2, '0')}-${String(hj.getDate()).padStart(2, '0')}`; MD.hidden = false;
    MD.innerHTML = `<div class="v1box" role="dialog" aria-modal="true"><button type="button" class="v1x" data-v2fecha aria-label="Fechar">×</button><h2>Registrar protocolo</h2>
  <p class="w">${esc(x ? x.raiz : rel)}</p><p class="w">O portal anota quem protocolou e quando. Depois, anexe o comprovante e dê baixa no card PROT do Juridiq.</p>
  <label>Data do protocolo <input type="date" data-v2pd value="${iso}" max="${iso}"></label>
  <label>Nº do protocolo ou recibo (se tiver) <input data-v2pn maxlength="60"></label>
  <label>Observação, em uma linha <input data-v2po maxlength="300"></label>
  <div class="gr"><button type="button" class="btn primary" data-v2pconf>Registrar</button></div><p class="w" data-v2dm role="status"></p></div>`;
    MD.querySelector('[data-v2pd]').focus(); MD.dataset.rel = rel; MD._li = li
  };
  MD.addEventListener('click', async e => {
    const c = e.target.closest('[data-v2pconf]'); if (!c) return; const m = MD.querySelector('[data-v2dm]'); c.disabled = true; m.textContent = 'Registrando…';
    try { const j = await post('esteira/protocolo', { rel: MD.dataset.rel, data: MD.querySelector('[data-v2pd]').value, numero: MD.querySelector('[data-v2pn]').value, obs: MD.querySelector('[data-v2po]').value }); MD.hidden = true; msg(MD._li, esc(j.msg), 'v2ok'); setTimeout(() => { FIL._f = 1; reabre() }, 2500) }
    catch (x) { m.textContent = x.message; c.disabled = false }
  });

  /* número ao lado de "Esteira de peças": só o que espera ação deste perfil */
  const contarEsteira = async () => {
    if (!JUR.has(PERFIL)) return; const E = EST || await lerEsteira(); if (!E) return; const n = visiveis(E.pecas).filter(precisaDeMim).length;
    nav.querySelectorAll('[data-v2c="esteira"]').forEach(s => { s.textContent = n; s.hidden = !n; s.classList.toggle('hot', n > 0) })
  };

  /* bloco "Peças" no Meu dia (e no roteiro do CEO e das coordenações) */
  const blocoPecas = async () => {
    if (!JUR.has(PERFIL)) return ''; const E = await lerEsteira();
    if (!E) return card('Peças', `<p class="empty">A lista ao vivo das peças precisa do servidor novo deste Mac (feche e abra o atalho "Portal MA").</p>`, 'esteira');
    const F = await fatais(), T = visiveis(E.pecas), M = T.filter(precisaDeMim).sort((a, b) => ((F[a.processo] || { dias: 99 }).dias - (F[b.processo] || { dias: 99 }).dias));
    const n = k => T.filter(x => x.etapa === k).length;
    const ks = Object.entries(ET).filter(([k]) => PERFIL !== 'est' || k === 'rev1' || k === 'devolvida').map(([k, [c, t]]) => `<a class="v2kp ${k === 'devolvida' && n(k) ? 'bad' : ''}" href="#esteira" data-v2et="${k}"><b>${n(k)}</b><span>${t}</span></a>`).join('');
    return card('Peças', `<div class="v2kps">${ks}</div>${M.length ? `<ul class="v1l">${M.slice(0, 8).map(x => item(x, F)).join('')}</ul>${M.length > 8 ? `<p><a href="#esteira">Ver todas na Esteira de peças →</a></p>` : ''}` : `<p class="empty">${PERFIL === 'est' && !quem() ? 'Escolha o seu nome em Minhas peças para ver as suas.' : 'Nenhuma peça esperando por você agora.'}</p>`}`, `${M.length} esperam por você`)
  };
  for (const k of ['meudia', 'ceo', 'coord', 'coordctr']) { const o = V[k]; if (!o) continue; V[k] = async (...a) => { const ini = PERFIS[PERFIL][1][0][1].map(x => x[0]); const r = await o(...a); return (k === 'meudia' || ini[0] === k ? await blocoPecas() : '') + r } }

  /* ---------- estilo ---------- */
  const css = document.createElement('style'); css.textContent = `
nav .v2g{margin:2px 0}nav .v2t{all:unset;box-sizing:border-box;cursor:pointer;display:flex;justify-content:space-between;align-items:center;width:100%;padding:9px 10px;border-radius:6px;color:var(--side-fg);font-weight:700;font-size:13.5px}
nav .v2t:hover{background:rgba(255,255,255,.06)}nav .v2t:focus-visible{outline:2px solid var(--brand);outline-offset:2px}nav .v2t i{font-style:normal;transition:transform .15s;opacity:.7}nav .v2t[aria-expanded="true"] i{transform:rotate(90deg)}
nav .v2t[aria-expanded="true"]{background:rgba(255,255,255,.05)}nav .v2p{padding:2px 0 6px 8px;border-left:1px solid rgba(255,255,255,.12);margin-left:10px}nav .v2n1>.v2t{font-weight:600;font-size:13px;color:var(--side-muted)}
.v2abas{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0}.v2aba{font:inherit;font-size:13.5px;padding:7px 12px;border-radius:999px;border:1px solid var(--line);background:var(--surface,#fff);cursor:pointer}.v2aba.on{background:var(--brand,#c00);color:#fff;border-color:var(--brand)}
.v2f{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:0 0 12px}.v2f input[type=search],.v2f select{font:inherit;padding:7px;border:1px solid var(--line);border-radius:8px}.v2f input[type=search]{flex:1;min-width:200px}.v2chk{font-size:13px}
.v2pc>div{margin:2px 0}.v2bt{display:flex;flex-wrap:wrap;gap:4px;margin-top:6px}.v2bt .btn{margin-left:0!important}.v2msg.v2ok{color:var(--ok)}.v2msg.v2erro{color:var(--bad)}.v2msg ul{margin:4px 0 0 18px;padding:0}.v2mot{color:var(--bad);font-weight:600}
.v2kps{display:grid;grid-template-columns:repeat(auto-fit,minmax(120px,1fr));gap:8px;margin:0 0 10px}.v2kp{display:flex;flex-direction:column;padding:10px;border:1px solid var(--line);border-radius:10px;text-decoration:none;color:inherit;font:inherit;text-align:left;background:var(--surface,#fff);cursor:pointer}.v2kp.on{border-color:var(--brand);box-shadow:inset 0 0 0 1px var(--brand)}.v2cad{margin-top:4px}.v2kp b{font-size:22px}.v2kp span{font-size:12.5px;color:var(--muted)}.v2kp.bad{border-color:var(--bad);background:var(--bad-bg)}
#v2modal{position:fixed;inset:0;background:rgba(0,0,0,.45);z-index:60;display:flex;align-items:flex-start;justify-content:center;padding:6vh 12px}#v2modal[hidden]{display:none}`; document.head.appendChild(css);

  window.V2menu = menuV2;   // login (17/12/2026): o login.js acrescenta "Acessos e senhas" e redesenha o menu
  menuV2(); show(true);
})();
