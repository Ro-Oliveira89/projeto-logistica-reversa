-- Capítulo 2 (SQL), bloco 1: tabelas de "staging" (stg_).
-- Cópia fiel dos arquivos CSV: tudo como texto, inclusive datas e quantidades,
-- porque os dados têm falhas de propósito (datas absurdas, espaços, valores vazios).
-- A limpeza e a conversão de tipos vêm no bloco 2.

USE logistica_reversa;

CREATE TABLE stg_controle (
    om                    VARCHAR(20),
    origem                VARCHAR(100),
    uf                    VARCHAR(10),
    qtd                   VARCHAR(20),
    data_disp_coleta      VARCHAR(30),
    data_solicitacao      VARCHAR(30),
    data_efetiva_coleta   VARCHAR(30),
    dacte                 VARCHAR(50),
    ost                   VARCHAR(50),
    minuta_embarque       VARCHAR(50),
    data_embarque         VARCHAR(30),
    data_efetiva_entrega  VARCHAR(30),
    ocorrencia            VARCHAR(100),
    data_ocorrencia       VARCHAR(30),
    observacoes           VARCHAR(200),
    sigla_manual          VARCHAR(30),
    prev_coleta_manual    VARCHAR(30)
);

CREATE TABLE stg_polos (
    origem         VARCHAR(100),
    uf             VARCHAR(10),
    sigla          VARCHAR(30),
    representante  VARCHAR(50),
    modal          VARCHAR(50)
);

CREATE TABLE stg_leadtime (
    municipio           VARCHAR(100),
    uf                  VARCHAR(10),
    transit_dias_uteis  VARCHAR(10),
    observacoes         VARCHAR(200)
);

CREATE TABLE stg_prazos_coleta_especial (
    cidade  VARCHAR(100),
    uf      VARCHAR(10),
    prazo   VARCHAR(10),
    motivo  VARCHAR(200)
);

CREATE TABLE stg_feriados (
    data     VARCHAR(30),
    feriado  VARCHAR(100),
    ambito   VARCHAR(50)
);

CREATE TABLE stg_ocorrencias (
    ocorrencia       VARCHAR(100),
    status_coleta    VARCHAR(100),
    status_embarque  VARCHAR(100),
    status_entrega   VARCHAR(100)
);

CREATE TABLE stg_excecoes (
    chave   VARCHAR(150),
    motivo  VARCHAR(200)
);

CREATE TABLE stg_falhas_injetadas (
    codigo     VARCHAR(30),
    descricao  VARCHAR(200),
    injetado   VARCHAR(10),
    medido     VARCHAR(10)
);

CREATE TABLE ref_municipios (
    uf      VARCHAR(10),
    cidade  VARCHAR(100)
);

SHOW TABLES;