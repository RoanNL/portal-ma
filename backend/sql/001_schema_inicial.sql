-- Portal MA — Schema inicial (Fase 2.1)
-- Compatível com PostgreSQL 16 (local Docker e nuvem gerenciada)

CREATE TABLE IF NOT EXISTS schema_migrations (
    versao      TEXT PRIMARY KEY,
    aplicada_em TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 1. Usuários e perfis (sem CPF; senha/nascimento só em hash PBKDF2)
CREATE TABLE IF NOT EXISTS usuarios (
    id             BIGSERIAL PRIMARY KEY,
    nome           TEXT NOT NULL,
    email          TEXT UNIQUE,
    funcao         TEXT NOT NULL DEFAULT '',
    setor          TEXT NOT NULL DEFAULT '',
    perfil         TEXT NOT NULL DEFAULT 'colab',
    conferir       TEXT NOT NULL DEFAULT '',
    pode_acessos   BOOLEAN NOT NULL DEFAULT FALSE,
    inicial_sal    TEXT,
    inicial_hash   TEXT,
    inicial_alg    TEXT,
    senha_sal      TEXT,
    senha_hash     TEXT,
    senha_alg      TEXT,
    google_sub     TEXT UNIQUE,
    bloqueado      BOOLEAN NOT NULL DEFAULT FALSE,
    erros          INTEGER NOT NULL DEFAULT 0,
    ultimo_acesso  TIMESTAMPTZ,
    trocou_em      TIMESTAMPTZ,
    criado_em      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    atualizado_em  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_usuarios_email ON usuarios (LOWER(email));
CREATE INDEX IF NOT EXISTS idx_usuarios_perfil ON usuarios (perfil);

-- 2. Sessões persistidas (substitui o _SESS em memória do acessos.py)
CREATE TABLE IF NOT EXISTS sessoes (
    id             BIGSERIAL PRIMARY KEY,
    token_hash     TEXT NOT NULL UNIQUE,
    usuario_id     BIGINT NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
    precisa_trocar BOOLEAN NOT NULL DEFAULT FALSE,
    criada_em      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expira_em      TIMESTAMPTZ NOT NULL,
    revogada_em    TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_sessoes_usuario ON sessoes (usuario_id);
CREATE INDEX IF NOT EXISTS idx_sessoes_expira ON sessoes (expira_em);

-- 3. Auditoria imutável (quem, quando, o quê, antes e depois)
CREATE TABLE IF NOT EXISTS auditoria (
    id          BIGSERIAL PRIMARY KEY,
    quando      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    usuario_id  BIGINT REFERENCES usuarios(id) ON DELETE SET NULL,
    quem_nome   TEXT NOT NULL,
    acao        TEXT NOT NULL,
    entidade    TEXT NOT NULL DEFAULT '',
    entidade_id TEXT NOT NULL DEFAULT '',
    alvo        TEXT NOT NULL DEFAULT '',
    detalhe     TEXT NOT NULL DEFAULT '',
    antes       JSONB,
    depois      JSONB
);

CREATE INDEX IF NOT EXISTS idx_auditoria_quando ON auditoria (quando DESC);
CREATE INDEX IF NOT EXISTS idx_auditoria_entidade ON auditoria (entidade, entidade_id);

CREATE OR REPLACE FUNCTION bloquear_mutacao_auditoria()
RETURNS TRIGGER AS $$
BEGIN
    RAISE EXCEPTION 'Tabela auditoria e imutavel: UPDATE e DELETE sao proibidos.';
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_auditoria_imutavel ON auditoria;
CREATE TRIGGER trg_auditoria_imutavel
BEFORE UPDATE OR DELETE ON auditoria
FOR EACH ROW EXECUTE FUNCTION bloquear_mutacao_auditoria();

-- 4. Bancos do Portal MA (substituem Portal_MA_bancos/*.json)
CREATE TABLE IF NOT EXISTS projetos (
    id            TEXT PRIMARY KEY,
    titulo        TEXT NOT NULL,
    setor         TEXT NOT NULL DEFAULT 'Geral',
    responsavel   TEXT NOT NULL DEFAULT '',
    participantes JSONB NOT NULL DEFAULT '[]'::jsonb,
    inicio        DATE,
    fim           DATE,
    indicador     TEXT NOT NULL DEFAULT '',
    etapas        JSONB NOT NULL DEFAULT '[]'::jsonb,
    situacao      TEXT NOT NULL DEFAULT 'proposto',
    bonus         TEXT NOT NULL DEFAULT 'a apurar',
    bonus_em      DATE,
    origem        TEXT NOT NULL DEFAULT '',
    mexeu         TEXT NOT NULL DEFAULT '',
    criado_em     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    alterado_em   TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS parceiros (
    id          TEXT PRIMARY KEY,
    tipo        TEXT NOT NULL DEFAULT 'parceiro', -- 'parceiro' ou 'encaminhamento'
    nome        TEXT NOT NULL DEFAULT '',
    area        TEXT NOT NULL DEFAULT '',
    contato     TEXT NOT NULL DEFAULT '',
    situacao    TEXT NOT NULL DEFAULT 'ativo',
    obs         TEXT NOT NULL DEFAULT '',
    cliente     TEXT NOT NULL DEFAULT '',
    motivo      TEXT NOT NULL DEFAULT '',
    autorizou   BOOLEAN NOT NULL DEFAULT FALSE,
    pessoa      TEXT NOT NULL DEFAULT '',
    criado_em   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    alterado_em TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS compliance_checks (
    id          TEXT PRIMARY KEY,
    item_idx    INTEGER NOT NULL,
    ok          BOOLEAN NOT NULL DEFAULT TRUE,
    pessoa      TEXT NOT NULL DEFAULT '',
    usuario_id  BIGINT REFERENCES usuarios(id) ON DELETE SET NULL,
    criado_em   TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS checkins (
    id            TEXT PRIMARY KEY,
    data          DATE NOT NULL DEFAULT CURRENT_DATE,
    pessoa        TEXT NOT NULL,
    usuario_id    BIGINT REFERENCES usuarios(id) ON DELETE SET NULL,
    perfil        TEXT NOT NULL DEFAULT '',
    tipo          TEXT NOT NULL DEFAULT '',
    fiz           TEXT NOT NULL DEFAULT '',
    vou           TEXT NOT NULL DEFAULT '',
    trava         TEXT NOT NULL DEFAULT '',
    humor         TEXT NOT NULL DEFAULT '',
    audio_arquivo TEXT NOT NULL DEFAULT '',
    criado_em     TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_checkins_data ON checkins (data DESC);

CREATE TABLE IF NOT EXISTS problemas (
    id            TEXT PRIMARY KEY,
    pessoa        TEXT NOT NULL,
    usuario_id    BIGINT REFERENCES usuarios(id) ON DELETE SET NULL,
    perfil        TEXT NOT NULL DEFAULT '',
    onde          TEXT NOT NULL DEFAULT '',
    gravidade     TEXT NOT NULL DEFAULT 'media',
    texto         TEXT NOT NULL DEFAULT '',
    audio_arquivo TEXT NOT NULL DEFAULT '',
    pagina        TEXT NOT NULL DEFAULT '',
    situacao      TEXT NOT NULL DEFAULT 'aberto',
    criado_em     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    alterado_em   TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 5. Esteira de peças: eventos, devoluções, conferências e protocolos
CREATE TABLE IF NOT EXISTS esteira_eventos (
    id             BIGSERIAL PRIMARY KEY,
    acao           TEXT NOT NULL, -- criou | salvou | bloqueou | devolveu
    arquivo        TEXT NOT NULL,
    pasta          TEXT NOT NULL DEFAULT '',
    raiz           TEXT NOT NULL DEFAULT '',
    processo       TEXT NOT NULL DEFAULT '',
    sufixo         TEXT NOT NULL DEFAULT '',
    de_arquivo     TEXT NOT NULL DEFAULT '',
    quem           TEXT NOT NULL DEFAULT '',
    perfil         TEXT NOT NULL DEFAULT '',
    usuario_id     BIGINT REFERENCES usuarios(id) ON DELETE SET NULL,
    hash_sha256    TEXT NOT NULL DEFAULT '',
    erros          JSONB NOT NULL DEFAULT '[]'::jsonb,
    pessoa_destino TEXT NOT NULL DEFAULT '',
    motivo         TEXT NOT NULL DEFAULT '',
    quando         TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_esteira_arquivo ON esteira_eventos (arquivo, quando DESC);
CREATE INDEX IF NOT EXISTS idx_esteira_raiz ON esteira_eventos (raiz, quando DESC);

CREATE TABLE IF NOT EXISTS conferencias (
    id          BIGSERIAL PRIMARY KEY,
    raiz        TEXT NOT NULL,
    pasta       TEXT NOT NULL DEFAULT '',
    processo    TEXT NOT NULL DEFAULT '',
    arquivo     TEXT NOT NULL,
    hash_sha256 TEXT NOT NULL DEFAULT '',
    quem        TEXT NOT NULL,
    perfil      TEXT NOT NULL DEFAULT '',
    usuario_id  BIGINT REFERENCES usuarios(id) ON DELETE SET NULL,
    obs         TEXT NOT NULL DEFAULT '',
    quando      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_conferencias_raiz ON conferencias (raiz, quando DESC);

CREATE TABLE IF NOT EXISTS protocolos (
    id             BIGSERIAL PRIMARY KEY,
    raiz           TEXT NOT NULL,
    pasta          TEXT NOT NULL DEFAULT '',
    processo       TEXT NOT NULL DEFAULT '',
    arquivo        TEXT NOT NULL,
    data_protocolo DATE NOT NULL,
    numero         TEXT NOT NULL DEFAULT '',
    quem           TEXT NOT NULL,
    perfil         TEXT NOT NULL DEFAULT '',
    usuario_id     BIGINT REFERENCES usuarios(id) ON DELETE SET NULL,
    obs            TEXT NOT NULL DEFAULT '',
    quando         TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_protocolos_raiz ON protocolos (raiz, quando DESC);

-- 6. Decisões e delegações do CEO (substitui ~/.mataide-decisoes/*.jsonl)
CREATE TABLE IF NOT EXISTS decisoes_ceo (
    id         TEXT PRIMARY KEY,
    seq_n      TEXT NOT NULL DEFAULT '',
    titulo     TEXT NOT NULL DEFAULT '',
    processo   TEXT NOT NULL DEFAULT '',
    opcao      TEXT NOT NULL DEFAULT '',
    faz        TEXT NOT NULL DEFAULT '',
    texto      TEXT NOT NULL DEFAULT '',
    para       TEXT NOT NULL DEFAULT '',
    peca       TEXT NOT NULL DEFAULT '',
    link       TEXT NOT NULL DEFAULT '',
    audio      TEXT NOT NULL DEFAULT '',
    estado     TEXT NOT NULL DEFAULT 'enviado', -- enviado | fazendo | feito | falta | cancelado
    resultado  TEXT NOT NULL DEFAULT '',
    cancelar   BOOLEAN NOT NULL DEFAULT FALSE,
    quando     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    feito_em   TIMESTAMPTZ
);

-- 7. Snapshots de leitura (ponte para jobs noturnos até a API em tempo real na Fase 3)
CREATE TABLE IF NOT EXISTS snapshots_dados (
    chave         TEXT PRIMARY KEY,
    payload       JSONB NOT NULL,
    restrito_ceo  BOOLEAN NOT NULL DEFAULT FALSE,
    contem_rs     BOOLEAN NOT NULL DEFAULT FALSE,
    gerado_em     TIMESTAMPTZ,
    atualizado_em TIMESTAMPTZ NOT NULL DEFAULT NOW()
);