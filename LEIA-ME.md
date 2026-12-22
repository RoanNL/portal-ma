# Intranet da Plataforma MA: como atualizar

Criado em 27/11/2026, a pedido do Dr. Maximiliano: "todos esses relatórios, estudos, relatórios de tese, os passo a passo, tudo você integre no portal" e "cada um que for solicitando aqui um relatório, você já encaixa lá", com o manual do portal numa seção própria.

## Onde está o portal
- Artifact "Plataforma MA": https://claude.ai/artifact/ERftG2ksr9WpXzEtapFx4q (compartilhado como "qualquer pessoa com o link"; restringir no menu Compartilhar do próprio artifact, se o CEO quiser).
- Seções novas da v0.2: Estratégias da Frente Sindical (`#frente`, cada documento em `#doc-<id>`) e Manual do portal (`#manual`). O Início mostra as novidades da Frente Sindical.

## Pastas
- `fonte/index.html`: a página do portal (editar aqui). `fonte/index-v0-24-11-2026.html` é o protótipo original, guardado.
- `fonte/frente-sindical.json`: catálogo da seção (um registro por documento, com caminhos relativos a `Meu Drive/ESCRITORIO MAXIMILIANO ATAIDE`).
- `../05 - Manual da Plataforma MA (AAAA-MM-DD).md`: o manual (o script usa a versão mais recente pelo nome).
- `ferramentas/montar.py`: converte relatórios (.md) em páginas, abas das planilhas (.xlsx) em tabelas com busca, copia imagens e gera `publicar/`.
- `publicar/`: o que vai para o artifact (gerado pelo script; não editar à mão).

## Encaixar um relatório novo da frente sindical (padrão desde 27/11/2026)
1. Gravar os arquivos do estudo no Drive, como sempre (pasta da entidade em `07_COMERCIAL/Prospeccao_sindical/<ENTIDADE>/` ou `05_GESTAO/Planejamento_estrategico/`), com o .md ao lado do .docx.
2. Acrescentar o registro em `fonte/frente-sindical.json`: `id` (ASCII, minúsculas, hífens, com a data), `categoria` (`entidades`, `metodo` ou `estrutura`), `titulo`, `entidade`, `publico`, `esfera`, `data` (AAAA-MM-DD), `status`, `parceria`, `resumo` (uma frase), `destaques` (3 a 5), `proximos` (quando e ação), `textos` (rótulo e .md), `planilhas` (rótulo e .xlsx), `imagens` (opcional) e `arquivos` (originais para a aba Arquivos). Relatório que substitui outro: atualizar o registro existente, sem apagar o arquivo antigo do Drive.
3. Rodar: `uv run --with markdown --with openpyxl python ferramentas/montar.py` (nesta pasta). Conferir no resultado: `faltando` vazio e `alertas` vazio (o script procura CPF; nomes de substituídos nunca entram).
4. Publicar o artifact acima: Artifact `publish` com `url` do portal, `file_path` = `publicar/index.html`, `root` = `publicar` e `files` = todos os arquivos de `publicar/` (a lista sai no resultado do script). Se a publicação disser que há versão mais nova, ler o artifact, incorporar a mudança em `fonte/index.html` e publicar de novo.
5. Atualizar o manual quando um módulo mudar (novo arquivo `05 - Manual da Plataforma MA (data).md` e item no histórico de versões).

## Regras
- Conteúdo interno: estratégia, riscos e [CONFERIR]. Nada de CPF ou nome de substituído. Colunas de texto livre de processos (trecho do objeto, partes) ficam fora das tabelas; polo passivo de pessoa física aparece como "(nome omitido)".
- O portal não baixa arquivos (o sandbox bloqueia downloads): a aba Arquivos mostra o caminho no Drive com botão de copiar.
- Testar localmente antes de publicar exige uma cópia com `<meta charset>` e `<meta viewport>`, que o artifact acrescenta sozinho ao publicar; não publicar essa cópia.

