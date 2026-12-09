-- Capítulo 2 (SQL), bloco 5: as perguntas de negócio do painel, e mais algumas que o Excel não responde sozinho.
-- Usa funções de janela (RANK, LAG, SUM OVER), que calculam "olhando" as outras linhas sem juntá-las.

USE logistica_reversa;

-- PERGUNTA 1: Quais polos entregam pior? (ranking do pior para o melhor, e a distância até a média geral)
WITH por_polo AS (
    SELECT sigla,
           COUNT(*) AS oms,
           SUM(status_entrega = 'ENTREGA REALIZADA DENTRO DO PRAZO') AS entregas_no_prazo,
           SUM(status_entrega IN ('ENTREGA REALIZADA DENTRO DO PRAZO', 'ENTREGA REALIZADA FORA DO PRAZO')) AS entregas_avaliadas
    FROM vw_controle
    GROUP BY sigla
)
SELECT sigla,
       oms,
       ROUND(100 * entregas_no_prazo / entregas_avaliadas, 1) AS pct_entrega_no_prazo,
       RANK() OVER (ORDER BY entregas_no_prazo / entregas_avaliadas) AS posicao_do_pior,
       ROUND(100 * entregas_no_prazo / entregas_avaliadas
             - 100 * SUM(entregas_no_prazo) OVER () / SUM(entregas_avaliadas) OVER (), 1) AS pontos_vs_media_geral
FROM por_polo
ORDER BY posicao_do_pior;

-- PERGUNTA 2: A entrega no prazo está melhorando ou piorando? (cada mês contra o mês anterior)
WITH mensal AS (
    SELECT ano_mes,
           COUNT(*) AS oms,
           SUM(status_entrega = 'ENTREGA REALIZADA DENTRO DO PRAZO')
             / SUM(status_entrega IN ('ENTREGA REALIZADA DENTRO DO PRAZO', 'ENTREGA REALIZADA FORA DO PRAZO')) AS pct
    FROM vw_controle
    GROUP BY ano_mes
)
SELECT ano_mes,
       oms,
       ROUND(100 * pct, 1) AS pct_entrega_no_prazo,
       ROUND(100 * (pct - LAG(pct) OVER (ORDER BY ano_mes)), 1) AS variacao_em_pontos
FROM mensal
ORDER BY ano_mes;

-- PERGUNTA 3: As coletas pendentes estão atrasadas há quanto tempo? (em dias úteis, até a data do último relatório)
SELECT CASE WHEN dias_uteis_de_atraso <= 2  THEN '1. até 2 dias úteis'
            WHEN dias_uteis_de_atraso <= 10 THEN '2. de 3 a 10 dias úteis'
            WHEN dias_uteis_de_atraso <= 30 THEN '3. de 11 a 30 dias úteis'
            ELSE '4. mais de 30 dias úteis'
       END AS faixa_de_atraso,
       COUNT(*) AS coletas_pendentes
FROM (
    SELECT cc.seq_util - cp.seq_util AS dias_uteis_de_atraso
    FROM vw_controle v
    JOIN calendario cp ON cp.data = v.previsao_coleta
    JOIN calendario cc ON cc.data = (SELECT MAX(data_solicitacao) FROM om)
    WHERE v.status_coleta = 'COLETA NÃO REALIZADA'
) atrasos
GROUP BY faixa_de_atraso
ORDER BY faixa_de_atraso;

-- PERGUNTA 3b: as 5 mais críticas, para a operação cobrar primeiro
SELECT v.om, v.sigla, v.origem, v.uf, v.data_solicitacao, v.previsao_coleta,
       cc.seq_util - cp.seq_util AS dias_uteis_de_atraso
FROM vw_controle v
JOIN calendario cp ON cp.data = v.previsao_coleta
JOIN calendario cc ON cc.data = (SELECT MAX(data_solicitacao) FROM om)
WHERE v.status_coleta = 'COLETA NÃO REALIZADA'
ORDER BY dias_uteis_de_atraso DESC, v.om
LIMIT 5;

-- PERGUNTA 4: Os atrasos de entrega estão concentrados? (as 10 cidades com mais entregas fora do prazo, e o acumulado)
WITH por_cidade AS (
    SELECT origem, uf, COUNT(*) AS entregas_fora_do_prazo
    FROM vw_controle
    WHERE status_entrega = 'ENTREGA REALIZADA FORA DO PRAZO'
    GROUP BY origem, uf
)
SELECT origem, uf, entregas_fora_do_prazo,
       ROUND(100 * entregas_fora_do_prazo / SUM(entregas_fora_do_prazo) OVER (), 1) AS pct_do_total,
       ROUND(100 * SUM(entregas_fora_do_prazo) OVER (ORDER BY entregas_fora_do_prazo DESC, origem
                                                      ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
             / SUM(entregas_fora_do_prazo) OVER (), 1) AS pct_acumulado
FROM por_cidade
ORDER BY entregas_fora_do_prazo DESC, origem
LIMIT 10;