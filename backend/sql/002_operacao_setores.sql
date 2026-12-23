-- Tabela operacional unificada para Marketing, Comercial e Administrativo-Financeiro
CREATE TABLE IF NOT EXISTS operacao_itens (
    id                 TEXT PRIMARY KEY,
    setor              TEXT NOT NULL CHECK (setor IN ('marketing', 'comercial', 'financeiro')),
    categoria          TEXT NOT NULL DEFAULT 'tarefa',
    titulo             TEXT NOT NULL,
    descricao          TEXT NOT NULL DEFAULT '',
    status             TEXT NOT NULL DEFAULT 'a_fazer',
    prioridade         TEXT NOT NULL DEFAULT 'media',
    responsavel        TEXT NOT NULL DEFAULT '',
    prazo              DATE,
    origem             TEXT NOT NULL DEFAULT 'manual', -- manual | automacao
    link_externo       TEXT NOT NULL DEFAULT '',
    detalhes           JSONB NOT NULL DEFAULT '{}'::jsonb,
    validado_por       TEXT NOT NULL DEFAULT '',
    validado_em        TIMESTAMPTZ,
    feedback_validacao TEXT NOT NULL DEFAULT '',
    criado_por         TEXT NOT NULL DEFAULT '',
    usuario_id         BIGINT REFERENCES usuarios(id) ON DELETE SET NULL,
    criado_em          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    alterado_em        TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_operacao_setor_status
    ON operacao_itens (setor, status, alterado_em DESC);

CREATE INDEX IF NOT EXISTS idx_operacao_origem
    ON operacao_itens (setor, origem, criado_em DESC);