## v0.4 (04/12/2026): Reunião do dia
- `fonte/painel.json`: dados do painel Ontem e Hoje por setor. O Scrum diário regrava (passo 3c da mataide-scrum). Formato: `placar`, `setores[]` com `ontem` e `hoje` (`chips`, `itens` com `t`, `d`, `quem`, `nivel`, `status`; `pessoas` com `nome`, `fez`, `falta`), `etapas` e `detalhe`.
- Publicar só o painel: ferramenta de artifacts `publish_files` com o slug `6cb89db4-c695-461d-805b-67e5bbe6619a`, arquivo `painel.json`, `shared_live` conforme o `read` atual. Antes, `get_artifact` para a versão.
- Página anterior guardada em `fonte/index-v0-3-30-11-2026.html`. O artifact está público por link: no painel, processo só pelo radical e sem nome de cliente.

## v0.9 (04/12/2026)
- `fonte/apresentacao.html`: apresentação do painel para a equipe (copiada por `montar.py`).
- `ferramentas/mapa-execucoes/atualizar_mapa.py`: regrava `execucoes.json` (sem cliente, sem R$) e a planilha do dia. Dados em `dados/`.
- Rotinas: `mataide-painel-atualizacao` (8h20, 12h20, 17h20) e `mataide-execucoes-semanal` (segunda). Nenhuma publica o artifact.
- `execucoes.json` aceita o campo opcional `checklist` (tabela), preenchido pela rotina semanal.
- Backup da página anterior: `fonte/index-v0-8-04-12-2026.html`.

## Relatórios gerais (11/12/2026)
- Card no topo das páginas de setor Execuções (`execucoes`) e Sucesso do Cliente (`sindicatos`), lido de `/privado/relatorios.json`; o botão abre `/privado/relatorio/<nome>.html`. Rotas no `ferramentas/abrir/servidor.py` (cópia anterior em `.bak`).
- Os HTML ficam em `ESCRITORIO MAXIMILIANO ATAIDE/05_GESTAO/Relatorios_gerais/`, FORA de `publicar/`: têm cliente e valores e nunca vão para o artifact. Só o portal deste Mac (porta 8799) mostra; o servidor da equipe ainda não serve essas rotas.
- Execuções: `ferramentas/relatorio-execucoes/gerar.py` lê `dados/base.json` (agenda com status pendente/feito, coletivas, dinheiro, individuais, filas, parados).
- Sindicatos: a entrega deve seguir o mesmo contrato: `ferramentas/relatorio-sindicatos/gerar.py` (com instruções de atualização no cabeçalho), gravando `Relatorios_gerais/sindicatos.html` e a chave `sindicatos` em `relatorios.json` (`titulo`, `atualizado` AAAA-MM-DDTHH:MM, `pendentes`, `feitos`, `resumo` com até 4 linhas).
- Rotina `mataide-relatorios-noturnos`, seg a sex às 23h: tira da lista o que teve baixa no Juridiq ou entrou no PJe, relê depósitos e alvarás e regera os dois relatórios. Só leitura.
- Petições das coletivas para validar (11/12/2026, 20h): `peticoes` no `base.json` (copiado para `relatorios.json`) vira, na página Execuções, uma tabela com "Abrir a pasta" (POST `/abrirpasta?id=`, só pastas dentro do Meu Drive), Aprovar/Revisar (fila de decisões do CEO) e Delegar. As petições em .zip do SETOR EXECUÇÕES foram descompactadas em "PARA VALIDAR (11-12-2026)" de cada ação.

## v1.0 (14/12/2026): lançamento
- `fonte/v1.js` (carregado depois do script principal): as 14 páginas que eram "em construção", busca Ctrl+K, check-in em áudio ou texto, relato de problema e a barra de botões. `window.V1IDS` lista as páginas que ele assume.
- `ferramentas/v1/gerar_v1.py` grava `fonte/v1.json` (esteira de peças das pastas, precedentes, último relatório da Controladoria, atas e compromissos lidos do quadro.json). Rodar depois dos geradores de filas: `uv run -q --with markdown python ferramentas/v1/gerar_v1.py`; o `montar.py` copia `v1.js` e `v1.json`.
- Servidor (`ferramentas/abrir/servidor.py`, cópia anterior em `servidor (antes de 14-12-2026 v1).py.bak`): GET `/privado/banco/<nome>.json` e POST `/banco?nome=` (projetos, parceiros, compliance, checkins, problemas; grava em `05_GESTAO/Portal_MA_bancos/`, nunca apaga) e POST `/audio?tipo=checkin|problema` (grava em `_gravacoes/checkins|problemas/<data>/`).
- Rotinas ligadas: `mataide-scrum-diario` lê os check-ins; `mataide-scrum-ata-diaria` transcreve os áudios; `mataide-saude-automacoes` trata os problemas. Cópias anteriores dos SKILL.md com `.bak-20261214`.
- Página anterior: `fonte/index-v0-antes-v1-14-12-2026.html`. Manual: `05 - Manual da Plataforma MA (2026-12-14).md`.
- Falta: o `servidor_equipe.py` (porta da equipe) ainda não serve as rotas novas; entra quando o Gabriel subir o servidor da intranet.

