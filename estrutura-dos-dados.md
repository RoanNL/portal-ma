# Estrutura dos JSON do portal (só as chaves; os dados reais têm clientes e ficaram fora)

## comercial-kommo.json
`{atualizado: str, fonte: str, leads_novos_hoje: int, leads_novos_7d: int, funis: [{nome: str, etapas: […] (10 itens)}] (4 itens), retornos_atrasados: int, retornos_hoje: int, obs: str}`

## cursos.json
`{resumo: [[str] (2 itens)] (6 itens), plataformas: [[str] (2 itens)] (6 itens), tabela: {titulo: str, nota: str, colunas: [str] (7 itens), linhas: [[…] (7 itens)] (68 itens)}, pastas: {Evolução pessoal: str, Gestão e liderança: str, IA, produtividade e outros: str, Marketing e vendas: str, Oratória e comunicação: str, Técnica jurídica: str}}`

## execucoes.json
`{gerado_em: str, aviso: str, tiles: [[str] (2 itens)] (4 itens), carteiras: {titulo: str, nota: str, colunas: [str] (6 itens), linhas: [[…] (6 itens)] (7 itens)}, sem_planilha: {titulo: str, nota: str, colunas: [str] (4 itens), linhas: [[…] (4 itens)] (6 itens)}, checklist: {titulo: str, nota: str, colunas: [str] (6 itens), linhas: [[…] (6 itens)] (40 itens)}, fases: [[str] (2 itens)] (12 itens), responsaveis: {titulo: str, nota: str, colunas: [str] (4 itens), linhas: [[…] (4 itens)] (15 itens)}, colunas_juridiq: [[str] (3 itens)] (6 itens), processos: {titulo: str, nota: str, colunas: [str] (8 itens), linhas: [[…] (8 itens)] (432 itens)}, tarefas: {titulo: str, nota: str, colunas: [str] (6 itens), linhas: [[…] (6 itens)] (700 itens)}}`

## filas.json
`{gerado_em: str, setores: [{id: str, nome: str, lido: str, meses: […] (12 itens), total: int, vencidas: int, sem_dono: int, mais_antiga: int, colunas: […] (8 itens), pessoas: […] (7 itens), fila: {titulo: …, nota: …, colunas: …, linhas: …}}] (11 itens)}`

## frente-sindical.json
`{secao: str, base_drive: str, categorias: [{id: str, titulo: str, texto: str}] (3 itens), documentos: [{id: str, categoria: str, titulo: str, entidade: str, publico: str, esfera: str, data: str, status: str, parceria: str, resumo: str, destaques: […] (6 itens), proximos: […] (4 itens), textos: […] (3 itens), planilhas: [] (0 itens), arquivos: […] (5 itens)}] (13 itens)}`

## historico.json
`[{data: str, setores: {iniciais: […] (2 itens), prazos: […] (2 itens), execucao: […] (2 itens), calculos: […] (2 itens), financeiro: […] (2 itens), sucesso: […] (2 itens), acordos: […] (2 itens), comercial: […] (2 itens), marketing: […] (2 itens), administrativo: […] (2 itens), ceo: […] (2 itens)}}] (10 itens)`

## inicio.json
`{gerado_em: str, agenda: [[str] (5 itens)] (6 itens), ligar: [str] (3 itens), mes: str, indicados: [[str] (2 itens)] (4 itens), missao: str, frase: str}`

## manuais.json
`{nota: {titulo: str, linhas: [[…] (4 itens)] (16 itens), erro: [str] (4 itens)}, grupos: [[str] (3 itens)] (5 itens)}`

## painel.json
`{gerado_em: str, ontem: {data: str, rotulo: str}, hoje: {data: str, rotulo: str}, aviso: str, placar: {ontem: [{n: …, l: …, exp: …, abre: …}] (4 itens), hoje: [{n: …, l: …, exp: …, abre: …}] (4 itens)}, setores: [{id: str, nome: str, resp: […] (1 itens), ligado: bool, ontem: {chips: …, itens: …, pessoas: …}, hoje: {chips: …, itens: …, pessoas: …}, etapas: […] (5 itens), detalhe: […] (3 itens)}] (9 itens), em_construcao: [[str] (2 itens)] (5 itens), explica: {placar: str, criticos_ontem: str, criticos_hoje: str, setores: str}}`

