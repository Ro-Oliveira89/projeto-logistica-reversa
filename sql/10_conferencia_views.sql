-- Capítulo 2 (SQL), bloco 3: os indicadores do PAINEL do Excel, calculados pelo SQL.

USE logistica_reversa;

-- 1) Os cartões do painel
SELECT COUNT(*)                                                                                      AS oms,
       SUM(qtd)                                                                                      AS pos,
       ROUND(100 * AVG(CASE WHEN status_coleta = 'REALIZADA NO PRAZO' THEN 1
                            WHEN status_coleta = 'REALIZADA FORA DO PRAZO' THEN 0 END), 1)           AS pct_coletas_no_prazo,
       ROUND(100 * AVG(CASE WHEN status_entrega = 'ENTREGA REALIZADA DENTRO DO PRAZO' THEN 1
                            WHEN status_entrega = 'ENTREGA REALIZADA FORA DO PRAZO' THEN 0 END), 1)  AS pct_entregas_no_prazo,
       SUM(status_coleta = 'COLETA NÃO REALIZADA')                                                   AS coletas_pendentes,
       SUM(status_entrega = 'ENTREGA NÃO CONFIRMADA')                                                AS entregas_pendentes,
       SUM(status_entrega LIKE 'SEM PREVISÃO%')                                                      AS oms_sem_previsao
FROM vw_controle;

-- 2) O que o painel mostra por polo: os 3 polos com pior entrega no prazo
SELECT sigla,
       COUNT(*) AS oms,
       ROUND(100 * AVG(CASE WHEN status_coleta = 'REALIZADA NO PRAZO' THEN 1
                            WHEN status_coleta = 'REALIZADA FORA DO PRAZO' THEN 0 END), 1)           AS pct_coleta_no_prazo,
       ROUND(100 * AVG(CASE WHEN status_entrega = 'ENTREGA REALIZADA DENTRO DO PRAZO' THEN 1
                            WHEN status_entrega = 'ENTREGA REALIZADA FORA DO PRAZO' THEN 0 END), 1)  AS pct_entrega_no_prazo
FROM vw_controle
GROUP BY sigla
ORDER BY pct_entrega_no_prazo ASC
LIMIT 3;

-- 3) O que o painel mostra por mês
SELECT ano_mes,
       COUNT(*) AS oms,
       ROUND(100 * AVG(CASE WHEN status_coleta = 'REALIZADA NO PRAZO' THEN 1
                            WHEN status_coleta = 'REALIZADA FORA DO PRAZO' THEN 0 END), 1)           AS pct_coleta_no_prazo,
       ROUND(100 * AVG(CASE WHEN status_entrega = 'ENTREGA REALIZADA DENTRO DO PRAZO' THEN 1
                            WHEN status_entrega = 'ENTREGA REALIZADA FORA DO PRAZO' THEN 0 END), 1)  AS pct_entrega_no_prazo
FROM vw_controle
GROUP BY ano_mes
ORDER BY ano_mes;

-- 4) A distribuição dos status de coleta e de entrega (o que a coluna STATUS mostra no CONTROLE)
SELECT 'coleta' AS tipo, status_coleta AS status, COUNT(*) AS oms FROM vw_controle GROUP BY status_coleta
UNION ALL
SELECT 'entrega', status_entrega, COUNT(*) FROM vw_controle GROUP BY status_entrega
ORDER BY tipo, oms DESC;

-- 5) Uma OM de exemplo, com tudo que o Excel calcula, lado a lado
SELECT om, origem, uf, sigla, data_solicitacao, prazo_coleta, previsao_coleta, data_efetiva_coleta, status_coleta,
       leadtime, previsao_entrega, data_efetiva_entrega, status_entrega, tempo_em_transito
FROM vw_controle
WHERE om = 9000001;