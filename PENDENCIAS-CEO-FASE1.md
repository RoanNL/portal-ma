# Pendências operacionais — Fechamento da Fase 1

Itens fora do código que dependem de validação do CEO ou do Administrativo:

1. **Artifact público antigo ("Plataforma MA"):** revisar o link público antigo no Claude Artifacts e confirmar se deve ser despublicado ou substituído por uma página sem dados internos.
2. **Perfis marcados como "Conferir" na aba Acessos e senhas:**
   - Confirmar enquadramento de `controller2@mataidejuridico.adv.br` (Líder de Iniciais vs. Controller no Juridiq).
   - Confirmar perfil de estagiário sem função cadastrada no Juridiq.
3. **Colaboradoras sem e-mail no Juridiq:** cadastrar e-mail de **Carina Oliveira da Silva** e **Nicoly Queiroz Amaral** no Juridiq e rodar `gerar_usuarios.py` novamente para liberar o acesso.
4. **Regra de baixa (POP-CTR):** formalizar no POP da Controladoria a regra de validação e baixa pela Alice (hoje exibida como sugestão no Painel de Prazos).
5. **Conferência do PJe:** quando o CSV `Prazos vencidos - conferencia PJe (<data>).csv` passar a ser gerado em `Paineis_e_relatorios`, manter as colunas `id8;situacao` para o painel importar automaticamente.
6. **Preparação da Fase 2 (Portal na nuvem):**
   - Criar a organização privada do escritório no GitHub.
   - Solicitar a chave de API do Juridiq (usuário de serviço "Portal MA").
   - Definir hospedagem (região São Paulo, LGPD) e liberação do SSO Google Workspace (`@mataidejuridico.adv.br`).