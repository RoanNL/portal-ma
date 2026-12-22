/* Portal MA, camada final (17/12/2026). Carregada depois do login.js.
   1. Painel de prazos (#painelprazos): pedido do CEO. Ordem pelo prazo de referência (fatal e data interna),
      matriz de Eisenhower, problema e o que verificar em cada card. Dados: /privado/painel-prazos.json
      (ferramentas/prazos/gerar_painel_prazos.py). Só CEO, coordenação, Controladoria, líderes e advogados.
   2. Plano 2027 (#plano2027): CEO vê os números em R$; as coordenações veem as metas por frente, sem R$.
      Dados: /privado/plano2027.json (ferramentas/plano2027/gerar_plano2027.py); o servidor corta a parte do CEO.
   3. Comercial: funil do Kommo (comercial-kommo.json, de ferramentas/kommo/kommo_leitor.py resumo). Sem R$.
   Nada aqui é exemplo: o que não tem fonte aparece como "sem dado" e diz de onde virá. */
(() => {
  const S = window.SESSAO || {};
  const br = iso => { if (!iso) return ''; const [d, h] = String(iso).split('T'); const [a, m, dd] = d.split('-'); return dd ? `${dd}/${m}/${a}${h ? ' ' + h.slice(0, 5) : ''}` : iso };
  const tira = s => String(s || '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
  const kp = (n, l, tom = '') => `<div class="v2kp ${tom}"><b>${n}</b><span>${esc(l)}</span></div>`;
  const PRAZOS = new Set(['ceo', 'coord', 'ctr', 'lider', 'adv']), PLANO = new Set(['ceo', 'coord', 'ctr', 'cfin', 'ccom', 'cmkt', 'lider']);
  const pode = (set, flag) => S.perfil ? (S.perfil === 'ceo' ? set.has(PERFIL) : !!S[flag]) : set.has(PERFIL);

  /* ---------- páginas e menu ---------- */
  MODS.push({ id: 'painelprazos', x: '_', t: 'Painel de prazos', e: 'Vencidos a conferir, validação e próximos prazos' },
    { id: 'plano2027', x: '_', t: 'Plano 2027', e: 'Metas por frente, dono e acompanhamento' });
  window.V1IDS = [...(window.V1IDS || []), 'painelprazos', 'plano2027', 'comercial'];
  for (const [k, P] of Object.entries(PERFIS)) {
    const G = P[1]; if (!Array.isArray(G)) continue;
    if (PRAZOS.has(k)) { const op = G.find(g => g[0] === 'Operação jurídica'); if (op && !op[1].some(x => x[0] === 'painelprazos')) op[1].unshift(['painelprazos', 'Painel de prazos']) }
    if (PLANO.has(k)) {
      const ceo = G.find(g => g[0] === 'CEO');
      if (ceo) { const i = ceo[1].findIndex(x => x[0] === 'estrategia'); if (i >= 0) ceo[1][i] = ['plano2027', 'Plano 2027']; else if (!ceo[1].some(x => x[0] === 'plano2027')) ceo[1].push(['plano2027', 'Plano 2027']) }
      else if (!G[0][1].some(x => x[0] === 'plano2027')) G[0][1].push(['plano2027', 'Plano 2027: metas'])
    }
  }

  /* ---------- 1. Painel de prazos ---------- */
  let PP = null, PPerro = '';
  const lerPP = async () => { if (PP) return PP; try { const r = await fetch('privado/painel-prazos.json', { cache: 'no-store' }); if (!r.ok) { let j = {}; try { j = await r.json() } catch (x) { } throw Error(j.erro || 'HTTP ' + r.status) } PP = await r.json(); PPerro = '' } catch (x) { PPerro = x.message } return PP };
  const QC = { Q1: 'bad', Q2: 'warn', Q3: 'info', Q4: 'neutral' }, QN = { Q1: 'Fazer agora', Q2: 'Agendar', Q3: 'Delegar', Q4: 'Baixar ou descartar' };
  let PF = LS('pp_filtro') || {};
  const refTxt = x => x.ref === null || x.ref === undefined ? 'sem data' : x.ref < 0 ? `passou há ${Math.round(-x.ref)} d.ú.` : x.ref === 0 ? 'hoje' : `em ${Math.round(x.ref)} d.ú.`;
  const itemPP = x => `<li class="ppi"><div><span class="chip ${QC[x.quadrante]}" title="${esc((PP.quadrantes || {})[x.quadrante] || '')}">${x.quadrante} · ${QN[x.quadrante]}</span> <span class="chip ${x.ref !== null && x.ref <= 2 ? 'bad' : 'neutral'}" title="Referência: 60% do fatal e 40% da data interna, em dias úteis">${esc(refTxt(x))}</span>
  ${x.fatal ? `<span class="chip warn">fatal ${esc(br(x.fatal))}</span>` : ''} ${x.interno ? `<span class="chip neutral">data do card ${esc(br(x.interno))}</span>` : ''}${x.concluida ? ` <span class="chip ok">concluído ${esc(br(x.concluida))}</span>` : ''}${x.situacao_pje ? ` <span class="chip info">PJe: ${esc(x.situacao_pje)}</span>` : ''}</div>
  <div><b>${esc(x.processo || 'card sem processo ligado')}</b>${x.partes ? ` · <b>${esc(x.partes)}</b>` : ''}</div>
  <div>${esc(x.titulo)}</div><div class="w">${esc(x.quadro)}${x.coluna ? ' · coluna ' + esc(x.coluna) : ''}${x.responsaveis ? ' · ' + esc(x.responsaveis) : ''}${x.prioridade ? ' · prioridade ' + esc(x.prioridade) : ''}</div>
  <div class="ppprob"><b>Problema:</b> ${esc(x.problema)}</div><div class="ppver"><b>O que verificar:</b> ${esc(x.verificar)}</div>${(x.flags || []).length ? `<div class="w">Também: ${x.flags.map(esc).join(' · ')}</div>` : ''}</li>`;
  const PROC_ALICE = `<details class="gp" data-k="pp-alice"><summary><b>Como a baixa passa a contar</b> <span class="chip warn">sugestão, a confirmar no POP-CTR</span></summary><ol class="v1l">
  <li>Tarefa de protocolo (prazo, inicial, execução) está feita quando o card está em PROTOCOLADO; as demais, em Concluída (regra do CEO de 18/12/2026).</li><li>A Controladoria (Alice) confere no PJe a peça ou o protocolo e valida o card no Juridiq.</li>
  <li>Card em PROTOCOLADO, Protocoladas ou Declinados conta como concluído e não aparece nesta lista. Card que pede validação é validado pela Alice.</li>
  <li>Card criado no perfil do CEO para a equipe: incluir a Controladoria como responsável, para a baixa feita por ela contar.</li></ol></details>`;
  V.painelprazos = async () => {
    if (!pode(PRAZOS, 'prazos')) return '<p class="empty">O painel de prazos é do CEO, da coordenação, da Controladoria, dos líderes e dos advogados.</p>';
    const D = await lerPP(); if (!D) return card('Painel de prazos', `<p class="empty">Sem dado (${esc(PPerro)}). O painel vem de <b>ferramentas/prazos/gerar_painel_prazos.py</b>, que lê o levantamento do Juridiq em Paineis_e_relatorios. Se o erro for 404 de rota, reinicie o atalho "Portal MA".</p>`);
    const sec = D.secoes.find(s => s.id === PF.s) || D.secoes[0];
    const todos = sec.itens, quadros = [...new Set(todos.map(x => x.quadro))].sort(), q = tira(PF.q);
    let L = todos.filter(x => (!PF.qd || x.quadrante === PF.qd) && (!PF.b || x.quadro === PF.b) && (!q || tira([x.titulo, x.processo, x.partes, x.responsaveis, x.coluna].join(' ')).includes(q)));
    if (PF.o === 'q') L = [...L].sort((a, b) => a.quadrante.localeCompare(b.quadrante) || ((a.ref ?? 9999) - (b.ref ?? 9999)));
    const M = D.matriz || {};
    const matriz = `<div class="ppmx">${['Q1', 'Q2', 'Q3', 'Q4'].map(k => `<button type="button" class="ppq ${QC[k]}${PF.qd === k ? ' on' : ''}" data-ppqd="${k}"><b>${M[k] || 0}</b><span>${k} · ${esc(QN[k])}</span><small>${esc((D.quadrantes || {})[k] || '')}</small></button>`).join('')}</div>`;
    const abas = D.secoes.map(s => `<button type="button" class="v2aba${s.id === sec.id ? ' on' : ''}" data-pps="${s.id}">${esc(s.titulo)} <b>${s.total}</b></button>`).join('');
    return `<p class="w">Levantamento do Juridiq: <b>${esc(D.fonte)}</b> · gerado em ${esc(br(D.gerado_em))}${D.quadro_lido ? ` · quadro de ${esc(br(D.quadro_lido))}` : ''}. Ordem: prazo de referência (${esc(D.regra.referencia)}). Dia útil: ${esc(D.regra.dia_util)}.</p>
  ${D.conferencia_pje ? `<p class="w">Conferência no PJe: <b>${esc(D.conferencia_pje)}</b> (coluna situacao em cada card).</p>` : `<p class="w"><span class="chip neutral">conferência no PJe: sem dado</span> ${esc(D.conferencia_pje_falta)}</p>`}
  ${card('Matriz de Eisenhower', matriz + `<p class="w">Urgente: ${esc(D.regra.urgente)}. Importante: ${esc(D.regra.importante)}. Toque num quadrante para filtrar.</p>`, 'todas as seções, menos concluídos')}
  <div class="v2abas">${abas}</div><p class="w">${esc(sec.explica)}</p>${sec.id === 'validar' ? PROC_ALICE : ''}
  <div class="v2f"><input type="search" data-ppq placeholder="Buscar processo, cliente, título ou pessoa" value="${esc(PF.q || '')}">
   <select data-ppb><option value="">Todos os quadros</option>${quadros.map(b => `<option${b === PF.b ? ' selected' : ''}>${esc(b)}</option>`).join('')}</select>
   <select data-ppo><option value="">Ordem: prazo de referência</option><option value="q"${PF.o === 'q' ? ' selected' : ''}>Ordem: quadrante, depois prazo</option></select>
   ${PF.qd ? `<button type="button" class="btn v1mini" data-ppqd="">Tirar o filtro ${esc(PF.qd)}</button>` : ''}</div>
  ${card(esc(sec.titulo), L.length ? `<ul class="v1l">${L.slice(0, 150).map(itemPP).join('')}</ul>` : '<p class="empty">Nada nesta seção com estes filtros.</p>', `${L.length} card(s)${L.length > 150 ? ' · mostrando 150; use a busca' : ''}`)}`
  };
  const rePP = () => { LS('pp_filtro', PF); show(true) };
  document.addEventListener('click', e => { const a = e.target.closest('[data-pps]'); if (a) { PF.s = a.dataset.pps; rePP(); return } const b = e.target.closest('[data-ppqd]'); if (b) { PF.qd = PF.qd === b.dataset.ppqd ? '' : b.dataset.ppqd; rePP() } });
  document.addEventListener('change', e => { const t = e.target; if (t.matches('[data-ppb]')) PF.b = t.value; else if (t.matches('[data-ppo]')) PF.o = t.value; else return; rePP() });
  let tq; document.addEventListener('input', e => { if (!e.target.matches('[data-ppq]')) return; clearTimeout(tq); tq = setTimeout(() => { PF.q = e.target.value; rePP(); setTimeout(() => { const i = document.querySelector('[data-ppq]'); if (i) { i.focus(); i.setSelectionRange(i.value.length, i.value.length) } }, 60) }, 450) });

  /* ---------- 2. Plano 2027 ---------- */
  const lista = a => a && a.length ? `<ul class="v1l">${a.map(t => `<li>${esc(t)}</li>`).join('')}</ul>` : '<p class="empty">Sem dado.</p>';
  const hoje = async () => {
    const o = {};   // valores de hoje que já têm fonte no portal; o resto fica "sem dado"
    if (pode(PRAZOS, 'prazos')) { const D = await lerPP(); if (D) { o.exec = D.secoes.filter(s => !['concluidos_atraso', 'proximos'].includes(s.id)).reduce((a, s) => a + s.itens.filter(x => /EXECU/i.test(x.quadro)).length, 0); o.execFonte = D.fonte } }
    try { const r = await fetch('privado/esteira.json', { cache: 'no-store' }); if (r.ok) { const E = await r.json(); o.prot = E.pecas.filter(x => x.etapa === 'protocolar').length; o.protFonte = br(E.gerado_em) } } catch (x) { }
    return o
  };
  V.plano2027 = async () => {
    if (!pode(PLANO, 'plano')) return '<p class="empty">O Plano 2027 é do CEO e das coordenações. Fale com a sua coordenação sobre as metas do seu setor.</p>'; let D; try { const r = await fetch('privado/plano2027.json', { cache: 'no-store' }); if (!r.ok) { let j = {}; try { j = await r.json() } catch (x) { } throw Error(j.erro || 'HTTP ' + r.status) } D = await r.json() }
      catch (x) { return card('Plano 2027', `<p class="empty">Sem dado (${esc(x.message)}). A página vem de <b>ferramentas/plano2027/gerar_plano2027.py</b>, que lê a versão mais nova do plano em 05_GESTAO/Planejamento_estrategico.</p>`) }
    const M = D.metas || {}, C = PERFIL === 'ceo' ? D.ceo : null, H = await hoje();
    const fonteMes = t => /vencidas em Execu/i.test(t) ? (H.exec !== undefined ? [`${H.exec} cards`, `painel de prazos (${H.execFonte})`] : ['sem dado', 'painel de prazos']) : /sem protocolo/i.test(t) ? (H.prot !== undefined ? [`${H.prot} peças`, `Esteira, Para_protocolar (${H.protFonte})`] : ['sem dado', 'Esteira de peças']) :
      /honor|custo|margem|faturamento|repasse|pagamento/i.test(t) ? ['sem dado', 'fechamento mensal do Financeiro (Lucas), até o dia 10'] : ['sem dado', 'a definir no fechamento do mês'];
    const frentes = (M.frentes || []).map(f => `<div class="plf"><h3>${esc(f.frente)}</h3><p><b>Meta:</b> ${esc(f.meta)}</p>${lista(f.acoes)}<p class="w"><b>Dono:</b> ${esc(f.dono)}</p></div>`).join('');
    return `<p class="w">Fonte: ${esc(D.fonte)} · lido em ${esc(br(D.gerado_em))}. ${C ? 'Você vê os números em R$ (só o CEO).' : 'Metas por frente, sem valores em dinheiro: esses números ficam só com o CEO.'}</p>
  ${(M.correcoes || []).map(t => `<p class="w"><span class="chip warn">correção</span> ${esc(t)}</p>`).join('')}
  ${card('Começa em janeiro', M.prioridades && M.prioridades.length ? `<ol class="v1l">${M.prioridades.map(t => `<li>${esc(t)}</li>`).join('')}</ol>` : '<p class="empty">Sem dado.</p>')}
  <div style="margin-top:14px">${card('Cada frente com dono e meta', `<div class="plfs">${frentes || '<p class="empty">Sem dado.</p>'}</div>`)}</div>
  <div style="margin-top:14px">${card('1º trimestre: o que cada frente faz, mês a mês', tbl(['Frente', 'Dono', 'Janeiro', 'Fevereiro', 'Março'], (M.trimestre1 || []).map(t => [esc(t.frente), `<b>${esc(t.dono)}</b>`, esc(t.jan), esc(t.fev), esc(t.mar)])))}</div>
  <div style="margin-top:14px">${card('Metas de ação com dono', tbl(['O quê', 'Meta', 'Dono'], (M.metas_acao || []).map(m => [esc(m.o_que), `<b>${esc(m.valor)}</b>`, esc(m.dono)])))}</div>
  <div style="margin-top:14px">${card('Indicadores do 1º trimestre', tbl(['Indicador', 'jan', 'fev', 'mar', 'Se ficar abaixo'], ((C && C.indicadores_tri1) || M.indicadores_tri1 || []).map(x => [esc(x.indicador), esc(x.jan), esc(x.fev), esc(x.mar), esc(x.se_abaixo)])) + (C ? '' : '<p class="w">Faturamento, custo e caixa ficam só na página do CEO.</p>'))}</div>
  <div style="margin-top:14px">${card('Acompanhamento mensal', tbl(['Indicador', 'Hoje', 'De onde vem'], (M.acompanhamento && M.acompanhamento.mes || []).map(t => { const [v, f] = fonteMes(t); return [esc(t), v === 'sem dado' ? '<span class="chip neutral">sem dado</span>' : `<b>${esc(v)}</b>`, esc(f)] }))
      + `<p class="w"><b>Todo trimestre:</b> ${esc((M.acompanhamento || {}).trimestre || 'sem dado')} · <b>Quem cuida:</b> ${esc((M.acompanhamento || {}).quem || 'sem dado')}</p>`)}</div>
  ${C ? `<div style="margin-top:14px">${card('Números do plano (R$ mil)', `${lista(C.cabecalho)}${tbl(['Mês', 'Faturamento', 'Custo', 'Resultado', 'Contratos', 'Caixa', 'Distribuição'], (C.meses || []).map(m => [esc(m.mes), esc(m.faturamento), esc(m.custo), esc(m.resultado), esc(m.contratos), esc(m.caixa), esc(m.distribuicao)]))}<h3>Por linha de receita (dezembro)</h3>${lista(C.linhas_receita)}`, 'só o CEO')}</div>
   <div style="margin-top:14px">${card('Cascata de metas', `<p>${(C.cascata || []).map(esc).join(' · ') || 'Sem dado.'}</p>`, 'só o CEO')}</div>
   <div style="margin-top:14px">${card('O que os dados dizem', lista(C.gestao) + '<h3>Notas</h3>' + lista(C.notas), 'só o CEO')}</div>` : ''}`
  };

  /* ---------- 3. Comercial: funil do Kommo ---------- */
  let KM = null;
  const lerKommo = async () => { if (KM) return KM; try { const r = await fetch('comercial-kommo.json', { cache: 'no-store' }); if (!r.ok) throw Error('HTTP ' + r.status); KM = await r.json() } catch (x) { KM = { erro: x.message } } return KM };
  const kommoHTML = async (curto) => {
    const K = await lerKommo();
    if (K.erro) return card('Funil (Kommo)', `<p class="empty">Sem dado (${esc(K.erro)}). Vem de <b>ferramentas/kommo/kommo_leitor.py resumo</b>, que grava fonte/comercial-kommo.json; depois rode o montar.py.</p>`);
    const kp4 = `<div class="v2kps">${kp(K.leads_novos_hoje ?? '—', 'leads novos hoje')}${kp(K.leads_novos_7d ?? '—', 'leads novos em 7 dias')}${kp(K.retornos_atrasados ?? '—', 'retornos atrasados', K.retornos_atrasados ? 'bad' : '')}${kp(K.retornos_hoje ?? '—', 'retornos para hoje')}</div>`;
    const F = (K.funis || []).map(f => {
      const E = f.etapas.filter(e => e.nome), mx = Math.max(1, ...E.map(e => e.leads)), tot = E.reduce((a, e) => a + e.leads, 0);
      return `<details class="gp" data-k="km-${esc(f.nome)}"${curto ? '' : ' open'}><summary><b>${esc(f.nome)}</b> <span class="w">${tot} leads</span></summary><div class="hb">${E.map(e => `<div class="hr" title="${esc(e.nome)}: ${e.leads}"><span class="hl">${esc(e.nome)}</span><span class="ht">${e.leads ? `<i style="width:${e.leads / mx * 100}%"></i>` : ''}</span><b>${e.leads}</b></div>`).join('')}</div></details>`
    }).join('');
    return card('Funil (Kommo)', kp4 + (curto ? `<p><a href="#comercial">Ver os funis e as etapas →</a></p>` : F) + `<p class="w">Fonte: ${esc(K.fonte || 'Kommo')} · atualizado em ${esc(br(K.atualizado))}. ${esc(K.obs || '')}</p>`, 'só leitura, sem valores')
  };
  V.comercial = async () => `${await kommoHTML(false)}<div style="margin-top:14px">${card('O que ainda não tem fonte', tbl(['Indicador', 'Situação', 'De onde virá'], [['Contratos assinados', '<span class="chip neutral">sem dado</span>', 'ZapSign ou painel do Leonardo (Apps Script), quando compartilhado com a conta do escritório'], ['Tempo do contrato à pasta completa', '<span class="chip neutral">sem dado</span>', 'card da inicial no Juridiq (FAP até CHECK 1)'], ['Conversão do closer', '<span class="chip neutral">sem dado</span>', 'etapas "Atendimento agendado" e "Venda ganha" do Kommo, com histórico'], ['CAC por área', '<span class="chip neutral">sem dado</span>', 'Kommo com a origem do lead e o custo dos anúncios (meta do Plano 2027)']]))}</div>`;
  const oScom = V.scom; if (oScom) V.scom = async (...a) => (await kommoHTML(true)) + '<div style="margin-top:14px"></div>' + (await oScom(...a));
  { const m = MODS.find(x => x.id === 'comercial'); if (m) { m.t = 'Funil comercial (Kommo)'; m.e = 'Leads, funis, etapas e retornos' } }

  /* ---------- estilo ---------- */
  const css = document.createElement('style'); css.textContent = `
.ppmx{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}.ppq{font:inherit;text-align:left;display:flex;flex-direction:column;gap:2px;padding:12px;border:1px solid var(--line);border-left-width:5px;border-radius:10px;background:var(--surface,#fff);cursor:pointer;color:inherit}
.ppq b{font-size:24px}.ppq small{color:var(--muted);font-size:12px}.ppq.bad{border-left-color:var(--bad)}.ppq.warn{border-left-color:var(--warn,#d98a1c)}.ppq.info{border-left-color:#2f6f9f}.ppq.neutral{border-left-color:#8a8082}.ppq.on{box-shadow:inset 0 0 0 2px var(--brand)}
.ppi>div{margin:2px 0}.ppprob{color:var(--bad)}.ppver{color:var(--ok)}
.plfs{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:12px}.plf{border:1px solid var(--line);border-radius:10px;padding:12px}.plf h3{margin:0 0 6px}.plf p{margin:4px 0}`; document.head.appendChild(css);

  if (window.V2menu) V2menu();
  if (['#painelprazos', '#plano2027', '#comercial', '#scom'].includes(location.hash)) show(true);
})();