## v2 (16/12/2026): menu em acordeão e esteira
Etapas 1 e 2 da proposta v4 (`../projeto-v2/06-proposta-final-v4.md`, seções 1, 3 e 10). Aprovação do CEO: "Sim, começar" (16/12/2026).
- **Camada nova `fonte/v2.js`**, carregada depois do `v1.js` (única mudança no `index.html`: a linha `<script src="v2.js">`). O `montar.py` copia o `v2.js` para `publicar/`.
- **Menu em acordeão por perfil** (seção 1): Meu dia · CEO (com Gestão dentro, só no perfil CEO) · Operação jurídica (Controladoria, Prazos, Execuções, Acordos, Iniciais, Audiências, Memoriais e sustentações, Esteira de peças) · Marketing · Comercial · Relacionamento e Sucesso do Cliente · Administrativo e Financeiro · Biblioteca. Toca abre, toca de novo fecha, abrir um fecha o outro; o grupo da página aberta abre sozinho. Cada perfil do "Ver como" vê só o que a tabela "Quem vê o quê" manda (estagiário: Meu dia, Esteira e Biblioteca). O número ao lado do item é só o que espera ação (por ora, a Esteira). Nenhuma página foi apagada: as que ficaram fora do menu abrem pelo link e pelo Ctrl+K. Páginas novas: `#esteira`, `#audiencias` e `#memoriais` (as duas últimas filtram os Compromissos jurídicos).
- **Esteira de peças** (seção 3): `#esteira` e bloco "Peças" no topo do Meu dia (e do roteiro do CEO e das coordenações). Lista ao vivo das 4 pastas (`Em_confeccao` = 1ª revisão, `Conferencia_do_dia` = 2ª revisão, `Devolvido_para_correcao`, `Para_protocolar`), com processo, CLIENTE x PARTE CONTRÁRIA, pessoa, versões, motivo da devolução e o fatal do card do Juridiq (D-n) quando o radical bate com o quadro.
- **Botões**: Abrir no Word (cria a cópia na mesma pasta e abre no Word; se já existe, só abre), Salvar revisão (confere que a cópia foi alterada; no `_rev2` roda a trava: vermelho, [CONFERIR], comentário do Word, menção a IA, Claude ou inteligência artificial, nome sem radical) e Devolver para correção (só advogado para cima, só na conferência; cria `_dev`, abre no Word, pede pessoa e motivo). Sufixo pelo perfil do "Ver como": estagiário `_rev`; advogado, líder, coordenador ou CEO `_rev2`; na devolvida, quem corrige `_dev_rev` e o revisor `_rev2`.
- **Servidor** (`ferramentas/abrir/servidor.py`; cópia anterior `servidor-antes-v2-16-12-2026.py`): GET `/privado/esteira.json` (`?f=1` relê na hora), GET `/privado/banco/esteira.json` e `/privado/banco/devolucoes.json`; POST `/esteira/abrir`, `/esteira/salvar`, `/esteira/devolver`. Só caminhos dentro das 4 pastas de `02_PRAZOS_E_PROTOCOLO` (sem `..`, sem caminho absoluto), só `.docx`, só 127.0.0.1 e mesma origem. Cria arquivo novo com trava de exclusividade: nunca sobrescreve, renomeia, move ou apaga. Registra quem, quando e o quê em `05_GESTAO/Portal_MA_bancos/esteira.json` (criou, salvou, bloqueou, devolveu) e `devolucoes.json` (`arquivo, pasta, pessoa, motivo, quem, quando`). Variáveis de teste: `MA_RAIZ` (raiz do Drive), `PORTA`, `GRAVTMP`, `DEC`, `ESTEIRA_SEM_WORD=1` (não abre o Word).
- **Giro das 23h** (`~/.claude/skills/mataide-guardiao-pastas/scripts/giro_revisao.py`, cópia anterior `.bak-20261216portal`, espelho em `06 - SKILLS DO ESCRITORIO/mataide-guardiao-pastas/scripts/`): `origem_de` consulta primeiro `devolucoes.json` (pessoa escolhida no portal) e só depois o log. Cópia criada pelo portal que não passou por Salvar revisão, ou que a trava barrou, não anda (fica em "nao_movidos" com o motivo).
- Backups: `fonte/index-antes-v2-16-12-2026.html`, `fonte/v1-antes-v2-16-12-2026.js`, `ferramentas/montar-antes-v2-16-12-2026.py`, `LEIA-ME-antes-v2-16-12-2026.md`.
- Testado em 16/12/2026 numa árvore de teste (servidor na porta 8811 com `MA_RAIZ`) e no navegador: menu dos 10 perfis, abrir, salvar sem alterar (recusa), salvar `_rev`, `_dev_rev` e `_rev2` limpo, trava bloqueando (vermelho, [CONFERIR], IA; nome sem radical), devolver (sem pessoa e sem motivo recusam), caminhos fora recusados, giro com `GUARDIAO_DRIVE` levando a `_dev` para a pessoa do portal.
- **Para valer neste Mac**: reiniciar o servidor da porta 8799 (fechar a janela do "Portal MA" e abrir o atalho de novo). Até lá, a Esteira mostra o aviso de que precisa do servidor novo.

