/* Portal MA v1.0 (14/12/2026): páginas que estavam "em construção", busca rápida (Ctrl+K),
   check-in do Scrum em áudio ou texto, relato de problema da automação e selo de atualização.
   Dados: v1.json (ferramentas/v1/gerar_v1.py), quadro.json, painel.json e os bancos do servidor
   (/privado/banco/<nome>.json, gravados em 05_GESTAO/Portal_MA_bancos). Nada aqui é exemplo. */
(() => {
  const $ = (s, r = document) => r.querySelector(s);
  const cd = (h, sub, body) => card(h, body, sub);
  const CX = {}; const J = async n => { if (!CX[n]) { CX[n] = fetch(n).then(r => { if (!r.ok) throw Error('HTTP ' + r.status); return r.json() }).catch(e => { delete CX[n]; throw e }) } return CX[n] };
  const banco = async n => { try { const r = await fetch('privado/banco/' + n + '.json'); return r.ok ? await r.json() : null } catch (x) { return null } };
  const salvar = async (n, o) => { const r = await fetch('banco?nome=' + n, { method: 'POST', body: JSON.stringify(o) }); const j = await r.json(); if (!r.ok) throw Error(j.erro || 'não salvou'); return j };
  const tira = s => String(s || '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().trim();
  const eu = () => LS('pessoa') || PNOME[PERFIL] || '';
  const meu = (quem, n) => { n = tira(n); if (!n) return false; return String(quem || '').split(',').some(q => { q = tira(q); return q && (q === n || q.startsWith(n + ' ') || n.startsWith(q + ' ')) }) };
  const br = iso => { if (!iso) return ''; const [d, h] = String(iso).split('T'); const [a, m, dd] = d.split('-'); return `${dd}/${m}${h ? ' ' + h.slice(0, 5) : ''}` };
  const diasDe = s => { const m = /(\d\d)\/(\d\d)\/(\d{4})/.exec(s || ''); if (!m) return null; const h = new Date(); h.setHours(12, 0, 0, 0); return Math.round((new Date(+m[3], m[2] - 1, +m[1], 12) - h) / 864e5) };
  const chipPrazo = d => d === null ? '<span class="chip neutral">sem data</span>' : d < 0 ? `<span class="chip bad">passou há ${-d} d</span>` : d === 0 ? '<span class="chip bad">hoje</span>' : d <= 2 ? `<span class="chip warn">em ${d} d</span>` : `<span class="chip neutral">em ${d} d</span>`;
  const kpi = (n, l, tom = '') => `<div class="v1k ${tom}"><b>${n}</b><span>${esc(l)}</span></div>`;
  const kpis = a => `<div class="v1ks">${a.join('')}</div>`;
  const lista = (L, f, vazio = 'Nada aqui agora.') => L.length ? `<ul class="v1l">${L.map(f).join('')}</ul>` : `<p class="empty">${esc(vazio)}</p>`;
  const seletor = (nomes, rot = 'Quem é você') => { const p = eu(); return `<label class="vercomo v1sel">${rot} <select data-v1pessoa><option value="">Escolha o seu nome</option>${nomes.map(n => `<option${tira(n) === tira(p) ? ' selected' : ''}>${esc(n)}</option>`).join('')}</select></label>` };
  document.addEventListener('change', e => { const s = e.target.closest('[data-v1pessoa]'); if (!s) return; LS('pessoa', s.value); try { localStorage.setItem('pessoa', s.value) } catch (x) { } show(true) });
  const linhasQ = async () => { const Q = await J('quadro.json'); return Object.entries(Q.setores).flatMap(([k, S]) => S.linhas.map(l => ({ k, l, d: diasDe(l[0]), fatal: /fatal/.test(l[0]) }))) };
  const nomesQ = async () => [...new Set((await linhasQ()).flatMap(x => String(x.l[5] || '').split(',').map(s => s.trim())))].filter(n => n && n !== 'Sem responsável').sort((a, b) => a.localeCompare(b, 'pt'));
  const linhaCard = x => `<li>${chipPrazo(x.d)}${x.fatal ? ' <span class="chip bad">fatal</span>' : ''} <b>${esc(x.l[2])}</b> <span class="w">${esc(x.l[1])} · ${esc(x.k)}</span><br>${esc(x.l[6] || x.l[4] || '')}<span class="w"> · ${esc(x.l[5] || 'Sem responsável')}</span></li>`;
  const abrirPeca = x => `<button type="button" class="btn v1mini" data-v1abrir="${esc(x.rel)}">Abrir</button>`;
  document.addEventListener('click', async e => { const b = e.target.closest('[data-v1abrir]'); if (!b) return; b.disabled = true; try { const r = await fetch('abrir?c=' + encodeURIComponent(b.dataset.v1abrir.replace(/^Em_confeccao\//, 'Em_confeccao/')), { method: 'POST' }); b.textContent = r.ok ? 'Aberta no Word' : 'Não abriu' } catch (x) { b.textContent = 'Não abriu' } });
  const ETAPA = { elaborada: ['neutral', 'Em elaboração'], parecer: ['info', 'Parecer'], revisada: ['info', 'Revisada (_rev)'], correcao: ['bad', 'Devolvida para correção'], conferencia: ['warn', 'Conferência do dia'], protocolar: ['warn', 'Aguardando protocolo'], protocolado: ['ok', 'Protocolada'] };
  const chipE = e => { const [t, n] = ETAPA[e] || ['neutral', e]; return `<span class="chip ${t}">${n}</span>` };

  /* ---------- selo de atualização ---------- */
  const selo = async () => {
    try {
      const Q = await J('quadro.json'), f = $('#faixaDado'); const t = Date.parse(Q.gerado_em); const h = Math.round((Date.now() - t) / 36e5);
      f.hidden = false; f.className = 'faixa v1selo ' + (h > 26 ? 'velho' : ''); f.innerHTML = `Dados do Juridiq lidos em <b>${br(Q.gerado_em)}</b>${h > 26 ? ` (há ${Math.round(h / 24)} dia(s)). A rotina "Atualização do portal" refaz a leitura todo dia, de domingo a sexta, às 22h30; o que mudou depois disso aparece na leitura seguinte.` : ' · atualizado.'}`
    } catch (x) { }
  };

  /* ---------- últimas informações do tribunal (fila de protocolo) ---------- */
  const tribHTML = x => {
    if (x.etapa !== 'protocolar') return ''; const T = x.trib;
    if (!x.proc) return `<div class="w">${/inicia/i.test(x.fila || '') ? 'Inicial: ainda não há processo; os dados entram no cadastro da inicial.' : 'O número do processo não está no nome do arquivo: confira o processo no PJe antes de protocolar.'}</div>`;
    if (!T) return `<div class="w">Processo ${esc(x.proc)}: o tribunal não respondeu na leitura das 22h30. Confira no PJe.</div>`;
    const pz = (T.prazos || []).map(p => `<li>${esc(p.ato || 'Intimação')} de ${br(p.expedido)} para ${esc(p.parte)}: ${p.dias || '—'} dias${p.limite ? `, limite no PJe ${br(p.limite)}` : ''}${p.ciencia ? `, ciência em ${br(p.ciencia)}` : ', ciência ainda não dada'}</li>`).join('');
    return `<details class="gp v1trib"><summary><b>Dados do tribunal</b> <span class="w">${esc(x.proc)} · último andamento ${br(T.ultimo && T.ultimo.data)}${T.antigo ? ' (leitura anterior)' : ''}</span></summary>
  <ul class="v1l"><li><b>Processo:</b> ${esc(x.proc)} · ${esc((T.portal || '').toUpperCase())} · ${esc(T.orgao || '')}</li><li><b>Classe:</b> ${esc(T.classe || '—')}${T.fase ? ` · fase ${esc(T.fase)}` : ''}</li>
  <li><b>Último andamento (${br(T.ultimo && T.ultimo.data)}):</b> ${esc(((T.ultimo && T.ultimo.textos) || []).join('; ') || '—')}</li>
  <li><b>Prazos abertos do nosso cliente:</b>${pz ? `<ul>${pz}</ul>` : ' nenhum no PJe.'}</li>
  <li><b>Últimos documentos:</b><ul>${(T.docs || []).map(d => `<li>${esc(d)}</li>`).join('')}</ul></li></ul>
  <p class="w">Lido no PJe em ${br(T.lido_em)}. Quem protocola só confere estes dados e a peça, e protocola. O prazo do escritório continua sendo o do card.</p></details>`
  };
  /* ---------- páginas ---------- */
  const P = {};
  P.coord = async () => {
    const L = await linhasQ(), F = await J('filas.json').catch(() => null), v = await J('v1.json').catch(() => null);
    const venc = L.filter(x => x.d !== null && x.d < 0), hoje = L.filter(x => x.d === 0 || (x.d === 1)), semDono = L.filter(x => !x.l[5] || /Sem respons/.test(x.l[5]));
    const porSetor = Object.entries(L.reduce((a, x) => { (a[x.k] = a[x.k] || { t: 0, v: 0 }); a[x.k].t++; if (x.d !== null && x.d < 0) a[x.k].v++; return a }, {})).sort((a, b) => b[1].v - a[1].v);
    const est = v ? v.esteira : [], corr = est.filter(x => x.etapa === 'correcao'), prot = est.filter(x => x.etapa === 'protocolar');
    await lerDec(); const del = DEC ? Object.values(DEC).filter(d => d.id.startsWith('del:') && d.estado === 'enviado') : [];
    return kpis([kpi(hoje.length, 'vencem hoje ou amanhã', hoje.length ? 'warn' : ''), kpi(venc.length, 'vencidas', venc.length ? 'bad' : ''), kpi(semDono.length, 'sem responsável', semDono.length ? 'bad' : ''), kpi(prot.length, 'peças aguardando protocolo'), kpi(corr.length, 'devolvidas para correção', corr.length ? 'warn' : '')])
      + cd('1. Ordens do CEO e delegações esperando', '', lista(del, d => `<li><b>${esc(d.titulo || d.id)}</b><br>${esc(d.texto || d.opcao || '')}<span class="w"> · para ${esc(d.para || '—')} · ${br(d.quando)}</span></li>`, 'Nenhuma delegação aberta.'))
      + cd('2. O que vence hoje e amanhã', 'Juridiq', lista(hoje.sort((a, b) => a.d - b.d).slice(0, 60), linhaCard, 'Nada vence hoje nem amanhã.'))
      + cd('3. Setores: abertas e vencidas', 'clique para abrir o dashboard', `<div class="v1grid">${porSetor.map(([k, c]) => `<a class="v1set" href="#dset-${k}"><b>${esc(k)}</b><span>${c.t} abertas</span><span class="${c.v ? 'v1r' : ''}">${c.v} vencidas</span></a>`).join('')}</div>`)
      + cd('4. Tarefas sem responsável', 'delegar hoje', lista(semDono.slice(0, 40), linhaCard, 'Todas as tarefas têm dono.'))
      + cd('5. Peças devolvidas para correção', '02_PRAZOS_E_PROTOCOLO', lista(corr, x => `<li>${chipE(x.etapa)} <b>${esc(x.nome)}</b><span class="w"> · ${esc(x.pessoa || 'sem dono identificado')} · ${br(x.quando)}</span> ${abrirPeca(x)}</li>`, 'Nenhuma.'))
      + cd('6. Fila de protocolo', 'Para_protocolar · dados do tribunal lidos às 22h30', lista(prot.slice(0, 80), x => `<li>${esc(x.fila || '')} · <b>${esc(x.nome)}</b><span class="w"> · ${esc(x.pessoa || '')} · ${br(x.quando)}</span> ${abrirPeca(x)}${tribHTML(x)}</li>`, 'Fila vazia.'))
      + cd('7. Falhas das automações', '', `<p>Veja a página <a href="#automacoes">Automações</a> e os relatos da equipe:</p>${await relatos()}`)
  };
  const relatos = async () => { const R = (await banco('problemas')) || []; const A = R.filter(r => r.situacao !== 'resolvido').slice(-15).reverse(); return lista(A, r => `<li><span class="chip ${r.gravidade === 'alta' ? 'bad' : 'warn'}">${esc(r.gravidade || 'média')}</span> <b>${esc(r.onde || '')}</b> ${esc(r.texto || '(áudio)')}<span class="w"> · ${esc(r.pessoa || '')} · ${br(r.criado_em)}</span></li>`, 'Nenhum problema relatado em aberto.') };
  P.coordctr = async () => {
    const v = await J('v1.json'), L = await linhasQ(), c = v.controladoria; const suc = L.filter(x => x.k === 'sucesso'); let jc = null; try { jc = await J('jurichat-envios.json') } catch (x) { }
    return kpis([kpi(suc.filter(x => x.d !== null && x.d < 0).length, 'cards do Sucesso vencidos', 'bad'), kpi(suc.length, 'cards do Sucesso abertos'), kpi(jc ? jc.envios.length : '—', 'envios do JuriChat registrados'), kpi(c ? br(c.data) : '—', 'última leitura da Controladoria')])
      + cd('Controladoria: relatório da última leitura', c ? br(c.data) : '', c ? `<details class="gp" open><summary><b>Abrir o relatório</b></summary><div class="v1md">${c.html}</div></details>${c.demandas ? `<details class="gp"><summary><b>Demandas (peças que não vêm de publicação)</b></summary><div class="v1md">${c.demandas}</div></details>` : ''}` : '<p class="empty">Ainda não há relatório.</p>')
      + cd('Sucesso do Cliente: o que venceu', 'Juridiq', lista(suc.filter(x => x.d !== null && x.d < 0).sort((a, b) => a.d - b.d).slice(0, 50), linhaCard, 'Nada vencido.'))
      + cd('Clientes críticos e reclamações', '', `<p class="w">Ainda sem fonte automática: a leitura das conversas do JuriChat entra quando o Gabriel liberar a API. Registre aqui pelo botão <b>Relatar problema</b> (onde: "Cliente crítico").</p>`)
  };
  P.compromissos = async () => {
    const v = await J('v1.json'); const C = v.compromissos.map(c => ({ ...c, d: diasDe(c.prazo) })); const tipos = [...new Set(C.map(c => c.tipo))];
    const prox = C.filter(c => c.d !== null && c.d >= 0).sort((a, b) => a.d - b.d), pas = C.filter(c => c.d !== null && c.d < 0);
    return kpis([kpi(prox.filter(c => c.d <= 7).length, 'nos próximos 7 dias', 'warn'), kpi(prox.length, 'a vir'), kpi(pas.length, 'com data passada e sem baixa', 'bad')])
      + `<p class="w">Lidos dos cards do Juridiq (quadro de ${br(v.quadro_lido)}). Cada linha é um card com audiência, perícia, sustentação, memorial, liminar, despacho, diligência ou cumprimento de decisão no "o que falta".</p>`
      + tipos.map(t => { const X = C.filter(c => c.tipo === t).sort((a, b) => (a.d ?? 999) - (b.d ?? 999)); return `<details class="gp" data-k="cmp-${esc(t)}"><summary><b>${esc(t)}</b> <span class="chip neutral">${X.length}</span> <span class="chip bad">${X.filter(c => c.d !== null && c.d < 0).length} sem baixa</span></summary>${lista(X.slice(0, 120), c => `<li>${chipPrazo(c.d)} <b>${esc(c.parte)}</b> <span class="w">${esc(c.processo)}</span><br>${esc(c.falta)}<span class="w"> · ${esc(c.quem)} · ${esc(c.cobrar)}</span></li>`)}</details>` }).join('')
      + cd('Checklist de cada tipo', 'padrão do escritório', `<ul class="v1l"><li><b>Audiência:</b> cliente avisado (régua de audiências), testemunhas, teste de acesso 2 dias úteis antes, documentos e ata virando card.</li><li><b>Perícia:</b> aviso ao cliente, quesitos, assistente técnico, documentos médicos.</li><li><b>Sustentação e memorial:</b> pedido no JTe no prazo, memorial ao gabinete, roteiro.</li><li><b>Liminar e tutela:</b> acompanhar até o cumprimento efetivo; descumprimento vira petição.</li><li><b>Cumprimento de decisão:</b> reintegração, implantação ou alvará conferidos nos autos.</li></ul>`)
  };
  P.meuscompromissos = async () => {
    const v = await J('v1.json'), n = eu(), nomes = await nomesQ(); const C = v.compromissos.filter(c => meu(c.quem, n)).map(c => ({ ...c, d: diasDe(c.prazo) })).sort((a, b) => (a.d ?? 999) - (b.d ?? 999));
    return seletor(nomes) + (n ? cd('Meus compromissos', `${C.length}`, lista(C, c => `<li>${chipPrazo(c.d)} <span class="chip info">${esc(c.tipo)}</span> <b>${esc(c.parte)}</b> <span class="w">${esc(c.processo)}</span><br>${esc(c.falta)}</li>`, 'Você não tem compromisso nos cards.')) : '<p class="empty">Escolha o seu nome.</p>')
  };
  P.precedentes = async () => {
    const v = await J('v1.json'); const R = v.precedentes;
    return `<div class="callout"><div><b>Relatório de precedentes da rotina semanal.</b> Cada precedente é conferido na fonte oficial; o que não tem fonte não entra. Para atualizar fora do dia, use o botão abaixo: o pedido vai para a fila do Claude.</div></div><div class="gr" style="margin:10px 0"><button type="button" class="btn primary" style="width:auto" data-v1ped="precedentes">Atualizar precedentes e teses agora</button><span class="w" data-v1pedmsg></span></div>`
      + (R.length ? R.map((r, i) => `<details class="gp"${i ? '' : ' open'}><summary><b>${esc(br(r.data))}</b> · ${esc(r.titulo)}</summary><div class="v1md">${r.html}</div></details>`).join('') : '<p class="empty">Ainda não há relatório.</p>')
  };
  document.addEventListener('click', async e => {
    const b = e.target.closest('[data-v1ped]'); if (!b) return; const m = b.parentElement.querySelector('[data-v1pedmsg]'); b.disabled = true;
    const T = { precedentes: ['Atualizar precedentes e teses', 'Rodo a pesquisa de precedentes (skill mataide-precedentes), cruzo com os processos e atualizo a página.'] }[b.dataset.v1ped];
    try { const r = await fetch('decisao', { method: 'POST', body: JSON.stringify({ id: 'ped:' + b.dataset.v1ped + ':' + Date.now(), titulo: T[0], opcao: T[0], faz: T[1], texto: 'Pedido pelo portal' }) }); if (!r.ok) throw 0; m.textContent = 'Pedido na fila do Claude. Diga "faça minhas decisões do painel" ou espere a próxima rodada.' } catch (x) { b.disabled = false; m.textContent = 'Não salvou.' }
  });
  const CK = [['Sigilo', 'Pastas de clientes só com quem trabalha no caso', 'Dr. Max'], ['Sigilo', 'Senhas no gerenciador do escritório, nunca em planilha ou portal', 'Lucas'], ['Acessos', 'Revisão mensal de quem acessa Juridiq, Drive e PJe', 'Lucas'], ['Acessos', 'Desligamento: acessos cortados no mesmo dia', 'Lucas'], ['LGPD', 'Gravação de atendimento só com autorização do cliente registrada', 'Gilberto'], ['LGPD', 'Compartilhar com parceiro só com autorização do cliente', 'Gilberto'], ['LGPD', 'Dados pessoais fora de grupos de WhatsApp pessoais', 'Lara'], ['LGPD', 'Portal interno nunca publicado em link aberto', 'Dr. Max'], ['OAB', 'Publicidade dentro do Provimento da OAB (sem promessa de resultado)', 'Thiago'], ['OAB', 'Nada de captação: sem honorário ou "não precisa pagar nada" na consulta', 'Gilberto'], ['Processos', 'Decisão desfavorável só vai ao cliente depois de alinhada com o CEO', 'Lara'], ['Processos', 'Valores e alvarás validados pelo Lucas antes de comunicar', 'Lucas'], ['Processos', 'Peça sai limpa, sem observação de IA', 'Marcus'], ['Segurança', 'Certificado digital só no computador autorizado', 'Gabriel']];
  P.compliance = async () => {
    const B = (await banco('compliance')) || []; const st = i => B.filter(x => x.item === i).sort((a, b) => (a.criado_em || '').localeCompare(b.criado_em || '')).pop();
    const ok = CK.filter((c, i) => (st(i) || {}).ok === true).length;
    return kpis([kpi(`${ok}/${CK.length}`, 'itens conferidos', ok === CK.length ? 'ok' : 'warn')]) + `<p class="w">Clique em "Conferi" quando o responsável verificar o item. Cada clique fica registrado com data e nome.</p>`
      + [...new Set(CK.map(c => c[0]))].map(g => cd(g, '', `<ul class="v1l">${CK.map((c, i) => c[0] !== g ? '' : (() => { const s = st(i); return `<li><span class="chip ${s && s.ok ? 'ok' : 'neutral'}">${s && s.ok ? 'conferido ' + br(s.criado_em) : 'a conferir'}</span> <b>${esc(c[1])}</b><span class="w"> · responsável: ${esc(c[2])}${s && s.pessoa ? ' · último: ' + esc(s.pessoa) : ''}</span> <button type="button" class="btn v1mini" data-v1ck="${i}">Conferi</button></li>` })()).join('')}</ul>`)).join('')
  };
  document.addEventListener('click', async e => { const b = e.target.closest('[data-v1ck]'); if (!b) return; b.disabled = true; try { await salvar('compliance', { item: +b.dataset.v1ck, ok: true, pessoa: eu() || 'sem nome' }); show(true) } catch (x) { b.textContent = 'Não salvou' } });
  const SIT = { proposto: 'neutral', 'em andamento': 'info', 'em risco': 'warn', atrasado: 'bad', 'concluído': 'ok', pausado: 'neutral' };
  // Bonificação por projeto (decisão do CEO, 14/12/2026): paga só no fim, com o nível atingido, a cada participante: advogado R$ 500, colaborador R$ 200, estagiário R$ 100.
  let PAP = null; const papeis = async () => { if (!PAP) { try { PAP = await J('papeis.json') } catch (x) { PAP = { bonus: { advogado: 500, colaborador: 200, estagiario: 100 }, papel: {}, setor: {} } } } return PAP };
  const NOMEP = { advogado: 'advogado', colaborador: 'colaborador', estagiario: 'estagiário' };
  const reais = v => 'R$ ' + Number(v || 0).toLocaleString('pt-BR');
  const nomesDe = s => String(s || '').split(/,| e /).map(x => x.trim()).filter(Boolean);
  const papelDe = n => { const k = Object.keys(PAP.papel).find(k => tira(k) === tira(n) || tira(n).startsWith(tira(k) + ' ') || tira(k).startsWith(tira(n) + ' ')); return k ? PAP.papel[k] : 'colaborador' };
  const equipeP = p => { const M = new Map(); nomesDe(p.responsavel).forEach(n => M.set(tira(n), { nome: n, papel: papelDe(n), situacao: 'aceito', dono: true })); (p.participantes || []).forEach(x => { if (!M.has(tira(x.nome))) M.set(tira(x.nome), { ...x, papel: x.papel || papelDe(x.nome) }) }); return [...M.values()] };
  const bonusP = p => equipeP(p).filter(x => x.situacao !== 'indicado' && x.situacao !== 'recusou').reduce((s, x) => s + (PAP.bonus[x.papel] || 0), 0);
  const ritmo = p => {
    const e = p.etapas || [], pr = e.length ? e.filter(x => x.ok).length / e.length : 0, i = Date.parse((p.inicio || '') + 'T12:00'), f = Date.parse((p.fim || '') + 'T12:00'), h = Date.now();
    const tempo = isNaN(i) || isNaN(f) || f <= i ? null : Math.min(1, Math.max(0, (h - i) / (f - i))), dur = isNaN(i) || isNaN(f) ? null : Math.round((f - i) / 864e5), mov = p.alterado_em || p.criado_em, parado = mov ? Math.floor((h - Date.parse(mov)) / 864e5) : null;
    let r; if (p.situacao === 'concluído') r = ['ok', 'concluído']; else if (p.situacao === 'proposto') r = ['neutral', 'a começar']; else if (tempo === null) r = ['neutral', 'sem datas']; else if (h > f) r = ['bad', 'prazo passou']; else if (pr + 0.15 >= tempo) r = ['ok', 'no ritmo']; else r = ['warn', 'atrás do ritmo'];
    return { pr: Math.round(pr * 100), tempo: tempo === null ? null : Math.round(tempo * 100), dur, parado, r }
  };
  const projHTML = (p, edita) => {
    const e = p.etapas || [], R = ritmo(p), Q = equipeP(p), b = p.bonus || 'a apurar';
    return `<details class="gp v1proj"><summary><span class="chip ${SIT[p.situacao] || 'neutral'}">${esc(p.situacao || 'proposto')}</span> <span class="chip ${R.r[0]}">${R.r[1]}</span> <b>${esc(p.titulo)}</b> <span class="w">· ${esc(p.setor)} · ${esc(p.responsavel)} · até ${esc(br(p.fim))}</span><div class="v1bar"><i style="width:${R.pr}%"></i></div></summary>
  <div class="grid g2"><div><p><b>Nível a atingir:</b> ${esc(p.indicador || '—')}</p>
  <p class="w">Andamento ${R.pr}% das etapas${R.tempo !== null ? ` · ${R.tempo}% do prazo já passou` : ''}${R.dur !== null ? ` · duração ${R.dur} dias${R.dur > 92 ? ' (mais de 3 meses: rever)' : ''}` : ''}${R.parado !== null && p.situacao !== 'concluído' ? ` · última mexida há ${R.parado} dia(s)${R.parado > 7 ? ' ⚠' : ''}` : ''}</p>
  <ul class="v1l">${e.map((x, i) => `<li><label><input type="checkbox" data-v1etapa="${esc(p.id)}" data-i="${i}"${x.ok ? ' checked' : ''}${edita ? '' : ' disabled'}> ${esc(x.t)}</label></li>`).join('')}</ul></div>
  <div><h3 style="margin-top:0">Equipe e bonificação</h3><ul class="v1l">${Q.map(x => `<li>${esc(x.nome)} <span class="w">· ${NOMEP[x.papel]}${x.dono ? ' · responsável' : ''}</span> ${x.situacao === 'indicado' ? '<span class="chip warn">indicado, falta aceitar</span>' : x.situacao === 'recusou' ? '<span class="chip neutral">recusou</span>' : `<span class="chip ok">${reais(PAP.bonus[x.papel])}</span>`}</li>`).join('')}</ul>
  <p><b>Bonificação do projeto:</b> ${reais(bonusP(p))} <span class="chip ${b === 'liberado' ? 'ok' : b === 'não atingido' ? 'bad' : 'neutral'}">${esc(b)}</span><br><span class="w">Paga só na conclusão, se o nível for atingido. Quem confirma é o CEO.</span></p>
  ${edita ? `<div class="v1form"><input data-pp="nome" placeholder="Pôr alguém na equipe" list="v1nomes"><button type="button" class="btn v1mini" data-v1part="${esc(p.id)}">Incluir</button></div>` : ''}</div></div>
  ${edita ? `<div class="gr">${Object.keys(SIT).map(s => `<button type="button" class="btn v1mini${s === p.situacao ? ' primary' : ''}" data-v1sit="${esc(p.id)}" data-s="${s}">${s}</button>`).join('')}</div>` : ''}
  ${PERFIL === 'ceo' && p.situacao === 'concluído' ? `<div class="gr"><b>Nível atingido?</b> <button type="button" class="btn v1mini${b === 'liberado' ? ' primary' : ''}" data-v1bonus="${esc(p.id)}" data-b="liberado">Sim, liberar o bônus</button><button type="button" class="btn v1mini${b === 'não atingido' ? ' primary' : ''}" data-v1bonus="${esc(p.id)}" data-b="não atingido">Não atingiu</button></div>` : ''}</details>`
  };
  const PROJ = {};
  const indicacoes = (B) => {
    const ativos = B.filter(p => !['concluído', 'pausado'].includes(p.situacao)); const em = n => ativos.some(p => equipeP(p).some(x => tira(x.nome) === tira(n) && x.situacao !== 'recusou'));
    const st = s => tira(s).split(/[^a-z]+/).filter(w => w.length > 3);
    return Object.keys(PAP.papel).filter(n => !em(n)).map(n => { const s = PAP.setor[n] || ''; const sug = ativos.filter(p => st(p.setor).some(w => st(s).includes(w))).slice(0, 3); return { n, s, papel: PAP.papel[n], sug: sug.length ? sug : ativos.filter(p => p.setor === 'Geral' || /equipe|todos/i.test(p.setor)).slice(0, 2) } })
  };
  P.projetos = async () => {
    const B = (await banco('projetos')) || []; await papeis(); B.forEach(p => PROJ[p.id] = p); const se = [...new Set(B.map(p => p.setor))]; const ed = true;
    const R = B.map(p => ({ p, R: ritmo(p) })), atr = R.filter(x => ['atrás do ritmo', 'prazo passou'].includes(x.R.r[1])), par = R.filter(x => x.p.situacao === 'em andamento' && x.R.parado > 7);
    const prev = B.filter(p => !['pausado'].includes(p.situacao) && p.bonus !== 'não atingido').reduce((s, p) => s + bonusP(p), 0), lib = B.filter(p => p.bonus === 'liberado').reduce((s, p) => s + bonusP(p), 0);
    const I = ['ceo', 'coord', 'cfin', 'ctr', 'lider'].includes(PERFIL) ? indicacoes(B) : [];
    return kpis([kpi(B.length, 'projetos'), kpi(B.filter(p => p.situacao === 'em andamento').length, 'em andamento', 'info'), kpi(atr.length, 'atrás do ritmo ou vencidos', 'bad'), kpi(par.length, 'parados há mais de 7 dias', 'warn'), kpi(B.filter(p => p.situacao === 'concluído').length, 'concluídos', 'ok')])
      + (PERFIL === 'ceo' ? kpis([kpi(reais(prev), 'bonificação prevista (se todos atingirem)'), kpi(reais(lib), 'bonificação liberada', 'ok')]) : '')
      + `<p class="w">Cada projeto dura de 1 a 3 meses, com início, meio e fim. Quem participa e atinge o nível recebe a bonificação no final: advogado R$ 500, colaborador R$ 200, estagiário R$ 100. Os 17 primeiros vêm do Planejamento 2027 e ficam como "proposto" até a validação de 18/12.</p>`
      + `<datalist id="v1nomes">${Object.keys(PAP.papel).map(n => `<option value="${esc(n)}">`).join('')}</datalist>`
      + (I.length ? cd('Indicações: quem ainda não está em projeto', `${I.length}`, `<p class="w">O portal sugere um projeto do setor de cada pessoa. Indicar põe a pessoa na equipe como "indicado"; ela aceita em Meus projetos.</p><ul class="v1l">${I.map(x => `<li><b>${esc(x.n)}</b> <span class="w">· ${NOMEP[x.papel]} · ${esc(x.s)}</span> ${x.sug.length ? x.sug.map(p => `<button type="button" class="btn v1mini" data-v1indica="${esc(p.id)}" data-n="${esc(x.n)}">Indicar: ${esc(p.titulo)}</button>`).join(' ') : '<span class="w">nenhum projeto do setor; crie um abaixo</span>'}</li>`).join('')}</ul>`) : '')
      + (atr.length || par.length ? cd('Precisa de atenção', '', lista([...atr, ...par.filter(x => !atr.includes(x))], x => `<li><span class="chip ${x.R.r[0]}">${x.R.r[1]}</span> <b>${esc(x.p.titulo)}</b> <span class="w">· ${esc(x.p.responsavel)} · ${x.R.pr}% feito${x.R.tempo !== null ? ', ' + x.R.tempo + '% do prazo' : ''}${x.R.parado > 7 ? ' · parado há ' + x.R.parado + ' dias' : ''}</span></li>`)) : '')
      + cd('Novo projeto', '', `<div class="v1form"><input data-np="titulo" placeholder="Título do projeto"><input data-np="setor" placeholder="Setor"><input data-np="responsavel" placeholder="Responsável" list="v1nomes"><input data-np="participantes" placeholder="Equipe (nomes separados por vírgula)"><label class="w">Início <input data-np="inicio" type="date"></label><label class="w">Fim (1 a 3 meses) <input data-np="fim" type="date"></label><input data-np="indicador" placeholder="Nível a atingir (indicador)"><textarea data-np="etapas" rows="2" placeholder="Etapas, uma por linha"></textarea><button type="button" class="btn primary" style="width:auto" data-v1novo>Criar projeto</button><span class="w" data-v1novomsg></span></div>`)
      + se.map(s => cd(s, '', B.filter(p => p.setor === s).map(p => projHTML(p, ed)).join(''))).join('')
  };
  P.meusprojetos = async () => {
    const B = (await banco('projetos')) || [], n = eu(); await papeis(); B.forEach(p => PROJ[p.id] = p);
    const M = B.filter(p => equipeP(p).some(x => meu(x.nome, n) || meu(n, x.nome))), ind = M.filter(p => equipeP(p).some(x => (meu(x.nome, n) || meu(n, x.nome)) && x.situacao === 'indicado')), at = M.filter(p => !ind.includes(p));
    const pa = n ? papelDe(n) : 'colaborador', ganho = at.filter(p => p.bonus === 'liberado').length * (PAP.bonus[pa] || 0), prev = at.filter(p => !['pausado'].includes(p.situacao) && p.bonus !== 'não atingido' && p.bonus !== 'liberado').length * (PAP.bonus[pa] || 0);
    return seletor([...new Set([...(await nomesQ()), ...Object.keys(PAP.papel)])].sort()) + (n ? kpis([kpi(at.length, 'meus projetos'), kpi(at.filter(p => p.situacao === 'concluído').length, 'concluídos', 'ok'), kpi(at.filter(p => ['atrás do ritmo', 'prazo passou'].includes(ritmo(p).r[1])).length, 'atrás do ritmo', 'bad'), kpi(reais(prev), 'bônus em jogo (pago no fim)'), kpi(reais(ganho), 'bônus liberado', 'ok')])
      + (ind.length ? cd('Indicado para você', `${ind.length}`, ind.map(p => `<div class="dci"><b>${esc(p.titulo)}</b> <span class="w">· ${esc(p.setor)} · responsável ${esc(p.responsavel)} · nível: ${esc(p.indicador || '—')} · bônus ${reais(PAP.bonus[pa])} no fim</span><div class="gr"><button type="button" class="btn v1mini primary" data-v1aceita="${esc(p.id)}" data-r="aceito">Aceito</button><button type="button" class="btn v1mini" data-v1aceita="${esc(p.id)}" data-r="recusou">Agora não</button></div></div>`).join('')) : '')
      + cd('Meus projetos', `${at.length}`, at.length ? at.map(p => projHTML(p, true)).join('') : '<p class="empty">Você ainda não está em nenhum projeto. Fale com seu líder: cada pessoa tem um projeto indicado pelo seu perfil.</p>') : '<p class="empty">Escolha o seu nome.</p>')
  };
  document.addEventListener('change', async e => {
    const c = e.target.closest('[data-v1etapa]'); if (!c) return; const p = PROJ[c.dataset.v1etapa]; if (!p) return; const et = (p.etapas || []).map((x, i) => i === +c.dataset.i ? { ...x, ok: c.checked } : x);
    try { await salvar('projetos', { id: p.id, etapas: et, situacao: p.situacao === 'proposto' ? 'em andamento' : p.situacao, mexeu: eu() || '' }); p.etapas = et } catch (x) { c.checked = !c.checked; alert('Não salvou: ' + x.message) }
  });
  const partSalva = async (id, nome, sit) => { const p = PROJ[id]; await papeis(); const L = (p.participantes || []).filter(x => tira(x.nome) !== tira(nome)); L.push({ nome, papel: papelDe(nome), situacao: sit, quando: hojeK(), por: eu() || '' }); await salvar('projetos', { id, participantes: L }); p.participantes = L };
  document.addEventListener('click', async e => {
    const b = e.target.closest('[data-v1sit]'); if (b) { b.disabled = true; try { await salvar('projetos', { id: b.dataset.v1sit, situacao: b.dataset.s, mexeu: eu() || '' }); show(true) } catch (x) { b.textContent = 'Não salvou' } return }
    const bo = e.target.closest('[data-v1bonus]'); if (bo) { bo.disabled = true; try { await salvar('projetos', { id: bo.dataset.v1bonus, bonus: bo.dataset.b, bonus_em: hojeK() }); show(true) } catch (x) { bo.textContent = 'Não salvou' } return }
    const ix = e.target.closest('[data-v1indica]'); if (ix) { ix.disabled = true; try { await partSalva(ix.dataset.v1indica, ix.dataset.n, 'indicado'); show(true) } catch (x) { ix.textContent = 'Não salvou' } return }
    const ac = e.target.closest('[data-v1aceita]'); if (ac) { ac.disabled = true; try { await partSalva(ac.dataset.v1aceita, eu(), ac.dataset.r); show(true) } catch (x) { ac.textContent = 'Não salvou' } return }
    const pt = e.target.closest('[data-v1part]'); if (pt) { const i = pt.parentElement.querySelector('[data-pp="nome"]'), v = i.value.trim(); if (!v) return; pt.disabled = true; try { await partSalva(pt.dataset.v1part, v, 'aceito'); show(true) } catch (x) { pt.textContent = 'Não salvou' } return }
    const n = e.target.closest('[data-v1novo]'); if (!n) return; const box = n.parentElement, g = k => box.querySelector(`[data-np="${k}"]`).value.trim(), m = box.querySelector('[data-v1novomsg]');
    if (!g('titulo') || !g('responsavel')) { m.textContent = 'Preencha título e responsável.'; return }
    const ini = g('inicio') || hojeK(), fim = g('fim'); if (fim) { const dd = (Date.parse(fim) - Date.parse(ini)) / 864e5; if (dd < 20 || dd > 95) { m.textContent = 'O projeto deve durar de 1 a 3 meses.'; return } }
    n.disabled = true; await papeis();
    try { await salvar('projetos', { titulo: g('titulo'), setor: g('setor') || 'Geral', responsavel: g('responsavel'), participantes: nomesDe(g('participantes').replace(/;/g, ',')).map(x => ({ nome: x, papel: papelDe(x), situacao: 'aceito', quando: hojeK() })), inicio: ini, fim, indicador: g('indicador'), etapas: g('etapas').split('\n').map(s => s.trim()).filter(Boolean).map(t => ({ t, ok: false })), situacao: 'proposto', bonus: 'a apurar', origem: 'Criado no portal por ' + (eu() || 'sem nome') }); show(true) } catch (x) { n.disabled = false; m.textContent = 'Não salvou: ' + x.message }
  });
  P.parceiros = async () => {
    const B = (await banco('parceiros')) || []; const enc = B.filter(x => x.tipo === 'encaminhamento'), par = B.filter(x => x.tipo !== 'encaminhamento');
    return `<div class="callout"><div><b>Regra:</b> o caso só vai ao parceiro com a autorização do cliente registrada, e é acompanhado até o parceiro confirmar o atendimento.</div></div>`
      + cd('Parceiros por especialidade', '', `<ul class="v1l">${par.map(p => `<li><span class="chip ${p.situacao === 'ativo' ? 'ok' : p.situacao === 'interno' ? 'info' : 'warn'}">${esc(p.situacao)}</span> <b>${esc(p.area)}</b>: ${esc(p.nome)}<span class="w"> · ${esc(p.obs || '')}</span></li>`).join('')}</ul>
   <details class="gp"><summary><b>Cadastrar parceiro</b></summary><div class="v1form"><input data-pa="nome" placeholder="Nome"><input data-pa="area" placeholder="Especialidade"><input data-pa="contato" placeholder="Contato"><button type="button" class="btn primary" style="width:auto" data-v1par>Salvar</button></div></details>`)
      + cd('Encaminhamentos', '', `<div class="v1form"><input data-en="cliente" placeholder="Cliente"><select data-en="area">${par.map(p => `<option>${esc(p.area)}</option>`).join('')}</select><input data-en="motivo" placeholder="O que o cliente precisa"><label class="w"><input type="checkbox" data-en="autorizou"> O cliente autorizou o compartilhamento</label><button type="button" class="btn primary" style="width:auto" data-v1enc>Registrar encaminhamento</button><span class="w" data-v1encmsg></span></div>`
        + lista(enc.slice().reverse(), x => `<li><span class="chip ${x.situacao === 'atendido' ? 'ok' : x.situacao === 'recusado' ? 'bad' : 'warn'}">${esc(x.situacao)}</span> <b>${esc(x.cliente)}</b> → ${esc(x.area)}<span class="w"> · ${esc(x.motivo)} · ${br(x.criado_em)}</span> ${['enviado', 'aceito', 'atendido', 'recusado'].map(s => `<button type="button" class="btn v1mini" data-v1encsit="${esc(x.id)}" data-s="${s}">${s}</button>`).join('')}</li>`, 'Nenhum encaminhamento ainda.'))
  };
  document.addEventListener('click', async e => {
    const a = e.target.closest('[data-v1par]'), b = e.target.closest('[data-v1enc]'), c = e.target.closest('[data-v1encsit]');
    if (a) { const box = a.parentElement, g = k => box.querySelector(`[data-pa="${k}"]`).value.trim(); if (!g('nome') || !g('area')) return; a.disabled = true; try { await salvar('parceiros', { nome: g('nome'), area: g('area'), contato: g('contato'), situacao: 'ativo', obs: 'Cadastrado por ' + (eu() || 'sem nome') }); show(true) } catch (x) { a.textContent = 'Não salvou' } }
    if (b) {
      const box = b.parentElement, g = k => box.querySelector(`[data-en="${k}"]`), m = box.querySelector('[data-v1encmsg]'); if (!g('cliente').value.trim()) { m.textContent = 'Escreva o cliente.'; return } if (!g('autorizou').checked) { m.textContent = 'Sem a autorização do cliente o caso não vai ao parceiro.'; return }
      b.disabled = true; try { await salvar('parceiros', { tipo: 'encaminhamento', cliente: g('cliente').value.trim(), area: g('area').value, motivo: g('motivo').value.trim(), autorizou: true, situacao: 'enviado', pessoa: eu() }); show(true) } catch (x) { b.disabled = false; m.textContent = 'Não salvou' }
    }
    if (c) { c.disabled = true; try { await salvar('parceiros', { id: c.dataset.v1encsit, situacao: c.dataset.s }); show(true) } catch (x) { c.textContent = 'Não salvou' } }
  });
  P.ceoaval = async () => {
    if (PERFIL !== 'ceo') return '<p class="empty">Só o CEO vê esta página.</p>'; const v = await J('v1.json'); await lerDec();
    const D = DEC ? Object.values(DEC) : [], ab = D.filter(d => d.estado === 'enviado'), velhas = ab.filter(d => (Date.now() - Date.parse(d.quando)) / 864e5 > 3), del = D.filter(d => d.id.startsWith('del:'));
    const L = await linhasQ(), ceo = L.filter(x => x.k === 'ceo'), cv = ceo.filter(x => x.d !== null && x.d < 0);
    return kpis([kpi(ab.length, 'decisões suas esperando o Claude', ab.length ? 'warn' : ''), kpi(velhas.length, 'paradas há mais de 3 dias', velhas.length ? 'bad' : ''), kpi(del.length, 'delegações feitas pelo portal'), kpi(`${cv.length}/${ceo.length}`, 'cards do seu quadro vencidos', cv.length ? 'bad' : '')])
      + cd('O que ficou sem encaminhamento', 'decisões e cards', lista(velhas.concat(cv.slice(0, 20).map(x => ({ titulo: x.l[2] + ' · ' + x.l[1], texto: x.l[6], quando: '' }))), d => `<li><b>${esc(d.titulo || d.id)}</b><br>${esc(d.texto || d.opcao || '')}<span class="w">${d.quando ? ' · ' + br(d.quando) : ''}</span></li>`, 'Nada parado.'))
      + cd('Suas últimas reuniões', 'atas gravadas', lista(v.atas, a => `<li><details class="gp"><summary><b>${esc(a.nome)}</b></summary><div class="v1md">${a.html}</div></details></li>`, 'Sem atas ainda.'))
      + cd('Rotina sugerida', 'adaptável às noites de trabalho', `<ul class="v1l"><li><b>Manhã:</b> exercício e 15 minutos no Início do CEO (o que vence, dinheiro, decisões).</li><li><b>Até 10h:</b> decisões e delegações pelo portal, em áudio.</li><li><b>Tarde:</b> reuniões com pauta pronta; resultado registrado na hora.</li><li><b>Noite:</b> estudo e um curso da sua lista (Biblioteca), com aplicação no dia seguinte.</li><li><b>Sexta:</b> weekly com o placar da semana.</li></ul><p class="w">A leitura de clareza, delegação e acompanhamento nas suas reuniões sai das atas; quando houver 4 semanas de atas, a análise entra aqui.</p>`)
  };
  const pecasDe = async n => { const v = await J('v1.json'); return v.esteira.filter(x => x.pessoa && meu(x.pessoa, n)) };
  P.minhaspecas = async () => {
    const n = eu(), v = await J('v1.json'), nomes = [...new Set([...(await nomesQ())])]; const M = n ? await pecasDe(n) : []; const ord = ['correcao', 'elaborada', 'parecer', 'revisada', 'conferencia', 'protocolar', 'protocolado'];
    return seletor(nomes) + (!n ? '<p class="empty">Escolha o seu nome.</p>' : kpis(ord.map(e => kpi(M.filter(x => x.etapa === e).length, (ETAPA[e] || [0, e])[1], e === 'correcao' && M.some(x => x.etapa === 'correcao') ? 'bad' : '')))
      + `<p class="w">Esteira das suas peças nos últimos 120 dias, lida das pastas (${br(v.gerado_em)}). Para revisar, use a <a href="#esteira">Esteira de peças</a>: Abrir no Word, corrija, salve (Cmd+S) e aperte Salvar revisão. O estagiário salva <b>_rev</b>; advogado, líder ou coordenador salva <b>_rev2</b>. Não mova nada: às 23h o Guardião leva o <b>_rev</b> para a conferência e o <b>_rev2</b> para Para_protocolar.</p>`
      + ord.map(e => { const X = M.filter(x => x.etapa === e); return X.length ? `<details class="gp"${e === 'correcao' || e === 'elaborada' ? ' open' : ''}><summary>${chipE(e)} <span class="chip neutral">${X.length}</span></summary>${lista(X.slice(0, 80), x => `<li><b>${esc(x.nome)}</b><span class="w"> · ${esc(x.setor)} · ${br(x.quando)}</span> ${abrirPeca(x)}${tribHTML(x)}</li>`)}</details>` : '' }).join(''))
  };
  P.minhascorrecoes = async () => {
    const n = eu(), nomes = await nomesQ(); const M = n ? (await pecasDe(n)).filter(x => x.etapa === 'correcao' || x.etapa === 'parecer') : [];
    return seletor(nomes) + (!n ? '<p class="empty">Escolha o seu nome.</p>' : cd('O que voltou para corrigir', `${M.filter(x => x.etapa === 'correcao').length}`, lista(M.filter(x => x.etapa === 'correcao'), x => `<li><b>${esc(x.nome)}</b><span class="w"> · ${br(x.quando)}</span> ${abrirPeca(x)}</li>`, 'Nada devolvido para você.'))
      + cd('Pareceres de revisão das suas peças', 'leia antes de corrigir', lista(M.filter(x => x.etapa === 'parecer').slice(0, 40), x => `<li><b>${esc(x.nome)}</b><span class="w"> · ${br(x.quando)}</span> ${abrirPeca(x)}</li>`, 'Nenhum parecer.'))
      + cd('Como corrigir', '', `<ol class="v1l"><li>Abra a peça e o parecer.</li><li>Na <a href="#esteira">Esteira de peças</a>, aba DEV, aperte <b>Abrir no Word</b>: o portal cria a cópia <b>_dev_rev</b>.</li><li>Corrija, salve no Word (Cmd+S) e aperte <b>Salvar revisão</b>.</li><li>Clique em <b>Check-in</b> (botão vermelho) e diga o que corrigiu.</li><li>Não mova nada: às 23h a peça volta sozinha à conferência; quando o revisor salva o <b>_rev2</b>, ela vai sozinha para Para_protocolar.</li></ol>`))
  };
  P.meudesempenho = async () => {
    const n = eu(), nomes = await nomesQ(); if (!n) return seletor(nomes) + '<p class="empty">Escolha o seu nome.</p>';
    const L = (await linhasQ()).filter(x => meu(x.l[5], n)), M = await pecasDe(n), d7 = Date.now() - 7 * 864e5, d30 = Date.now() - 30 * 864e5, em = (x, t) => Date.parse(x.quando) > t;
    const venc = L.filter(x => x.d !== null && x.d < 0), corr = M.filter(x => x.etapa === 'correcao').length, feitas = M.filter(x => x.etapa !== 'parecer');
    const CI = ((await banco('checkins')) || []).filter(c => meu(c.pessoa, n));
    return seletor(nomes) + kpis([kpi(L.length, 'tarefas abertas no Juridiq'), kpi(venc.length, 'vencidas', venc.length ? 'bad' : 'ok'), kpi(feitas.filter(x => em(x, d7)).length, 'peças mexidas em 7 dias'), kpi(feitas.filter(x => em(x, d30)).length, 'peças em 30 dias'), kpi(M.filter(x => x.etapa === 'protocolado').length, 'protocoladas (120 d)', 'ok'), kpi(corr, 'devolvidas para correção', corr ? 'warn' : ''), kpi(CI.length, 'check-ins feitos')])
      + cd('Minhas tarefas vencidas', 'resolver ou pedir nova data', lista(venc.sort((a, b) => a.d - b.d).slice(0, 40), linhaCard, 'Nenhuma vencida. Parabéns.'))
      + `<p class="w">A pontuação das tarefas e o ranking entram quando o CEO aprovar os pesos (plano da Dra. Bárbara Campolina). Nada aqui é nota.</p>`
  };
  const REGUA = [['Procedimentos e técnica', 'Segue o POP, peça sem retrabalho'], ['Entrega', 'Entrega no prazo e com qualidade'], ['Atitude de dono', 'Resolve sem esperar ser cobrado'], ['Franqueza', 'Diz o problema cedo'], ['Clareza', 'Comunica de forma curta e clara'], ['Liderança', 'Ajuda o time a entregar']];
  P.meudesenv = async () => {
    let C = null; try { C = await J('cursos.json') } catch (x) { } const T = C ? C.tabela : { linhas: [], colunas: [] };
    return cd('Régua de comportamento e técnica', 'sugestão, ainda não aplicada', `<ul class="v1l">${REGUA.map(r => `<li><b>${r[0]}:</b> ${r[1]}</li>`).join('')}</ul><p class="w">Feedback contínuo: o que continuar, o que parar e o que começar. A régua só vale depois da decisão do CEO.</p>`)
      + cd('Cursos disponíveis no escritório', `${T.linhas.length}`, `<p class="w">Peça o acesso ao Lucas; as senhas ficam no gerenciador do escritório, nunca aqui.</p>${(C ? C.resumo : []).map(r => `<span class="chip neutral">${esc(r[0])}: ${r[1]}</span>`).join(' ')}<details class="gp"><summary><b>Ver a lista</b></summary>${lista(T.linhas.slice(0, 120), l => `<li><span class="chip info">${esc(l[0])}</span> <b>${esc(l[1])}</b><span class="w"> · ${esc(l[2])}</span></li>`)}</details>`)
      + cd('Meu plano de desenvolvimento', '', `<p>Escreva ou grave em áudio o que quer desenvolver neste trimestre. Use o botão <b>Check-in</b> e escolha "Meu desenvolvimento".</p>`)
  };
  P.aprendizado = async () => {
    const v = await J('v1.json'), A = v.aprendizado || { historico: '', relatorios: [], licoes: [] }; const tot = A.licoes.reduce((s, x) => s + x.n, 0);
    return kpis([kpi(tot, 'lições gravadas nas skills'), kpi(A.licoes.length, 'skills que já aprenderam'), kpi(A.relatorios.length, 'relatórios de aprendizado')])
      + `<p class="w">Como funciona: a IA faz a peça; a equipe corrige e salva com _rev; toda sexta a rotina "Aprender com a revisão" compara as duas versões, acha o que mudou e grava a regra na skill da peça. Desde 14/12/2026, por decisão do CEO, a regra entra sozinha (sem esperar o "sim"), salvo quando contraria uma decisão do CEO. As regras gerais também vão para a memória do Claude.</p>`
      + cd('O que cada skill aprendeu', 'últimas lições', A.licoes.sort((a, b) => b.n - a.n).map(x => `<details class="gp"><summary><b>${esc(x.skill)}</b> <span class="chip info">${x.n} lições</span></summary><ul class="v1l">${x.ultimas.slice().reverse().map(l => `<li>${esc(l)}</li>`).join('')}</ul></details>`).join('') || '<p class="empty">Nenhuma lição ainda.</p>')
      + cd('Histórico das rodadas', '', `<div class="md">${A.historico || '<p class="empty">Sem histórico.</p>'}</div>`)
      + cd('Relatórios de aprendizado', '', A.relatorios.map(r => `<details class="gp"><summary><b>${esc(br(r.data))}</b> · ${esc(r.nome)}</summary><div class="md">${r.html}</div></details>`).join('') || '<p class="empty">Nenhum relatório.</p>')
  };
  window.V1IDS = Object.keys(P); for (const k of Object.keys(P)) { delete NOVAS[k]; V[k] = P[k] }

  /* ---------- check-in e relato de problema (texto ou áudio) ---------- */
  const MOD = document.createElement('div'); MOD.id = 'v1modal'; MOD.hidden = true; document.body.appendChild(MOD);
  let REC = null;
  const abrirModal = tipo => {
    const c = tipo === 'checkin'; MOD.hidden = false; MOD.innerHTML = `<div class="v1box" role="dialog" aria-modal="true"><button type="button" class="v1x" data-v1fecha aria-label="Fechar">×</button>
 <h2>${c ? 'Check-in do dia' : 'Relatar problema da automação'}</h2><p class="w">${c ? 'Responda em áudio ou por escrito. Vai para a reunião do dia (Scrum) e o Claude transforma em resumo e tarefa.' : 'Diga o que deu errado, onde e o que esperava. O Claude corrige a automação e responde aqui.'}</p>
 <label>Seu nome <input data-m="pessoa" value="${esc(eu())}"></label>
 ${c ? `<label>Tipo <select data-m="tipo"><option>Daily (fiz, vou fazer, me trava)</option><option>Correção de peça</option><option>Meu desenvolvimento</option><option>Reunião de setor</option></select></label>
 <label>1. O que fiz desde a última reunião<textarea data-m="fiz" rows="2"></textarea></label><label>2. O que vou fazer hoje<textarea data-m="vou" rows="2"></textarea></label><label>3. O que me trava<textarea data-m="trava" rows="2"></textarea></label>
 <label>Como você está hoje <select data-m="humor"><option value="">—</option><option>Bem</option><option>Normal</option><option>Sobrecarregado</option><option>Precisando de ajuda</option></select></label>`
        : `<label>Onde aconteceu <select data-m="onde"><option>Card no Juridiq</option><option>Peça feita pela IA</option><option>Rotina do Claude</option><option>Portal</option><option>Mensagem ao cliente (JuriChat)</option><option>Cliente crítico</option><option>Outro</option></select></label>
 <label>Gravidade <select data-m="gravidade"><option>média</option><option>alta</option><option>baixa</option></select></label><label>O que aconteceu (processo, card, arquivo)<textarea data-m="texto" rows="4"></textarea></label>`}
 <div class="gr"><button type="button" class="btn" data-v1gravar>🎙 Gravar áudio</button><button type="button" class="btn primary" data-v1enviar="${tipo}">Enviar</button></div><p class="w" data-v1msg role="status"></p></div>`; MOD.querySelector('[data-m="pessoa"]').focus()
  };
  const fecha = () => { if (REC && REC.state === 'recording') REC.stop(); MOD.hidden = true };
  MOD.addEventListener('click', async e => {
    if (e.target === MOD || e.target.closest('[data-v1fecha]')) return fecha();
    const m = MOD.querySelector('[data-v1msg]'), g = k => { const x = MOD.querySelector(`[data-m="${k}"]`); return x ? x.value.trim() : '' };
    if (e.target.closest('[data-v1gravar]')) {
      const b = e.target.closest('[data-v1gravar]');
      if (REC && REC.state === 'recording') { REC.stop(); b.textContent = '🎙 Gravar de novo'; return }
      try { const st = await navigator.mediaDevices.getUserMedia({ audio: true }); const ch = []; REC = new MediaRecorder(st); REC.ondataavailable = x => ch.push(x.data); REC.onstop = () => { st.getTracks().forEach(t => t.stop()); REC.blob = new Blob(ch, { type: REC.mimeType }); m.textContent = `Áudio de ${Math.round((Date.now() - REC.t0) / 1000)} s pronto. Clique em Enviar.` }; REC.t0 = Date.now(); REC.start(); b.textContent = '⏹ Parar'; m.textContent = 'Gravando…' }
      catch (x) { m.textContent = 'Microfone bloqueado. Use o Chrome e permita o microfone, ou escreva.' } return
    }
    const env = e.target.closest('[data-v1enviar]'); if (!env) return; const tipo = env.dataset.v1enviar, pe = g('pessoa');
    if (!pe) { m.textContent = 'Escreva o seu nome.'; return }
    const blob = REC && REC.state !== 'recording' ? REC.blob : null; const temTexto = tipo === 'checkin' ? (g('fiz') || g('vou') || g('trava')) : g('texto');
    if (!blob && !temTexto) { m.textContent = 'Grave um áudio ou escreva.'; return }
    env.disabled = true; m.textContent = 'Enviando…';
    try {
      let arq = ''; if (blob) { const ext = /mp4|m4a/.test(blob.type) ? 'm4a' : 'webm'; const r = await fetch(`audio?tipo=${tipo}&pessoa=${encodeURIComponent(pe)}&ext=${ext}`, { method: 'POST', body: blob }); const j = await r.json(); if (!r.ok) throw Error(j.erro); arq = j.arquivo }
      const o = tipo === 'checkin' ? { pessoa: pe, tipo: g('tipo'), fiz: g('fiz'), vou: g('vou'), trava: g('trava'), humor: g('humor'), audio: arq, data: hojeK(), perfil: PERFIL } : { pessoa: pe, onde: g('onde'), gravidade: g('gravidade'), texto: g('texto'), audio: arq, situacao: 'aberto', perfil: PERFIL, pagina: location.hash };
      await salvar(tipo === 'checkin' ? 'checkins' : 'problemas', o); LS('pessoa', pe); REC = null;
      MOD.querySelector('.v1box').innerHTML = `<h2>Recebido ✓</h2><p>${tipo === 'checkin' ? 'Seu check-in entra na reunião do dia. O áudio é transcrito pela rotina do Scrum.' : 'O problema entrou na fila do Claude. A rotina de saúde das automações corrige e responde.'}</p><button type="button" class="btn primary" data-v1fecha>Fechar</button>`; if (/pauta|inicio|meudia|coord/.test(location.hash)) show(true)
    }
    catch (x) { env.disabled = false; m.textContent = 'Não enviou: ' + x.message }
  });
  document.addEventListener('keydown', e => { if (e.key === 'Escape' && !MOD.hidden) fecha() });

  /* ---------- check-ins do dia (Reunião, Meu Dia, Coordenação) ---------- */
  const checkinsHoje = async () => {
    const B = (await banco('checkins')) || []; const H = B.filter(c => c.data === hojeK());
    return cd('Check-ins de hoje', `${H.length} pessoa(s)`, `<div class="gr" style="margin-bottom:8px"><button type="button" class="btn primary" style="width:auto" data-v1abre="checkin">🎙 Fazer meu check-in</button></div>` + lista(H.slice().reverse(), c => `<li><b>${esc(c.pessoa)}</b>${c.humor ? ` <span class="chip ${/ajuda|Sobrecarr/.test(c.humor) ? 'bad' : 'neutral'}">${esc(c.humor)}</span>` : ''}${c.audio ? ' <span class="chip info">áudio</span>' : ''}<span class="w"> · ${esc(c.tipo || '')} · ${br(c.criado_em)}</span>${c.fiz ? `<br><b>Fiz:</b> ${esc(c.fiz)}` : ''}${c.vou ? `<br><b>Vou fazer:</b> ${esc(c.vou)}` : ''}${c.trava ? `<br><b style="color:var(--bad)">Me trava:</b> ${esc(c.trava)}` : ''}</li>`, 'Ninguém fez check-in hoje ainda.'))
  };
  for (const k of ['pauta', 'meudia', 'inicio']) { const o = k === 'inicio' ? null : V[k]; if (o) V[k] = async (...a) => { const r = await o(...a); return (await checkinsHoje()) + r } }
  const oAut = V.automacoes; if (oAut) V.automacoes = async () => cd('Problemas relatados pela equipe', 'botão Relatar problema', await relatos()) + (await oAut());
  const oCoord = V.coord; V.coord = async () => (await checkinsHoje()) + (await oCoord());

  /* ---------- busca rápida (Ctrl+K) ---------- */
  const PAL = document.createElement('div'); PAL.id = 'v1pal'; PAL.hidden = true; PAL.innerHTML = `<div class="v1pbox"><input placeholder="Buscar página, processo, cliente ou pessoa…" aria-label="Busca rápida"><ul></ul><p class="w">Enter abre · Esc fecha · Ctrl+K em qualquer tela</p></div>`; document.body.appendChild(PAL);
  let IDX = null, SEL = 0;
  const indice = async () => {
    if (IDX) return IDX; const pg = MODS.filter(m => m.t).map(m => ({ t: m.t, s: m.e || 'Página', h: '#' + m.id, k: 'Página' })); let pr = [];
    try { pr = (await linhasQ()).map(x => ({ t: x.l[2], s: `${x.l[1]} · ${x.k} · ${x.l[5] || ''}`, h: '#dset-' + x.k, k: 'Processo', q: x.l[1] })) } catch (x) { }
    let pc = []; try { pc = (await J('v1.json')).esteira.filter(x => x.etapa !== 'protocolado').slice(0, 600).map(x => ({ t: x.nome, s: `Peça · ${(ETAPA[x.etapa] || [0, x.etapa])[1]} · ${x.pessoa}`, h: '#minhaspecas', k: 'Peça', rel: x.rel })) } catch (x) { }
    const vis = new Set(); pr = pr.filter(x => { const k = x.q + '|' + x.s; if (vis.has(k)) return false; vis.add(k); return true });
    IDX = [...pg, ...pr, ...pc]; return IDX
  };
  const pinta = async () => {
    const q = tira($('input', PAL).value), L = (await indice()).filter(x => !q || tira(x.t + ' ' + x.s).includes(q)).slice(0, 30); SEL = Math.min(SEL, Math.max(L.length - 1, 0));
    $('ul', PAL).innerHTML = L.map((x, i) => `<li class="${i === SEL ? 'on' : ''}" data-h="${esc(x.h)}"${x.rel ? ` data-rel="${esc(x.rel)}"` : ''}><span class="chip ${x.k === 'Página' ? 'info' : x.k === 'Peça' ? 'warn' : 'neutral'}">${x.k}</span> <b>${esc(x.t)}</b><br><span class="w">${esc(x.s)}</span></li>`).join('') || '<li class="w">Nada encontrado.</li>'
  };
  const vai = li => { if (!li || !li.dataset.h) return; PAL.hidden = true; if (li.dataset.rel) { fetch('abrir?c=' + encodeURIComponent(li.dataset.rel), { method: 'POST' }) } location.hash = li.dataset.h };
  document.addEventListener('keydown', e => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); PAL.hidden = false; const i = $('input', PAL); i.value = ''; SEL = 0; i.focus(); pinta(); return }
    if (PAL.hidden) return; if (e.key === 'Escape') PAL.hidden = true; else if (e.key === 'ArrowDown') { SEL++; pinta(); e.preventDefault() } else if (e.key === 'ArrowUp') { SEL = Math.max(0, SEL - 1); pinta(); e.preventDefault() } else if (e.key === 'Enter') vai($('li.on', PAL))
  });
  PAL.addEventListener('input', () => { SEL = 0; pinta() }); window.addEventListener('hashchange', () => { PAL.hidden = true }); PAL.addEventListener('click', e => { if (e.target === PAL) { PAL.hidden = true; return } vai(e.target.closest('li[data-h]')) });

  /* ---------- barra de ações fixa ---------- */
  const BAR = document.createElement('div'); BAR.id = 'v1bar'; BAR.innerHTML = `<button type="button" data-v1k title="Busca rápida (Ctrl+K)">🔎 Buscar <kbd>Ctrl K</kbd></button><button type="button" class="pri" data-v1abre="checkin">🎙 Check-in</button><button type="button" data-v1abre="problema">⚠ Relatar problema</button>`; document.body.appendChild(BAR);
  document.addEventListener('click', e => { const a = e.target.closest('[data-v1abre]'); if (a) { abrirModal(a.dataset.v1abre); return } if (e.target.closest('[data-v1k]')) { PAL.hidden = false; $('input', PAL).focus(); pinta() } });

  /* ---------- estilo ---------- */
  const css = document.createElement('style'); css.textContent = `
.v1ks{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin:0 0 14px}.v1k{background:var(--surface,#fff);border:1px solid var(--line,#ddd);border-radius:12px;padding:12px 14px;display:flex;flex-direction:column;gap:2px}.v1k b{font-size:26px;line-height:1.1}.v1k span{font-size:12.5px;color:var(--muted)}
.v1k.bad{border-color:var(--bad);background:var(--bad-bg)}.v1k.warn{border-color:var(--warn);background:var(--warn-bg)}.v1k.ok{border-color:var(--ok);background:var(--ok-bg)}.v1k.info{border-color:var(--info);background:var(--info-bg)}
.v1l{list-style:none;padding:0;margin:0}.v1l>li{padding:9px 0;border-bottom:1px solid var(--line,#eee);line-height:1.45}.v1l>li:last-child{border:0}ol.v1l{list-style:decimal;padding-left:20px}
.v1grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:8px}.v1set{display:flex;flex-direction:column;padding:10px;border:1px solid var(--line);border-radius:10px;text-decoration:none;color:inherit}.v1set:hover{border-color:var(--brand)}.v1r{color:var(--bad);font-weight:700}
.v1mini{width:auto!important;padding:3px 10px!important;font-size:12px!important;margin-left:4px}.v1sel{display:block;margin:0 0 12px}
.v1md{font-size:14px;overflow-x:auto}.v1md table{border-collapse:collapse;font-size:12.5px}.v1md td,.v1md th{border:1px solid var(--line);padding:4px 6px;vertical-align:top}
.v1bar{height:6px;background:var(--line,#eee);border-radius:6px;margin-top:6px;overflow:hidden}.v1bar i{display:block;height:100%;background:var(--ok)}
.v1form{display:grid;gap:8px;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));align-items:center}.v1form textarea{grid-column:1/-1}.v1form input,.v1form select,.v1form textarea{font:inherit;padding:8px;border:1px solid var(--line);border-radius:8px}
.v1selo{font-size:13px}.v1selo.velho{background:var(--bad-bg);color:var(--bad);border-color:var(--bad)}
#v1bar{position:fixed;right:18px;bottom:18px;display:flex;gap:8px;z-index:50;flex-wrap:wrap;justify-content:flex-end}#v1bar button{font:inherit;font-size:14px;font-weight:600;padding:10px 14px;border-radius:999px;border:1px solid var(--line);background:var(--surface,#fff);box-shadow:0 4px 14px rgba(0,0,0,.15);cursor:pointer}#v1bar .pri{background:var(--brand,#c00);color:#fff;border-color:var(--brand)}#v1bar kbd{font-size:10px;opacity:.6;margin-left:4px}
#v1modal,#v1pal{position:fixed;inset:0;background:rgba(0,0,0,.45);z-index:60;display:flex;align-items:flex-start;justify-content:center;padding:6vh 12px}#v1modal[hidden],#v1pal[hidden]{display:none}
.v1box,.v1pbox{background:var(--surface,#fff);color:var(--fg);border-radius:16px;padding:20px 22px;width:min(560px,100%);max-height:86vh;overflow:auto;position:relative;box-shadow:0 20px 60px rgba(0,0,0,.3)}.v1box h2{margin:0 0 6px}.v1box label{display:block;margin:10px 0 0;font-weight:600;font-size:14px}.v1box input,.v1box textarea,.v1box select{display:block;width:100%;box-sizing:border-box;font:inherit;padding:8px;margin-top:4px;border:1px solid var(--line);border-radius:8px}.v1box .gr{margin-top:14px;display:flex;gap:8px}.v1x{position:absolute;right:12px;top:8px;border:0;background:none;font-size:26px;cursor:pointer;color:var(--muted)}
.v1pbox{padding:12px}.v1pbox input{width:100%;box-sizing:border-box;font:inherit;font-size:17px;padding:12px;border:1px solid var(--line);border-radius:10px}.v1pbox ul{list-style:none;margin:8px 0;padding:0;max-height:58vh;overflow:auto}.v1pbox li{padding:8px 10px;border-radius:8px;cursor:pointer}.v1pbox li.on,.v1pbox li:hover{background:var(--info-bg)}
@media (max-width:700px){#v1bar{left:10px;right:10px;bottom:10px;justify-content:center}#v1bar button{padding:9px 11px;font-size:13px}#v1bar kbd{display:none}.v1ks{grid-template-columns:repeat(2,1fr)}}
@media print{#v1bar{display:none}}`; document.head.appendChild(css);

  show(true);
})();