## papeis.json
`{gerado_em: str, bonus: {advogado: int, colaborador: int, estagiario: int}, papel: {Lara: str, Marcus: str, Antonio Jorge: str, Matheus: str, Yasmin: str, Luiz Fernando: str, Lucas Vinicius: str, Ana Clara: str, Ítalo: str, Luana: str, Maria Laura: str, Rutielen: str, Alice: str, Beatriz: str, Maria Eduarda: str}, setor: {Lara: str, Marcus: str, Antonio Jorge: str, Matheus: str, Yasmin: str, Luiz Fernando: str, Lucas Vinicius: str, Ana Clara: str, Ítalo: str, Luana: str, Maria Laura: str, Rutielen: str, Alice: str, Beatriz: str, Maria Eduarda: str}}`

## pauta.json
`{titulo: str, data: str, blocos: [] (0 itens), aviso: str}`

## quadro.json
`{gerado_em: str, setores: {prazos: {titulo: str, nota: str, colunas: […] (8 itens), linhas: […] (1064 itens)}, execucao: {titulo: str, nota: str, colunas: […] (8 itens), linhas: […] (676 itens)}, iniciais: {titulo: str, nota: str, colunas: […] (8 itens), linhas: […] (87 itens)}, sucesso: {titulo: str, nota: str, colunas: […] (8 itens), linhas: […] (371 itens)}, acordos: {titulo: str, nota: str, colunas: […] (8 itens), linhas: […] (24 itens)}, financeiro: {titulo: str, nota: str, colunas: […] (8 itens), linhas: […] (73 itens)}, administrativo: {titulo: str, nota: str, colunas: […] (8 itens), linhas: […] (52 itens)}, comercial: {titulo: str, nota: str, colunas: […] (8 itens), linhas: […] (13 itens)}, marketing: {titulo: str, nota: str, colunas: […] (8 itens), linhas: […] (28 itens)}, calculos: {titulo: str, nota: str, colunas: […] (8 itens), linhas: […] (1 itens)}, ceo: {titulo: str, nota: str, colunas: […] (8 itens), linhas: […] (52 itens)}}, feito: {dia: str, rotulo: str, setores: [{nome: …, feito: …, nao: …}] (6 itens)}, urgentes: [] (0 itens), estrategicos: [{processo: str, caso: str, materia: str, fato: str, proposta: str, dono: str, ceo: str, opcoes: […] (2 itens), prazo: str, tarefas: int, vencidas: int, aberto: bool}] (18 itens), maiores: {titulo: str, nota: str, colunas: [str] (8 itens), linhas: [[…] (8 itens)] (20 itens)}, agenda: {titulo: str, nota: str, colunas: [str] (6 itens), linhas: [[…] (6 itens)] (188 itens)}, carga: {colunas: [str] (4 itens), linhas: [[…] (4 itens)] (18 itens)}, rodizio: [{titulo: str, colunas: […] (5 itens), linhas: […] (6 itens)}] (2 itens)}`

## sindicatos.json
`{resumo: {total: int, ba: int, divida: int, divida_ba: int, soma: str, vencido: int, vence: int}, fila: {titulo: str, nota: str, colunas: [str] (7 itens), linhas: [[…] (7 itens)] (74 itens)}, banco: {titulo: str, nota: str, colunas: [str] (7 itens), linhas: [[…] (7 itens)] (972 itens)}}`

## v1.json
`{gerado_em: str, quadro_lido: str, esteira: [{nome: str, etapa: str, setor: str, pessoa: str, quando: str, rel: str}] (2997 itens), precedentes: [{data: str, titulo: str, html: str}] (5 itens), controladoria: {data: str, html: str, demandas: str}, atas: [{nome: str, data: str, html: str}] (13 itens), compromissos: [{tipo: str, setor: str, prazo: str, processo: str, parte: str, materia: str, fato: str, quem: str, falta: str, cobrar: str}] (678 itens), aprendizado: {historico: str, relatorios: [{data: …, nome: …, html: …}] (23 itens), licoes: [{skill: …, n: …, ultimas: …}] (65 itens)}}`
