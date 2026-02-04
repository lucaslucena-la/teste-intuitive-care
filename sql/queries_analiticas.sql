--Query 1: Top 5 crescimento percentual (1º vs 3º Trimestre)
WITH tri_cresc AS (
    SELECT razao_social, 
           MAX(CASE WHEN trimestre = 1 THEN valor_despesa END) as v1,
           MAX(CASE WHEN trimestre = 3 THEN valor_despesa END) as v3
    FROM despesas_consolidadas d
    JOIN operadoras o ON d.cnpj = o.cnpj
    GROUP BY razao_social
)
SELECT razao_social, ((v3 - v1) / NULLIF(v1, 0)) * 100 as crescimento_pct
FROM tri_cresc
WHERE v1 IS NOT NULL AND v3 IS NOT NULL
ORDER BY crescimento_pct DESC LIMIT 5;

--Query 2: Distribuição de despesas por UF
SELECT 
    o.uf,
    ROUND(SUM(d.valor_despesa)::numeric, 2) as despesa_total,
    ROUND(AVG(d.valor_despesa)::numeric, 2) as media_por_operadora
FROM despesas_consolidadas d
JOIN operadoras o ON d.cnpj = o.cnpj
GROUP BY o.uf
ORDER BY despesa_total DESC
LIMIT 5;

--Query 3: Operadoras acima da média geral em 2 de 3 trimestres
WITH media_geral AS (
    SELECT AVG(valor_despesa) as valor_medio FROM despesas_consolidadas
),
contagem_acima_media AS (
    SELECT 
        o.razao_social,
        COUNT(DISTINCT d.trimestre) as trimestres_acima
    FROM despesas_consolidadas d
    JOIN operadoras o ON d.cnpj = o.cnpj,
    media_geral
    WHERE d.valor_despesa > media_geral.valor_medio
    GROUP BY o.razao_social
)
SELECT razao_social, trimestres_acima
FROM contagem_acima_media
WHERE trimestres_acima >= 2
ORDER BY trimestres_acima DESC, razao_social ASC;