**O que falta (próximas etapas da v4):**
- Cards REV1, REV2, PROT e DEV na tela (vêm do giro e do Juridiq) e "Abrir card"; prévia em PDF com timbrado; PDF do `_rev2`.
- Conferido, Devolver com motivo da Controladoria, Registrar protocolo e a fila de protocolo com os dados do tribunal (seção 3.3).
- Cadência 15, 8 e 5 dias por card (hoje mostra o fatal e o D-n do quadro).
- Login: feito em 17/12/2026 (seção abaixo).
- `_rev2` aberta e não salva, ou barrada, fica parada na pasta: quem abriu corrige e aperta Salvar revisão (ou a equipe apaga a cópia à mão; o portal não apaga).
- Textos antigos do `v1.js` em Minhas peças e Minhas correções ainda dizem "mova para Para_protocolar"; trocar pela regra nova na etapa 3 (Meu dia por nível).
- `servidor_equipe.py` (porta da equipe) não serve as rotas novas.

## Login (17/12/2026)
Decisão do CEO de 17/12/2026 (registrada em `00 - ESCRITORIO/decisoes.md`).
- **Entrada**: `/entrar`, servida pelo servidor (arquivo `ferramentas/abrir/entrar.html`, com a logo original de fundo). E-mail de cadastro (o do Juridiq). No 1º acesso, a senha é a data de nascimento (ddmmaaaa ou dd/mm/aaaa). O portal obriga a criar a senha nova (mínimo 8 caracteres, diferente do nascimento) antes de abrir qualquer página. Trocar a senha depois: link "Trocar senha" na barra (`/entrar?trocar=1`, pede a atual).
- **Banco**: `ESCRITORIO MAXIMILIANO ATAIDE/05_GESTAO/Portal_MA_bancos/usuarios.json` (permissão 600, fora de `publicar/`, nenhuma rota serve). Nascimento e senha só como hash (`hashlib.pbkdf2_hmac` sha256, sal por pessoa, 200 mil iterações). Nada de CPF. O mesmo arquivo guarda o `registro` (quem fez o quê e quando: entrou, senha errada, bloqueio automático, criou ou trocou a senha, redefinir, bloquear, desbloquear, perfil, saiu).
- **Montar ou completar o banco**: `python3 ferramentas/abrir/gerar_usuarios.py`. Lê o `equipe_juridiq_*.json` mais recente e, quando falta o nascimento, a linha "Nascimento:" do Perfil de desenvolvimento. Só acrescenta quem falta: nunca mexe em senha, bloqueio ou perfil de quem já está. Perfil de cada pessoa: tabela `PERFIL` no script (pela tabela "Quem vê o quê" da proposta v4, §1); o que ficou em dúvida sai com "Conferir" na aba. Gente nova no Juridiq: atualizar o `equipe_juridiq_*.json`, pôr a linha na tabela e rodar de novo.
- **Sessão**: cookie `ma_sessao` HttpOnly, SameSite=Strict, 12 horas, só na memória do servidor (reiniciar o servidor pede login de novo). Botão Sair na barra. 5 senhas erradas bloqueiam o acesso.
- **Servidor** (`ferramentas/abrir/servidor.py` + `acessos.py`; cópia anterior `servidor-antes-login-17-12-2026.py`): sem sessão, `/` vai para `/entrar` e tudo o mais (arquivos de `publicar/`, `/privado/...` e todos os POST, inclusive `/banco`, `/audio`, `/abrirpasta`, `/esteira/...`) responde 401. Só ficam abertos `/saude`, `/entrar`, `/entrar/logo.png` e o POST `/entrar`. Com a senha do 1º acesso ainda não trocada, só `/sessao.json` e `/trocar-senha`. Os dados do Painel do CEO (`/privado/pessoas|mapas|ceo|equipe|avaliacao|acordos|receita|perfil|encaixe|estrategia-sindical|decisoes.json`) e os POST `/decisao`, `/executar`, `/mapa`, `/recado` só para o perfil CEO. **Esteira**: nome e perfil vêm da sessão; o que a tela manda é ignorado (decide `_rev` ou `_rev2` e quem pode devolver). Rotas novas: GET `/sessao.json`, GET `/privado/acessos.json` (sem hash), POST `/entrar`, `/sair`, `/trocar-senha`, `/acessos/redefinir|bloquear|desbloquear|perfil`.
- **Página**: o servidor põe `window.SESSAO` (nome, e-mail, perfil) no `index.html` antes do script principal, e o portal abre no perfil da pessoa. Camada nova `fonte/login.js` (carregada depois do `v2.js`; o `montar.py` copia): barra com nome, Trocar senha e Sair; "Ver como" só para o CEO; quem não é CEO e tenta abrir página da área do CEO pelo link volta para o Meu dia. No `v2.js` só entrou `window.V2menu` (para redesenhar o menu). Backups: `fonte/index-antes-login-17-12-2026.html`, `fonte/v2-antes-login-17-12-2026.js`, `ferramentas/montar-antes-login-17-12-2026.py`, `LEIA-ME-antes-login-17-12-2026.md`.
- **Aba "Acessos e senhas"** (`#acessos`): no grupo CEO do menu; para Lucas e Andréa, no grupo Administrativo e Financeiro (campo `acessos` no banco). Lista nome, e-mail, perfil, último acesso, se já trocou a senha, situação (ativo, bloqueado, sem e-mail de cadastro) e "Conferir". Botões Redefinir senha (volta ao nascimento e obriga a trocar; encerra a sessão aberta), Bloquear/Desbloquear e Trocar perfil (lista). A senha da pessoa nunca aparece. Só o CEO altera o acesso do CEO e dá o perfil de CEO; ninguém bloqueia a si mesmo.
- **Teste** (17/12/2026): instância na porta 8812 com banco de teste no scratchpad (`MA_USUARIOS`, `MA_RAIZ`, `BAN`, `DEC`, `ESTEIRA_SEM_WORD=1`), por curl e no navegador embutido: 1º acesso com o nascimento (com e sem barras), troca obrigatória (curta, igual ao nascimento: recusa), perfil certo ao entrar, estagiária sem área do CEO e sem a aba (403 e volta ao Meu dia), Lucas e Andréa com a aba, redefinir, bloquear e desbloquear (sessão cai), bloqueio após 5 erros, `/privado` e POST sem sessão = 401, origem de outro site recusada, esteira com o perfil da sessão (estagiária mandando "ceo" na tela ainda salva `_rev` e não devolve). O banco real foi gerado só com os hashes do nascimento.
- **Para valer neste Mac**: reiniciar o servidor da porta 8799 (fechar a janela do "Portal MA" e abrir o atalho de novo). Depois disso, todos entram pelo login, inclusive o CEO (e-mail mataide@mataide.adv.br, 1º acesso com o nascimento).
- **Falta**: `servidor_equipe.py` (porta da equipe) não tem o login; confirmar os perfis marcados "Conferir" na aba; Carina e Nicoly sem e-mail de cadastro no Juridiq (não entram até ter).

