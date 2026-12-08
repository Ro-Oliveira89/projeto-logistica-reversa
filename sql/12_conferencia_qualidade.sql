-- Capítulo 2 (SQL), bloco 4: a tabela única das 21 verificações e três detalhamentos.

USE logistica_reversa;

-- 1) As 21 verificações, com o legado conhecido e a situação de cada uma
SELECT * FROM vw_qualidade ORDER BY codigo;

-- 2) O resumo (o "Problemas novos" da aba QUALIDADE do Excel)
SELECT SUM(situacao = 'NOVO')   AS problemas_novos,
       SUM(situacao = 'LEGADO') AS verificacoes_com_legado,
       SUM(situacao = 'OK')     AS verificacoes_ok
FROM vw_qualidade;

-- 3) Detalhe da Q03: as 5 datas de embarque absurdas, do jeito que vieram e como ficaram no modelo limpo
SELECT s.om, s.data_embarque AS valor_no_arquivo, o.data_embarque AS valor_no_modelo_limpo
FROM stg_controle s
JOIN om o ON o.om = CAST(s.om AS UNSIGNED)
WHERE s.data_embarque IS NOT NULL AND o.data_embarque IS NULL
ORDER BY s.om;

-- 4) Detalhe da Q18: as origens que não estão na lista de municípios, e a exceção que as documenta
SELECT DISTINCT UPPER(TRIM(s.origem)) AS origem, UPPER(TRIM(s.uf)) AS uf, e.motivo
FROM stg_controle s
LEFT JOIN municipio m ON m.uf = UPPER(TRIM(s.uf)) AND m.cidade = UPPER(TRIM(s.origem))
LEFT JOIN excecao_origem e ON e.chave = CONCAT(UPPER(TRIM(s.origem)), '|', UPPER(TRIM(s.uf)))
WHERE m.cidade IS NULL
ORDER BY uf, origem;