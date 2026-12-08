-- Capítulo 2 (SQL), bloco 1: cria o banco de dados do projeto.
-- Pode ser executado de novo: apaga o banco anterior e começa do zero.

DROP DATABASE IF EXISTS logistica_reversa;
CREATE DATABASE logistica_reversa CHARACTER SET utf8mb4;
USE logistica_reversa;

SELECT DATABASE() AS banco_ativo, VERSION() AS versao_do_servidor;