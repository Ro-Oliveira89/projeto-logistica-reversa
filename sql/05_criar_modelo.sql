-- Capítulo 2 (SQL), bloco 2: o modelo relacional limpo.
-- As tabelas stg_ (texto cru) ficam como estão. Aqui nascem as tabelas "de verdade":
-- tipos corretos (DATE, INT), chave primária em cada uma e chaves estrangeiras ligando as tabelas.

USE logistica_reversa;

-- 1) Os polos (14 siglas)
CREATE TABLE polo (
    sigla  VARCHAR(30) NOT NULL,
    CONSTRAINT pk_polo PRIMARY KEY (sigla)
);

-- 2) As cidades atendidas: cada uma pertence a um polo (era a aba POLOS do Excel)
CREATE TABLE cidade_atendida (
    chave          VARCHAR(150) NOT NULL,   -- CIDADE|UF em maiúsculas, a mesma CHAVE do Excel
    origem         VARCHAR(100) NOT NULL,
    uf             CHAR(2)      NOT NULL,
    sigla          VARCHAR(30)  NOT NULL,
    representante  VARCHAR(50)  NOT NULL,
    modal          VARCHAR(50)  NOT NULL,
    CONSTRAINT pk_cidade_atendida PRIMARY KEY (chave),
    CONSTRAINT fk_cidade_polo FOREIGN KEY (sigla) REFERENCES polo (sigla)
);

-- 3) Prazo de trânsito de cada cidade (aba LEADTIME). Falta de propósito em 2 cidades (falha Q13).
CREATE TABLE leadtime (
    chave               VARCHAR(150)     NOT NULL,
    transit_dias_uteis  TINYINT UNSIGNED NOT NULL,
    CONSTRAINT pk_leadtime PRIMARY KEY (chave),
    CONSTRAINT fk_leadtime_cidade FOREIGN KEY (chave) REFERENCES cidade_atendida (chave)
);

-- 4) Cidades com prazo de coleta maior que o padrão
CREATE TABLE prazo_coleta_especial (
    chave   VARCHAR(150)     NOT NULL,
    prazo   TINYINT UNSIGNED NOT NULL,
    motivo  VARCHAR(200),
    CONSTRAINT pk_prazo_coleta_especial PRIMARY KEY (chave),
    CONSTRAINT fk_prazo_cidade FOREIGN KEY (chave) REFERENCES cidade_atendida (chave)
);

-- 5) Feriados
CREATE TABLE feriado (
    data    DATE         NOT NULL,
    nome    VARCHAR(100) NOT NULL,
    ambito  VARCHAR(50)  NOT NULL,
    CONSTRAINT pk_feriado PRIMARY KEY (data)
);

-- 6) Ocorrências, e o status que algumas impõem (vazio = não altera o status calculado)
CREATE TABLE ocorrencia (
    nome             VARCHAR(100) NOT NULL,
    status_coleta    VARCHAR(100),
    status_embarque  VARCHAR(100),
    status_entrega   VARCHAR(100),
    CONSTRAINT pk_ocorrencia PRIMARY KEY (nome)
);

-- 7) Origens fora da base de municípios, documentadas como exceção
CREATE TABLE excecao_origem (
    chave   VARCHAR(150) NOT NULL,
    motivo  VARCHAR(200) NOT NULL,
    CONSTRAINT pk_excecao_origem PRIMARY KEY (chave),
    CONSTRAINT fk_excecao_cidade FOREIGN KEY (chave) REFERENCES cidade_atendida (chave)
);

-- 8) Lista pública de municípios (a chave é o par UF + cidade)
CREATE TABLE municipio (
    uf      CHAR(2)      NOT NULL,
    cidade  VARCHAR(100) NOT NULL,
    CONSTRAINT pk_municipio PRIMARY KEY (uf, cidade)
);

-- 9) Calendário: um dia por linha, com a contagem acumulada de dias úteis.
--    É assim que o SQL faz o que o DIATRABALHO do Excel faz.
CREATE TABLE calendario (
    data        DATE    NOT NULL,
    dia_semana  TINYINT NOT NULL,   -- 1 = segunda-feira ... 7 = domingo
    eh_util     TINYINT NOT NULL,   -- 1 = dia útil, 0 = fim de semana ou feriado
    seq_util    INT     NOT NULL,   -- quantos dias úteis existem até esta data
    CONSTRAINT pk_calendario PRIMARY KEY (data)
);

-- 10) As OMs, já com tipos corretos (era a tabela tbl_Controle, só as colunas digitadas)
CREATE TABLE om (
    om                    INT UNSIGNED NOT NULL,
    chave                 VARCHAR(150) NOT NULL,
    origem                VARCHAR(100) NOT NULL,
    uf                    CHAR(2)      NOT NULL,
    qtd                   INT UNSIGNED,
    data_disp_coleta      DATE,
    data_solicitacao      DATE         NOT NULL,
    data_efetiva_coleta   DATE,
    dacte                 VARCHAR(50),
    ost                   VARCHAR(50),
    minuta_embarque       VARCHAR(50),
    data_embarque         DATE,
    data_efetiva_entrega  DATE,
    ocorrencia            VARCHAR(100),
    data_ocorrencia       DATE,
    observacoes           VARCHAR(200),
    sigla_manual          VARCHAR(30),
    prev_coleta_manual    DATE,
    CONSTRAINT pk_om PRIMARY KEY (om),
    CONSTRAINT fk_om_cidade FOREIGN KEY (chave) REFERENCES cidade_atendida (chave),
    CONSTRAINT fk_om_ocorrencia FOREIGN KEY (ocorrencia) REFERENCES ocorrencia (nome),
    CONSTRAINT fk_om_polo_manual FOREIGN KEY (sigla_manual) REFERENCES polo (sigla)
);

CREATE INDEX ix_om_solicitacao ON om (data_solicitacao);

SHOW TABLES;