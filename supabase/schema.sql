-- ============================================================================
-- RADAR DE LICITAÇÕES NACIONAL — SCHEMA COMPLETO PARA SUPABASE (PostgreSQL)
-- ============================================================================

-- 1. Tabela de Usuários (integrável com auth.users do Supabase)
CREATE TABLE IF NOT EXISTS public.usuarios (
    id BIGSERIAL PRIMARY KEY,
    nome TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    telefone TEXT,
    senha_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'cliente' CHECK (role IN ('master', 'cliente')),
    ativo BOOLEAN NOT NULL DEFAULT TRUE,
    cnpj_vinculado TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2. Tabela de Empresas (Perfis Comerciais)
CREATE TABLE IF NOT EXISTS public.empresas (
    id BIGSERIAL PRIMARY KEY,
    cnpj TEXT UNIQUE NOT NULL,
    razao_social TEXT NOT NULL,
    nome_fantasia TEXT,
    situacao_cadastral TEXT,
    cnae_principal TEXT,
    cnae_principal_descricao TEXT,
    cnaes_secundarios JSONB DEFAULT '[]'::jsonb,
    natureza_juridica TEXT,
    municipio TEXT,
    estado TEXT,
    endereco TEXT,
    produtos JSONB DEFAULT '[]'::jsonb,
    servicos JSONB DEFAULT '[]'::jsonb,
    categorias JSONB DEFAULT '[]'::jsonb,
    marcas JSONB DEFAULT '[]'::jsonb,
    codigos_catmat JSONB DEFAULT '[]'::jsonb,
    codigos_catser JSONB DEFAULT '[]'::jsonb,
    estados_atuacao JSONB DEFAULT '[]'::jsonb,
    municipios_atuacao JSONB DEFAULT '[]'::jsonb,
    valor_minimo NUMERIC(15, 2),
    valor_maximo NUMERIC(15, 2),
    capacidade_fornecimento TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 3. Tabela de Assinaturas e Cobranças
CREATE TABLE IF NOT EXISTS public.cobrancas (
    id BIGSERIAL PRIMARY KEY,
    usuario_id BIGINT NOT NULL REFERENCES public.usuarios(id) ON DELETE CASCADE,
    plano TEXT NOT NULL DEFAULT 'Profissional',
    valor_mensal NUMERIC(10, 2) NOT NULL DEFAULT 197.00,
    status_pagamento TEXT NOT NULL DEFAULT 'trial' CHECK (status_pagamento IN ('trial', 'pago', 'pendente', 'atrasado', 'cancelado')),
    proximo_vencimento DATE,
    observacoes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 4. Tabela de Licitações Indexadas (Cache/Histórico PNCP)
CREATE TABLE IF NOT EXISTS public.licitacoes (
    id TEXT PRIMARY KEY,
    numero_compra TEXT,
    processo TEXT,
    orgao_nome TEXT NOT NULL,
    orgao_cnpj TEXT,
    unidade_compradora TEXT,
    municipio TEXT,
    estado TEXT,
    codigo_ibge TEXT,
    modalidade_id INTEGER,
    modalidade_nome TEXT NOT NULL,
    objeto TEXT NOT NULL,
    informacao_complementar TEXT,
    valor_estimado NUMERIC(15, 2),
    data_publicacao TEXT,
    data_abertura TEXT,
    data_encerramento TEXT,
    situacao TEXT NOT NULL,
    link_oficial TEXT,
    fonte TEXT NOT NULL DEFAULT 'PNCP',
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_lic_estado ON public.licitacoes(estado);
CREATE INDEX IF NOT EXISTS idx_lic_modalidade ON public.licitacoes(modalidade_id);
CREATE INDEX IF NOT EXISTS idx_lic_pub ON public.licitacoes(data_publicacao DESC);

-- Seed do Primeiro Acesso Master (altere a senha após o primeiro login)
INSERT INTO public.usuarios (nome, email, senha_hash, role, ativo)
VALUES ('Administrador Master', 'master@radarlicitacoes.com.br', 'master123', 'master', TRUE)
ON CONFLICT (email) DO NOTHING;
