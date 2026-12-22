/* Portal MA, login (decisão do CEO de 17/12/2026). Carregado depois do v2.js.
   - O perfil vem do servidor (window.SESSAO, posto pelo servidor na página). "Ver como" só para o CEO.
   - Barra com o nome, Trocar senha e Sair.
   - Página "Acessos e senhas" (#acessos): na área do CEO, e para o Administrativo (Lucas e Andréa).
     A senha criada pela pessoa nunca aparece: o banco guarda só o hash.
   Sem servidor (cópia estática), nada muda. */
(() => {
  const S = window.SESSAO; if (!S) return;
  const $ = (s, r = document) => r.querySelector(s);
  if (!S.ceo && PERFIS[S.perfil] && PERFIL !== S.perfil) { PERFIL = S.perfil }

  /* ---------- página Acessos e senhas ---------- */
  MODS.push({ id: 'acessos', x: '_', t: 'Acessos e senhas', e: 'Quem entra no portal, senhas, bloqueios e registro' });
  window.V1IDS = [...(window.V1IDS || []), 'acessos'];
  const ITEM = ['acessos', 'Acessos e senhas'];
  if (S.acessos) for (const [k, P] of Object.entries(PERFIS)) {
    const G = P[1]; if (!Array.isArray(G)) continue;
    const ceo = G.find(g => g[0] === 'CEO'), adm = G.find(g => g[0] === 'Administrativo e Financeiro'), alvo = (k === 'ceo' && ceo) || adm || G[0];
    if (alvo[1].some(x => x[0] === 'acessos')) continue; const i = alvo[1].findIndex(x => x[0] === '@gestao'); i < 0 ? alvo[1].push(ITEM) : alvo[1].splice(i, 0, ITEM)
  }
  const ids = G => G.flatMap(x => x[2] ? ids(x[2]) : Array.isArray(x[1]) ? ids(x[1]) : [x[0]]);
  const CEOIDS = new Set(['ceo', 'pauta', 'acordos', 'receita', 'mapaexec', 'casos', 'estrategia', 'ceoaval', 'scrum', 'dash', 'pessoas', 'projetos', 'aprendizado', 'automacoes', 'feito', 'divisao', 'fontes', ...ids((PERFIS.ceo[1].find(g => g[0] === 'CEO') || ['', []])[1])]);
  const guarda = () => {
    if (S.ceo) return; const h = decodeURIComponent((location.hash || '').slice(1)); if (!h) return; const meu = new Set(ids(PERFIS[PERFIL][1]));
    if ((CEOIDS.has(h) && !meu.has(h)) || (h === 'acessos' && !S.acessos)) location.replace('#' + PERFIS[PERFIL][1][0][1][0][0])
  };
  window.addEventListener('hashchange', guarda); guarda();

  const br = t => { if (!t) return ''; const [d, h] = t.split('T'); const [a, m, dd] = d.split('-'); return `${dd}/${m}/${a}${h ? ' ' + h.slice(0, 5) : ''}` };
  let FILTRO = '';
  V.acessos = async () => {
    if (!S.acessos) return '<p class="empty">Só o CEO e o Administrativo (Lucas e Andréa) abrem esta página.</p>';
    let D; try { const r = await fetch('privado/acessos.json', { cache: 'no-store' }); if (!r.ok) throw Error((await r.json()).erro || 'HTTP ' + r.status); D = await r.json() }
    catch (x) { return card('Acessos e senhas', `<p class="err">Não consegui ler os acessos (${esc(x.message)}).</p>`) }
    const U = D.usuarios, f = FILTRO.toLowerCase(), L = U.filter(u => !f || (u.nome + ' ' + u.email + ' ' + u.perfil_nome).toLowerCase().includes(f));
    const n = (t) => U.filter(t).length;
    const pf = u => u.sem_email ? esc(u.perfil_nome) : `<select data-acpf="${esc(u.email)}" aria-label="Perfil de ${esc(u.nome)}"${u.perfil === 'ceo' && !S.ceo ? ' disabled' : ''}>${Object.entries(D.perfis).filter(([k]) => S.ceo || k !== 'ceo' || u.perfil === 'ceo').map(([k, t]) => `<option value="${k}"${k === u.perfil ? ' selected' : ''}>${esc(t)}</option>`).join('')}</select>`;
    const sit = u => u.sem_email ? '<span class="chip neutral">sem e-mail de cadastro</span>' : u.bloqueado ? '<span class="chip bad">bloqueado</span>' : `<span class="chip ok">ativo</span>${u.erros ? ` <span class="chip warn">${u.erros} erro(s)</span>` : ''}`;
    const sen = u => u.sem_email ? '' : u.trocou ? '<span class="chip ok">já trocou</span>' : u.tem_nascimento ? '<span class="chip warn">usa o nascimento</span>' : '<span class="chip bad">sem nascimento</span>';
    const bt = u => {
      if (u.sem_email) return '<span class="w">Cadastrar o e-mail no Juridiq</span>'; if (u.perfil === 'ceo' && !S.ceo) return '<span class="w">Só o CEO altera</span>';
      const e = esc(u.email), eu = u.email === S.email; return `<div class="acbt"><button type="button" class="btn v1mini" data-ac="redefinir" data-em="${e}"${u.tem_nascimento ? '' : ' disabled'}>Redefinir senha</button>` +
        (u.bloqueado ? `<button type="button" class="btn v1mini" data-ac="desbloquear" data-em="${e}">Desbloquear</button>` : eu ? '' : `<button type="button" class="btn v1mini" data-ac="bloquear" data-em="${e}">Bloquear</button>`) + '</div>'
    };
    const linhas = L.map(u => `<tr${u.bloqueado ? ' class="acblq"' : ''}><td><b>${esc(u.nome)}</b>${u.funcao ? `<div class="w">${esc(u.funcao)}</div>` : ''}${u.conferir ? `<div class="acconf">Conferir: ${esc(u.conferir)}</div>` : ''}</td><td>${esc(u.email) || '—'}</td><td>${pf(u)}</td><td>${esc(br(u.ultimo_acesso)) || '<span class="w">nunca entrou</span>'}</td><td>${sen(u)}</td><td>${sit(u)}</td><td>${bt(u)}</td></tr>`).join('');
    const R = D.registro.slice(0, 150).map(r => `<tr><td>${esc(br(r.quando))}</td><td>${esc(r.quem)}</td><td>${esc(r.acao)}</td><td>${esc(r.alvo)}</td><td>${esc(r.detalhe)}</td></tr>`).join('');
    return `<p class="w">Área do CEO. A senha que a pessoa cria nunca aparece aqui: o portal guarda só uma conferência (hash). Redefinir volta a senha para a data de nascimento e obriga a criar outra. Depois de 5 senhas erradas, o acesso bloqueia sozinho.</p>
  <div class="v2kps"><div class="v2kp"><b>${n(u => !u.sem_email)}</b><span>com acesso</span></div><div class="v2kp"><b>${n(u => u.trocou)}</b><span>já trocaram a senha</span></div><div class="v2kp${n(u => u.bloqueado) ? ' bad' : ''}"><b>${n(u => u.bloqueado)}</b><span>bloqueados</span></div><div class="v2kp"><b>${n(u => u.conferir)}</b><span>perfil a conferir</span></div><div class="v2kp"><b>${n(u => u.sem_email)}</b><span>sem e-mail de cadastro</span></div></div>
  <p class="acmsg" role="status"></p>
  ${card('Quem tem acesso', `<div class="v2f"><input type="search" data-acq placeholder="Buscar nome, e-mail ou perfil" value="${esc(FILTRO)}"></div><div class="actb"><table><thead><tr><th>Pessoa</th><th>E-mail</th><th>Perfil</th><th>Último acesso</th><th>Senha</th><th>Situação</th><th></th></tr></thead><tbody>${linhas}</tbody></table></div>`, `${L.length} pessoa(s)`)}
  <div style="margin-top:14px">${card('Registro: quem fez o quê e quando', R ? `<div class="actb"><table><thead><tr><th>Quando</th><th>Quem</th><th>O quê</th><th>De quem</th><th>Detalhe</th></tr></thead><tbody>${R}</tbody></table></div>` : '<p class="empty">Nada registrado ainda.</p>', 'últimos 150')}</div>`
  };
  const aviso = (t, tom) => { const m = $('.acmsg'); if (m) { m.className = 'acmsg ' + (tom || ''); m.textContent = t } };
  const acao = async (ac, email, perfil) => {
    try {
      const r = await fetch('acessos/' + ac, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ email, perfil }) }); const j = await r.json();
      if (!r.ok) throw Error(j.erro || 'HTTP ' + r.status); await show(true); aviso(j.msg, 'ok')
    } catch (x) { aviso(x.message, 'bad') }
  };
  const FR = { redefinir: 'Voltar a senha de %s para a data de nascimento? A pessoa vai criar outra no próximo acesso.', bloquear: 'Bloquear o acesso de %s?', desbloquear: 'Desbloquear o acesso de %s?' };
  document.addEventListener('click', e => {
    const b = e.target.closest('[data-ac]'); if (!b) return; const tr = b.closest('tr'), nm = tr ? tr.querySelector('b').textContent : '';
    if (confirm(FR[b.dataset.ac].replace('%s', nm))) { b.disabled = true; acao(b.dataset.ac, b.dataset.em) }
  });
  document.addEventListener('change', e => {
    const s = e.target.closest('[data-acpf]'); if (!s) return; const nm = s.closest('tr').querySelector('b').textContent;
    if (confirm(`Trocar o perfil de ${nm} para "${s.selectedOptions[0].textContent}"?`)) acao('perfil', s.dataset.acpf, s.value); else show(true)
  });
  let tq; document.addEventListener('input', e => { if (!e.target.matches('[data-acq]')) return; clearTimeout(tq); tq = setTimeout(async () => { FILTRO = e.target.value; await show(true); const i = $('[data-acq]'); if (i) { i.focus(); i.setSelectionRange(i.value.length, i.value.length) } }, 400) });

  /* ---------- barra da pessoa: nome, Trocar senha, Sair ---------- */
  const bar = document.createElement('div'); bar.id = 'lgbar';
  bar.innerHTML = `<div class="lgn">${esc((w => w.length > 1 ? w[0] + ' ' + w[w.length - 1] : w[0])(S.nome.split(' ')))}</div><div class="lgp">${esc(S.perfil_nome)}</div><div class="lgb"><a href="/entrar?trocar=1">Trocar senha</a><button type="button" data-sair>Sair</button></div>`;
  nav.parentNode.insertBefore(bar, nav);
  bar.addEventListener('click', async e => { if (!e.target.closest('[data-sair]')) return; try { await fetch('sair', { method: 'POST' }) } catch (x) { } location.replace('/entrar') });

  const css = document.createElement('style'); css.textContent = `
${S.ceo ? '' : 'nav .vercomo{display:none!important}'}
#lgbar{padding:10px 12px;margin:0 0 6px;border-bottom:1px solid rgba(255,255,255,.12);color:var(--side-fg,#eee);font-size:13px}#lgbar .lgn{font-weight:700}#lgbar .lgp{color:var(--side-muted,#aaa);font-size:12.5px}
#lgbar .lgb{display:flex;gap:10px;align-items:center;margin-top:6px}#lgbar a,#lgbar button{all:unset;cursor:pointer;color:var(--side-fg,#eee);text-decoration:underline;font-size:12.5px}#lgbar a:focus-visible,#lgbar button:focus-visible{outline:2px solid var(--brand)}
.actb{overflow-x:auto}.actb table{width:100%;border-collapse:collapse;font-size:13.5px}.actb th,.actb td{text-align:left;padding:7px 8px;border-bottom:1px solid var(--line);vertical-align:top}.actb th{font-size:12.5px;color:var(--muted)}
.actb select{font:inherit;font-size:13px;padding:4px;border:1px solid var(--line);border-radius:6px;max-width:220px}.acbt{display:flex;flex-wrap:wrap;gap:4px}.acbt .btn{margin-left:0!important}
.acconf{color:var(--warn,#a15c00);font-size:12.5px;font-weight:600}tr.acblq td{background:var(--bad-bg,#fdecec)}.acmsg{font-weight:600}.acmsg.ok{color:var(--ok)}.acmsg.bad{color:var(--bad)}`; document.head.appendChild(css);

  if (window.V2menu) V2menu();
  if ((location.hash || '') === '#acessos') show(true);
})();
