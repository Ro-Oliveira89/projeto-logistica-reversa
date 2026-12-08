-- Capítulo 2 (SQL), bloco 2: conferência do modelo limpo.

USE logistica_reversa;

-- 1) Quantas linhas em cada tabela? (esperado: 14, 100, 98, 4, 17, 21, 5, 5574, 761 e 2000)
SELECT 'polo' AS tabela, COUNT(*) AS linhas FROM polo
UNION ALL SELECT 'cidade_atendida', COUNT(*) FROM cidade_atendida
UNION ALL SELECT 'leadtime', COUNT(*) FROM leadtime
UNION ALL SELECT 'prazo_coleta_especial', COUNT(*) FROM prazo_coleta_especial
UNION ALL SELECT 'feriado', COUNT(*) FROM feriado
UNION ALL SELECT 'ocorrencia', COUNT(*) FROM ocorrencia
UNION ALL SELECT 'excecao_origem', COUNT(*) FROM excecao_origem
UNION ALL SELECT 'municipio', COUNT(*) FROM municipio
UNION ALL SELECT 'calendario', COUNT(*) FROM calendario
UNION ALL SELECT 'om', COUNT(*) FROM om;

-- 2) A limpeza das datas: quantas foram descartadas por serem absurdas ou estarem em texto?
--    Esperado: só a data de embarque perde valores (5, a mesma falha Q03 do Excel e do Python).
SELECT 'data_solicitacao' AS coluna, SUM(s.data_solicitacao IS NOT NULL) AS no_arquivo, SUM(o.data_solicitacao IS NOT NULL) AS convertidas,
       SUM(s.data_solicitacao IS NOT NULL) - SUM(o.data_solicitacao IS NOT NULL) AS descartadas
FROM stg_controle s JOIN om o ON o.om = CAST(s.om AS UNSIGNED)
UNION ALL
SELECT 'data_disp_coleta', SUM(s.data_disp_coleta IS NOT NULL), SUM(o.data_disp_coleta IS NOT NULL),
       SUM(s.data_disp_coleta IS NOT NULL) - SUM(o.data_disp_coleta IS NOT NULL)
FROM stg_controle s JOIN om o ON o.om = CAST(s.om AS UNSIGNED)
UNION ALL
SELECT 'data_efetiva_coleta', SUM(s.data_efetiva_coleta IS NOT NULL), SUM(o.data_efetiva_coleta IS NOT NULL),
       SUM(s.data_efetiva_coleta IS NOT NULL) - SUM(o.data_efetiva_coleta IS NOT NULL)
FROM stg_controle s JOIN om o ON o.om = CAST(s.om AS UNSIGNED)
UNION ALL
SELECT 'data_embarque', SUM(s.data_embarque IS NOT NULL), SUM(o.data_embarque IS NOT NULL),
       SUM(s.data_embarque IS NOT NULL) - SUM(o.data_embarque IS NOT NULL)
FROM stg_controle s JOIN om o ON o.om = CAST(s.om AS UNSIGNED)
UNION ALL
SELECT 'data_efetiva_entrega', SUM(s.data_efetiva_entrega IS NOT NULL), SUM(o.data_efetiva_entrega IS NOT NULL),
       SUM(s.data_efetiva_entrega IS NOT NULL) - SUM(o.data_efetiva_entrega IS NOT NULL)
FROM stg_controle s JOIN om o ON o.om = CAST(s.om AS UNSIGNED);

-- 3) O calendário faz o papel do DIATRABALHO. Solicitação em 05/01/2026 (segunda-feira):
--    as cidades de prazo especial devem dar 08/01 (prazo 3), 09/01 (prazo 4) e 12/01 (prazo 5).
SELECT p.chave, p.prazo, c2.data AS previsao_de_coleta
FROM prazo_coleta_especial p
JOIN calendario c1 ON c1.data = '2026-01-05'
JOIN calendario c2 ON c2.seq_util = c1.seq_util + p.prazo AND c2.eh_util = 1
ORDER BY p.prazo, p.chave;

-- 4) O calendário respeita os feriados: sexta 13/02/2026 mais 2 dias úteis pula o Carnaval (16 e 17/02).
--    Esperado: 19/02/2026.
SELECT c2.data AS dois_dias_uteis_depois_de_13_02
FROM calendario c1
JOIN calendario c2 ON c2.seq_util = c1.seq_util + 2 AND c2.eh_util = 1
WHERE c1.data = '2026-02-13';

-- 5) Um JOIN de verdade: OMs por polo. COALESCE usa o polo digitado à mão (sigla_manual) quando existe.
SELECT COALESCE(o.sigla_manual, c.sigla) AS polo, COUNT(*) AS oms
FROM om o
JOIN cidade_atendida c ON c.chave = o.chave
GROUP BY COALESCE(o.sigla_manual, c.sigla)
ORDER BY oms DESC;