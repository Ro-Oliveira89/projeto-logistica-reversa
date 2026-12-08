-- Capítulo 2 (SQL), bloco 3: as colunas calculadas do CONTROLE, agora em duas VIEWs.
-- Uma VIEW é uma consulta com nome: parece uma tabela, mas calcula tudo na hora, sempre com os dados atuais.
--   vw_controle_base: junta as tabelas e calcula as datas previstas (usando o calendário).
--   vw_controle: em cima da base, calcula os status e os indicadores (0 ou 1) usados no painel.

USE logistica_reversa;

CREATE OR REPLACE VIEW vw_controle_base AS
SELECT
    o.om,
    o.origem,
    o.uf,
    o.qtd,
    o.data_disp_coleta,
    o.data_solicitacao,
    o.data_efetiva_coleta,
    o.data_embarque,
    o.data_efetiva_entrega,
    o.ocorrencia,
    COALESCE(o.sigla_manual, c.sigla)                    AS sigla,
    c.representante,
    COALESCE(pe.prazo, par.prazo_padrao)                 AS prazo_coleta,
    COALESCE(o.prev_coleta_manual, cp.data)              AS previsao_coleta,
    l.transit_dias_uteis                                 AS leadtime,
    ce.data                                              AS previsao_entrega,
    oc.status_coleta                                     AS status_imposto_coleta,
    oc.status_embarque                                   AS status_imposto_embarque,
    oc.status_entrega                                    AS status_imposto_entrega,
    par.margem_embarque,
    -- dias úteis entre a solicitação e a entrega, contando os dois extremos (como o NETWORKDAYS do Excel)
    CASE WHEN o.data_efetiva_entrega IS NULL THEN NULL
         WHEN o.data_efetiva_entrega >= o.data_solicitacao
              THEN ce2.seq_util - cs.seq_util + cs.eh_util
         ELSE -(cs.seq_util - ce2.seq_util + ce2.eh_util)
    END                                                  AS tempo_em_transito
FROM om o
JOIN cidade_atendida c           ON c.chave = o.chave
LEFT JOIN prazo_coleta_especial pe ON pe.chave = o.chave
LEFT JOIN leadtime l             ON l.chave = o.chave
LEFT JOIN ocorrencia oc          ON oc.nome = o.ocorrencia
CROSS JOIN (SELECT MAX(CASE WHEN nome = 'PRAZO_COLETA_PADRAO' THEN valor END)  AS prazo_padrao,
                   MAX(CASE WHEN nome = 'MARGEM_EMBARQUE_DIAS' THEN valor END) AS margem_embarque
            FROM parametro) par
LEFT JOIN calendario cs          ON cs.data = o.data_solicitacao
LEFT JOIN calendario cp          ON cp.seq_util = cs.seq_util + COALESCE(pe.prazo, par.prazo_padrao) AND cp.eh_util = 1
LEFT JOIN calendario ce          ON ce.seq_util = cs.seq_util + l.transit_dias_uteis AND ce.eh_util = 1
LEFT JOIN calendario ce2         ON ce2.data = o.data_efetiva_entrega;

CREATE OR REPLACE VIEW vw_controle AS
SELECT
    b.*,
    CASE WHEN b.status_imposto_coleta IS NOT NULL THEN b.status_imposto_coleta
         WHEN b.data_efetiva_coleta IS NULL THEN 'COLETA NÃO REALIZADA'
         WHEN b.data_efetiva_coleta <= b.previsao_coleta THEN 'REALIZADA NO PRAZO'
         ELSE 'REALIZADA FORA DO PRAZO'
    END AS status_coleta,
    CASE WHEN b.status_imposto_embarque IS NOT NULL THEN b.status_imposto_embarque
         WHEN b.data_embarque IS NULL THEN 'ATENÇÃO AGUARDANDO CONFIRMAÇÃO DE EMBARQUE'
         WHEN b.previsao_entrega IS NULL THEN 'SEM PREVISÃO - VERIFICAR LEADTIME'
         WHEN DATEDIFF(b.previsao_entrega, b.data_embarque) <= b.margem_embarque THEN 'EMBARQUE EXCEDE O PRAZO DE ENTREGA'
         ELSE 'ENTREGA SERÁ REALIZADA DENTRO DO PRAZO'
    END AS status_embarque,
    CASE WHEN b.status_imposto_entrega IS NOT NULL THEN b.status_imposto_entrega
         WHEN b.data_efetiva_entrega IS NULL THEN 'ENTREGA NÃO CONFIRMADA'
         WHEN b.previsao_entrega IS NULL THEN 'SEM PREVISÃO - VERIFICAR LEADTIME'
         WHEN b.data_efetiva_entrega <= b.previsao_entrega THEN 'ENTREGA REALIZADA DENTRO DO PRAZO'
         ELSE 'ENTREGA REALIZADA FORA DO PRAZO'
    END AS status_entrega,
    DATE_FORMAT(b.data_solicitacao, '%Y-%m') AS ano_mes
FROM vw_controle_base b;

SELECT COUNT(*) AS oms_na_view FROM vw_controle;