## Final (17/12/2026)
O que entrou para a equipe usar o portal inteiro. Cópias de antes: `*.antes-final-17-12-2026` (servidor.py, index.html, v1.js, v2.js, login.js, montar.py, este LEIA-ME).

**1. Esteira de peças** (`#esteira`, `fonte/v2.js`)
- Cartões no topo por etapa: REV1 (`_rev`), REV2 (`_rev2`), DEV (devolvida), PROT (Para_protocolar). Tocar no cartão abre a etapa.
- Em cada peça: Ver, **Prévia do _rev2**, **PDF** (quando há PDF ao lado), **Abrir o .docx no Mac** (na fila PROT).
- **Conferido**: só a Controladoria (Lara, Alice), o coordenador e o CEO. Vale na conferência e em Para_protocolar, só com `_rev2`. Passa pela trava antes (texto vermelho, observação de IA): com problema, não registra e mostra o motivo. Grava em `Portal_MA_bancos/conferencias.json` (quem, quando, arquivo, hash).
- **Registrar protocolo**: na fila PROT, para advogado, líder, coordenador, CEO e Controladoria. Pede a data (hoje ou até 60 dias atrás), o nº do protocolo e uma observação. Grava em `Portal_MA_bancos/protocolos.json`. Não mexe no Juridiq: a baixa do card PROT e o comprovante continuam com a pessoa.
- **Fila de protocolo da semana** (aba PROT): peças com fatal de hoje até sexta, pela ordem do fatal; à parte, as que estão com a data do card vencida.
- **Cadência** em cada peça: REV1 D-5, REV2 D-4, Conferido D-3 e Protocolo D-2, contados do fatal do quadro em dias úteis. A etapa atrasada fica vermelha. Os cards novos seguem a regra 15/8/5 dias da proposta v4 (§3.2), mas o card do Juridiq ainda não diz o tamanho do prazo. Por isso a tela usa a cadência dos cards antigos.
- `v1.js`: os textos "mova para Para_protocolar" saíram. Agora: salve pela Esteira (Abrir no Word, depois Salvar revisão) e não mova nada. Às 23h o Guardião leva o `_rev` para a conferência e o `_rev2` para Para_protocolar.

