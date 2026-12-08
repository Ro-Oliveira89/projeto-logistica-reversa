-- Capítulo 2 (SQL), bloco 4: as 21 verificações de qualidade (Q01 a Q21) em SQL.
-- Cada verificação conta quantas OMs têm o problema, com as mesmas regras da aba QUALIDADE do Excel.
-- As que olham datas em texto leem stg_controle (o dado cru); as demais leem o modelo limpo.

USE logistica_reversa;

-- O "legado conhecido": problemas que já existiam na data de início e não contam como novos.
CREATE TABLE qualidade_legado (
    codigo  VARCHAR(5) NOT NULL,
    legado  INT        NOT NULL,
    CONSTRAINT pk_qualidade_legado PRIMARY KEY (codigo)
);

INSERT INTO qualidade_legado (codigo, legado)
SELECT codigo, CAST(medido AS UNSIGNED)
FROM stg_falhas_injetadas
WHERE codigo REGEXP '^Q[0-9]{2}$' AND codigo <> 'Q18'
UNION ALL
SELECT 'Q18', CAST(medido AS UNSIGNED)
FROM stg_falhas_injetadas
WHERE codigo LIKE 'Q18 %';

CREATE OR REPLACE VIEW vw_qualidade_contagens AS
SELECT 'Q01' AS codigo, 'DATA SOLICITAÇÃO vazia, em texto ou fora de 2025 a 2027' AS verificacao, COUNT(*) AS oms_afetadas
FROM stg_controle
WHERE data_solicitacao IS NULL
   OR NOT (data_solicitacao REGEXP '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' AND LEFT(data_solicitacao, 4) BETWEEN '2025' AND '2027')
UNION ALL
SELECT 'Q02', 'DATA DISP COLETA em texto ou fora de 2025 a 2027', COUNT(*)
FROM stg_controle
WHERE data_disp_coleta IS NOT NULL
  AND NOT (data_disp_coleta REGEXP '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' AND LEFT(data_disp_coleta, 4) BETWEEN '2025' AND '2027')
UNION ALL
SELECT 'Q03', 'DATA DO EMBARQUE em texto ou fora de 2026 a 2027', COUNT(*)
FROM stg_controle
WHERE data_embarque IS NOT NULL
  AND NOT (data_embarque REGEXP '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' AND LEFT(data_embarque, 4) BETWEEN '2026' AND '2027')
UNION ALL
SELECT 'Q04', 'DATA EFETIVA DA COLETA ou DA ENTREGA em texto ou fora de 2026 a 2027',
       (SELECT COUNT(*) FROM stg_controle
         WHERE data_efetiva_coleta IS NOT NULL
           AND NOT (data_efetiva_coleta REGEXP '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' AND LEFT(data_efetiva_coleta, 4) BETWEEN '2026' AND '2027'))
     + (SELECT COUNT(*) FROM stg_controle
         WHERE data_efetiva_entrega IS NOT NULL
           AND NOT (data_efetiva_entrega REGEXP '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' AND LEFT(data_efetiva_entrega, 4) BETWEEN '2026' AND '2027'))
