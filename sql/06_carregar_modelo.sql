-- Capítulo 2 (SQL), bloco 2: preenche o modelo limpo a partir das tabelas stg_.
-- A ordem importa: primeiro as tabelas "pai" (polo, cidade_atendida), depois as que dependem delas.
-- Cada comando é INSERT ... SELECT: lê de uma tabela, limpa e grava em outra.

USE logistica_reversa;

-- Polos: as siglas distintas
INSERT INTO polo (sigla)
SELECT DISTINCT TRIM(sigla) FROM stg_polos;

-- Cidades atendidas: monta a CHAVE (CIDADE|UF) como o Excel fazia
INSERT INTO cidade_atendida (chave, origem, uf, sigla, representante, modal)
SELECT CONCAT(UPPER(TRIM(origem)), '|', UPPER(TRIM(uf))),
       TRIM(origem), UPPER(TRIM(uf)), TRIM(sigla), TRIM(representante), TRIM(modal)
FROM stg_polos;

-- Prazos de trânsito e de coleta: o texto vira número
INSERT INTO leadtime (chave, transit_dias_uteis)
SELECT CONCAT(UPPER(TRIM(municipio)), '|', UPPER(TRIM(uf))), CAST(transit_dias_uteis AS UNSIGNED)
FROM stg_leadtime;

INSERT INTO prazo_coleta_especial (chave, prazo, motivo)
SELECT CONCAT(UPPER(TRIM(cidade)), '|', UPPER(TRIM(uf))), CAST(prazo AS UNSIGNED), motivo
FROM stg_prazos_coleta_especial;

-- Feriados: o texto 'aaaa-mm-dd' vira DATE
INSERT INTO feriado (data, nome, ambito)
SELECT STR_TO_DATE(data, '%Y-%m-%d'), feriado, ambito
FROM stg_feriados;

INSERT INTO ocorrencia (nome, status_coleta, status_embarque, status_entrega)
SELECT TRIM(ocorrencia), status_coleta, status_embarque, status_entrega
FROM stg_ocorrencias;

INSERT INTO excecao_origem (chave, motivo)
SELECT TRIM(chave), motivo FROM stg_excecoes;

INSERT INTO municipio (uf, cidade)
SELECT UPPER(TRIM(uf)), UPPER(TRIM(cidade)) FROM ref_municipios;

-- Calendário de 01/12/2025 a 31/12/2027.
-- WITH RECURSIVE cria uma lista de datas somando 1 dia por vez; a janela SUM() OVER vai acumulando os dias úteis.
INSERT INTO calendario (data, dia_semana, eh_util, seq_util)
WITH RECURSIVE datas AS (
    SELECT DATE '2025-12-01' AS dt
    UNION ALL
    SELECT dt + INTERVAL 1 DAY FROM datas WHERE dt < DATE '2027-12-31'
),
dias AS (
    SELECT dt,
           WEEKDAY(dt) + 1 AS dia_semana,
           CASE WHEN WEEKDAY(dt) < 5 AND dt NOT IN (SELECT data FROM feriado) THEN 1 ELSE 0 END AS eh_util
    FROM datas
)
SELECT dt, dia_semana, eh_util, SUM(eh_util) OVER (ORDER BY dt)
FROM dias;

-- OMs: a limpeza acontece aqui.
-- Cada data só é aceita se estiver no formato aaaa-mm-dd e dentro da janela de anos esperada (mesmas regras da aba QUALIDADE).
-- Datas absurdas (como 2301-03-15) ou em texto (como 13/02/206) viram NULL no modelo limpo,
-- mas continuam guardadas, intactas, em stg_controle.
INSERT INTO om (om, chave, origem, uf, qtd, data_disp_coleta, data_solicitacao, data_efetiva_coleta, dacte, ost,
                minuta_embarque, data_embarque, data_efetiva_entrega, ocorrencia, data_ocorrencia, observacoes,
                sigla_manual, prev_coleta_manual)
SELECT
    CAST(om AS UNSIGNED),
    CONCAT(UPPER(TRIM(origem)), '|', UPPER(TRIM(uf))),
    TRIM(origem),
    UPPER(TRIM(uf)),
    CAST(qtd AS UNSIGNED),
    CASE WHEN data_disp_coleta REGEXP '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' AND LEFT(data_disp_coleta, 4) BETWEEN '2025' AND '2027'
         THEN STR_TO_DATE(data_disp_coleta, '%Y-%m-%d') END,
    CASE WHEN data_solicitacao REGEXP '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' AND LEFT(data_solicitacao, 4) BETWEEN '2025' AND '2027'
         THEN STR_TO_DATE(data_solicitacao, '%Y-%m-%d') END,
    CASE WHEN data_efetiva_coleta REGEXP '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' AND LEFT(data_efetiva_coleta, 4) BETWEEN '2026' AND '2027'
         THEN STR_TO_DATE(data_efetiva_coleta, '%Y-%m-%d') END,
    dacte,
    ost,
    minuta_embarque,
    CASE WHEN data_embarque REGEXP '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' AND LEFT(data_embarque, 4) BETWEEN '2026' AND '2027'
         THEN STR_TO_DATE(data_embarque, '%Y-%m-%d') END,
    CASE WHEN data_efetiva_entrega REGEXP '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' AND LEFT(data_efetiva_entrega, 4) BETWEEN '2026' AND '2027'
         THEN STR_TO_DATE(data_efetiva_entrega, '%Y-%m-%d') END,
    TRIM(ocorrencia),
    CASE WHEN data_ocorrencia REGEXP '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' AND LEFT(data_ocorrencia, 4) BETWEEN '2025' AND '2027'
         THEN STR_TO_DATE(data_ocorrencia, '%Y-%m-%d') END,
    observacoes,
    sigla_manual,
    CASE WHEN prev_coleta_manual REGEXP '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' AND LEFT(prev_coleta_manual, 4) BETWEEN '2025' AND '2027'
         THEN STR_TO_DATE(prev_coleta_manual, '%Y-%m-%d') END
FROM stg_controle;

SELECT 'om' AS tabela, COUNT(*) AS linhas FROM om;