**2. Painel de prazos** (`#painelprazos`, em Operação jurídica para CEO, coordenação, Controladoria, líderes e advogados)
- Gerador: `python3 ferramentas/prazos/gerar_painel_prazos.py`. Lê o levantamento mais novo do Juridiq em `02_PRAZOS_E_PROTOCOLO/Paineis_e_relatorios` (`Juridiq - tarefas vencidas todos os quadros - levantamento (*).csv`), o `quadro.json` e as concluídas das filas.
- Grava `05_GESTAO/Relatorios_gerais/painel-prazos.json`, que fica fora de `publicar/`. Quem serve o arquivo é `/privado/painel-prazos.json`.
- Se existir `Prazos vencidos - conferencia PJe (*).csv`, a coluna `situacao` entra em cada card.
- Seções:
  - Vencidos reais a conferir
  - Para validar (Alice)
  - Coluna de encerramento sem concluir
  - Data antes do fatal
  - Ciência sem prazo
  - Faixa de alerta: concluídos de 2 a 5 dias úteis depois da data interna
  - Próximos 10 dias úteis
- Ordem: prazo de referência, que pesa 60% o fatal e 40% a data interna, em dias úteis. Feriados ainda não entram.
- Cada card mostra o processo, as partes, o problema e o que verificar.
- Matriz de Eisenhower em 4 quadrantes, com filtro. Filtros também por busca, quadro e ordem.
- Rodar o gerador sempre que sair um levantamento novo.

