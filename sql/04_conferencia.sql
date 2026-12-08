-- Capítulo 2 (SQL), bloco 1: conferência da carga e primeiras consultas.
-- Selecione um comando por vez (ou rode tudo e veja as abas de resultado).

USE logistica_reversa;

-- 1) Quantas linhas cada tabela recebeu? (esperado: 2000, 100, 98, 4, 17, 21, 5, 16 e 5574)
SELECT 'stg_controle' AS tabela, COUNT(*) AS linhas FROM stg_controle
UNION ALL SELECT 'stg_polos', COUNT(*) FROM stg_polos
UNION ALL SELECT 'stg_leadtime', COUNT(*) FROM stg_leadtime
UNION ALL SELECT 'stg_prazos_coleta_especial', COUNT(*) FROM stg_prazos_coleta_especial
UNION ALL SELECT 'stg_feriados', COUNT(*) FROM stg_feriados
UNION ALL SELECT 'stg_ocorrencias', COUNT(*) FROM stg_ocorrencias
UNION ALL SELECT 'stg_excecoes', COUNT(*) FROM stg_excecoes
UNION ALL SELECT 'stg_falhas_injetadas', COUNT(*) FROM stg_falhas_injetadas
UNION ALL SELECT 'ref_municipios', COUNT(*) FROM ref_municipios;

-- 2) As primeiras OMs, do jeito que chegaram
SELECT * FROM stg_controle LIMIT 5;

-- 3) Quantas OMs por UF? (TRIM tira os espaços que sobraram em algumas linhas)
SELECT TRIM(uf) AS uf, COUNT(*) AS oms
FROM stg_controle
GROUP BY TRIM(uf)
ORDER BY oms DESC;

-- 4) Primeiras verificações de qualidade: o SQL enxerga as mesmas falhas do Excel e do Python
SELECT 'Q09' AS codigo, 'Entrega sem data de embarque' AS verificacao, COUNT(*) AS linhas, 88 AS esperado
FROM stg_controle
WHERE data_efetiva_entrega IS NOT NULL AND data_embarque IS NULL
UNION ALL
SELECT 'Q11', 'UF com espaço sobrando', COUNT(*), 24
FROM stg_controle
WHERE CHAR_LENGTH(uf) <> CHAR_LENGTH(TRIM(uf))
UNION ALL
SELECT 'Q15', 'QTD vazia', COUNT(*), 11
FROM stg_controle
WHERE qtd IS NULL
UNION ALL
SELECT 'Q16', 'QTD igual a zero', COUNT(*), 422
FROM stg_controle
WHERE qtd = '0'
UNION ALL
SELECT 'Q17', 'Entrega com DACTE vazio', COUNT(*), 21
FROM stg_controle
WHERE data_efetiva_entrega IS NOT NULL AND (dacte IS NULL OR dacte = '-');