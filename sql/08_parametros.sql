-- Capítulo 2 (SQL), bloco 3: parâmetros do controle (a aba PARÂMETROS do Excel, B4 e B5).
-- As regras ficam numa tabela, não escondidas dentro das consultas.

USE logistica_reversa;

CREATE TABLE parametro (
    nome   VARCHAR(50) NOT NULL,
    valor  INT         NOT NULL,
    CONSTRAINT pk_parametro PRIMARY KEY (nome)
);

INSERT INTO parametro (nome, valor) VALUES
    ('PRAZO_COLETA_PADRAO', 2),
    ('MARGEM_EMBARQUE_DIAS', 2);

SELECT * FROM parametro;