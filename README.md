# Portal MA — Intranet e Gestão Jurídica

Portal interno do escritório Maximiliano Ataíde Advocacia.

## Estrutura do repositório

~~~text
portal/
├── .github/workflows/ci.yml    # CI: sintaxe Python/JS, trava LGPD e pytest
├── _arquivo/                   # Código legado arquivado (nunca reativar)
├── ferramentas/
│   ├── abrir/                  # Servidor HTTP (servidor.py), login (acessos.py) e gerar_usuarios.py
│   ├── filas/                  # Geradores de filas, quadro, gestão, avaliação e receita/acordos
│   ├── kommo/                  # Leitor somente GET da API v4 do Kommo
│   ├── manuais/                # Gerador de manuais.json e nota técnica
│   ├── mapa-execucoes/         # Gerador do mapa e planilha de execuções
│   ├── plano2027/              # Gerador do Plano 2027 (separa metas de valores em R$)
│   ├── prazos/                 # Calendário forense (calendario.py) e painel de prazos
│   ├── protocolo/              # Leitura de dados do tribunal via Jurisync
│   ├── relatorio-execucoes/    # Relatório HTML privado de execuções
│   ├── transcricao/            # Transcrição local de áudio (MLX Whisper)
│   ├── v1/                     # Geradores v1.json e mapas.json
│   └── montar.py               # Monta a pasta publicar/ a partir de fonte/
├── fonte/                      # SPA (index.html + v1.js, v2.js, login.js, final.js) e JSONs estáticos
└── tests/                      # Suíte automatizada pytest
~~~

## Como rodar localmente (desenvolvimento)

Pré-requisitos: Python 3.12+ e Node.js (para checagem de sintaxe JS).

~~~powershell
# 1. Instalar dependências
python -m pip install pytest markdown openpyxl

# 2. Atualizar o calendário de feriados (fonte/feriados.json)
python ferramentas/prazos/calendario.py

# 3. Preparar a pasta publicar/ (sem dados reais, copie fonte/ para publicar/)
New-Item -ItemType Directory -Force -Path publicar | Out-Null
Copy-Item -Path fonte\* -Destination publicar\ -Recurse -Force

# 4. Subir o servidor local apontando para um banco de usuários de teste
$env:MA_USUARIOS = "$env:TEMP\usuarios_portal_dev.json"
$env:ESTEIRA_SEM_WORD = "1"
python ferramentas/abrir/servidor.py
~~~

Variáveis de ambiente úteis para testes isolados (sem tocar em pastas reais):
- `PORTA`: porta HTTP local (padrão `8799`).
- `MA_RAIZ`: aponta para uma árvore de diretórios de teste no lugar do Google Drive.
- `MA_USUARIOS`: caminho para um `usuarios.json` de teste.
- `ESTEIRA_SEM_WORD=1`: evita tentar abrir o Microsoft Word ao testar `/esteira/abrir` e `/esteira/devolver`.

## Testes e validações

~~~powershell
pytest -v
~~~

## Fluxo de branches e regras obrigatórias
- **`main`**: versão estável (marcada por tags de release).
- **`develop`**: branch de integração das melhorias. Toda alteração entra primeiro aqui e só sobe para `main` após testes verdes.
- **LGPD e segurança**: nunca versionar `usuarios.json`, tokens, chaves ou JSONs com dados de clientes/processos (ver `.gitignore` e a trava automática no CI).
- **Regra do escritório**: nunca apagar arquivos de peças no Drive; o clique final (protocolo, envio ao cliente, pagamento e publicação) é sempre humano.

## Débitos mapeados para a Fase 2
- Quebrar o front-end monolítico (`index.html` + `v1/v2/login/final.js`) em componentes modulares, eliminando chamadas duplicadas no carregamento inicial.
- Substituir o servidor local (`127.0.0.1`) e utilitários exclusivos do macOS (`open`, `textutil`, `sips`, `xattr`, `security`) por back-end em nuvem, banco PostgreSQL e integrações via API.