**3. Comercial** (`#comercial` e topo de `#scom`): funil do Kommo, lido de `fonte/comercial-kommo.json`, que é gravado por `ferramentas/kommo/kommo_leitor.py resumo`. O `montar.py` copia o arquivo.
- Mostra os leads novos hoje e em 7 dias, os retornos atrasados e os de hoje, e cada funil com as suas etapas. Sem R$.
- O que ainda não tem fonte (contratos assinados, conversão, CAC) aparece como "sem dado", com a origem prevista.

**4. Plano 2027** (`#plano2027`): no grupo CEO do menu, no lugar da antiga Estratégia, e no menu das coordenações.
- Gerador: `python3 ferramentas/plano2027/gerar_plano2027.py`. Lê a pasta "Plano 2027 - vN" mais nova em `05_GESTAO/Planejamento_estrategico` e grava `Relatorios_gerais/plano2027.json`.
- Quem vê o quê: o CEO vê tudo, com R$ (meses, receita, cascata). Coordenação, Controladoria, Financeiro, Comercial, Marketing e líderes veem só as metas: o servidor tira qualquer texto com R$. Advogado, estagiário e colaborador recebem 403.
- Execuções: o dono é Antônio Jorge (líder), com o Matheus. É correção do CEO de 17/12; o .html da v4 ainda diz Matheus.
- Acompanhamento mensal: tarefas vencidas em Execuções vêm do painel de prazos; peças sem protocolo vêm da Esteira. O resto aparece como "sem dado: fechamento mensal do Financeiro".

**5. Servidor** (`ferramentas/abrir/servidor.py`)
- Rotas novas:
  - POST `/esteira/conferido` e `/esteira/protocolo`
  - GET `/privado/painel-prazos.json`, `/privado/plano2027.json`, `/privado/banco/protocolos.json` e `/privado/banco/conferencias.json`
- `window.SESSAO` ganhou `controladoria`, `prazos` e `plano`.
- Em `/privado/relatorios.json`, só o CEO e o Financeiro recebem as linhas com R$. Os demais recebem o relatório sem elas.
- Tudo segue com login: sem sessão, 401; perfil sem direito, 403; caminho fora das 4 pastas da esteira, recusado.

**6. `servidor_equipe.py` (porta 8801/8802): fica sem uso, é redundante.** Era o painel por pessoa, publicado pelo túnel Cloudflare Access, sem login próprio. O `servidor.py` faz isso hoje com login individual, perfil por pessoa e esteira com o nome da sessão. A regra é portal só em 127.0.0.1, então não se abre túnel. O arquivo fica guardado (nunca apagar). Não se liga mais.

**Teste (17/12/2026)**: instâncias nas portas 8813 (dados reais, `usuarios.json` de teste no scratchpad) e 8814 (árvore de pastas falsa, para gravar). As duas foram paradas no fim. Resultado:
- Sem sessão: 401 em todas as rotas novas.
- 403 por perfil:
  - painel de prazos: cfin, ccom, cmkt, est, colab
  - plano: adv, est, colab
  - protocolos: cfin, ccom, cmkt, colab
- Plano: R$ só no CEO.
- Conferido: 403 para est e adv sem Controladoria. 409 para repetida e fora da etapa. 422 com vermelho.
- Protocolo: 403 para est e colab. 409 fora de PROT e repetido. Data futura recusada.
- Path traversal (`..`, caminho absoluto, `%2e%2e`, banco fora da lista): 404. Origem de outro site: 403.
- No navegador: todos os botões de menu dos 11 perfis de teste (ceo, coord, ctr, cfin, ccom, cmkt, lider, adv com Controladoria, adv, est, colab). Nenhuma página quebrada, nenhum erro no console. O modal de protocolo grava.
- `montar.py`: sem alertas.

**Para valer**: rodar os dois geradores e o `montar.py`, e reiniciar o servidor da porta 8799.
**Falta**:
- O tamanho do prazo no card, para a cadência 15/8/5.
- Feriados no cálculo de dia útil.
- A conferência do PJe (o csv da situação).
- A fonte de contratos assinados e de CAC.
- O POP-CTR confirmar a regra de baixa pela Alice (está na tela como sugestão).
