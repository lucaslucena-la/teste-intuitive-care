
CREATE TABLE IF NOT EXISTS operadoras (
    cnpj VARCHAR(14) PRIMARY KEY,
    registro_ans VARCHAR(20),
    razao_social VARCHAR(255),
    modalidade VARCHAR(100),
    uf CHAR(2)
);

-- Criação da Tabela de Despesas (Dados Consolidados)
CREATE TABLE IF NOT EXISTS despesas_consolidadas (
    id SERIAL PRIMARY KEY,
    cnpj VARCHAR(14) REFERENCES operadoras(cnpj),
    ano INT,
    trimestre INT,
    valor_despesa DECIMAL(18,2)
);

-- Criação da Tabela de Agregados (Para consultas rápidas)
CREATE TABLE IF NOT EXISTS despesas_agregadas (
    razao_social VARCHAR(255),
    uf CHAR(2),
    total_despesas DECIMAL(18,2),
    media_trimestral DECIMAL(18,2),
    desvio_padrao DECIMAL(18,2)
);

-- Índices para performance
CREATE INDEX idx_despesas_cnpj ON despesas_consolidadas(cnpj);
CREATE INDEX idx_despesas_periodo ON despesas_consolidadas(ano, trimestre);