UNION ALL
SELECT 'Q05', 'Coleta efetiva anterior à solicitação', COUNT(*)
FROM om WHERE data_efetiva_coleta < data_solicitacao
UNION ALL
SELECT 'Q06', 'Embarque anterior à coleta efetiva', COUNT(*)
FROM om WHERE data_embarque < data_efetiva_coleta
UNION ALL
SELECT 'Q07', 'Entrega anterior ao embarque', COUNT(*)
FROM om WHERE data_efetiva_entrega < data_embarque
UNION ALL
SELECT 'Q08', 'Entrega anterior à solicitação', COUNT(*)
FROM om WHERE data_efetiva_entrega < data_solicitacao
UNION ALL
SELECT 'Q09', 'Entrega registrada sem data de embarque', COUNT(*)
FROM stg_controle WHERE data_efetiva_entrega IS NOT NULL AND data_embarque IS NULL
UNION ALL
SELECT 'Q10', 'Disponibilização posterior à solicitação', COUNT(*)
FROM om WHERE data_disp_coleta > data_solicitacao
UNION ALL
SELECT 'Q11', 'UF ou ORIGEM com espaço sobrando', COUNT(*)
FROM stg_controle
WHERE CHAR_LENGTH(uf) <> CHAR_LENGTH(TRIM(uf)) OR CHAR_LENGTH(origem) <> CHAR_LENGTH(TRIM(origem))
UNION ALL
SELECT 'Q12', 'OM duplicada', COUNT(*)
FROM stg_controle WHERE om IN (SELECT om FROM (SELECT om FROM stg_controle GROUP BY om HAVING COUNT(*) > 1) d)
UNION ALL
SELECT 'Q13', 'OM sem prazo no LEADTIME', COUNT(*)
FROM vw_controle WHERE leadtime IS NULL
UNION ALL
SELECT 'Q14', 'OM de cidade que não está nos polos (SIGLA pendente)', COUNT(*)
FROM stg_controle s
WHERE NOT EXISTS (SELECT 1 FROM cidade_atendida c WHERE c.chave = CONCAT(UPPER(TRIM(s.origem)), '|', UPPER(TRIM(s.uf))))
UNION ALL
SELECT 'Q15', 'QTD vazia', COUNT(*)
FROM stg_controle WHERE qtd IS NULL
UNION ALL
SELECT 'Q16', 'QTD igual a zero', COUNT(*)
FROM stg_controle WHERE qtd = '0'
UNION ALL
SELECT 'Q17', 'Entrega registrada com DACTE vazio', COUNT(*)
FROM stg_controle WHERE data_efetiva_entrega IS NOT NULL AND (dacte IS NULL OR dacte = '-')
UNION ALL
SELECT 'Q18', 'Cidade fora da base de municípios e sem exceção documentada', COUNT(*)
FROM stg_controle s
WHERE NOT EXISTS (SELECT 1 FROM municipio m WHERE m.uf = UPPER(TRIM(s.uf)) AND m.cidade = UPPER(TRIM(s.origem)))
  AND NOT EXISTS (SELECT 1 FROM excecao_origem e WHERE e.chave = CONCAT(UPPER(TRIM(s.origem)), '|', UPPER(TRIM(s.uf))))
UNION ALL
SELECT 'Q19', 'OCORRÊNCIA fora da lista (grafia)', COUNT(*)
FROM stg_controle s
WHERE s.ocorrencia IS NOT NULL AND NOT EXISTS (SELECT 1 FROM ocorrencia o WHERE o.nome = TRIM(s.ocorrencia))
UNION ALL
-- No Excel, a Q20 conta células com erro de fórmula. Em SQL o equivalente é a integridade da carga:
-- quantas linhas do arquivo não chegaram ao modelo limpo.
SELECT 'Q20', 'Linhas do arquivo que não chegaram ao modelo limpo (integridade da carga)',
       (SELECT COUNT(*) FROM stg_controle) - (SELECT COUNT(*) FROM om)
UNION ALL
-- No Excel, a Q21 conta fórmulas sobrescritas por valores digitados. Uma VIEW não pode ser digitada por cima:
-- o problema não existe em SQL, e a verificação fica fixa em zero.
SELECT 'Q21', 'Fórmula sobrescrita por valor digitado (não se aplica a uma VIEW)', 0;

CREATE OR REPLACE VIEW vw_qualidade AS
SELECT c.codigo,
       c.verificacao,
       c.oms_afetadas,
       COALESCE(l.legado, 0) AS legado_conhecido,
       CASE WHEN c.oms_afetadas = 0 THEN 'OK'
            WHEN c.oms_afetadas <= COALESCE(l.legado, 0) THEN 'LEGADO'
            ELSE 'NOVO'
       END AS situacao
FROM vw_qualidade_contagens c
LEFT JOIN qualidade_legado l ON l.codigo = c.codigo;

SELECT COUNT(*) AS verificacoes FROM vw_qualidade;