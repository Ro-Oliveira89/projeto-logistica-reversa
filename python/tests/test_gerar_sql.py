import csv

import pytest

from gerar_sql import TABELAS, gerar, inserts, ler_csv, valor_sql
from gerador.config import RAIZ


def test_valor_sql_vazio_vira_null():
    assert valor_sql("") == "NULL"


def test_valor_sql_protege_aspas_e_barras():
    assert valor_sql("D'AVILA") == "'D''AVILA'"
    assert valor_sql("a\\b") == "'a\\\\b'"
    assert valor_sql("SÃO PAULO") == "'SÃO PAULO'"


def test_inserts_divide_em_lotes():
    linhas = [[str(i), "x"] for i in range(1200)]
    comandos = inserts("tabela", ["a", "b"], linhas, tamanho_do_lote=500)
    assert comandos.count("INSERT INTO tabela") == 3
    assert comandos.count("('") == 1200


@pytest.fixture(scope="module")
def resultado(tmp_path_factory):
    destino = tmp_path_factory.mktemp("sql") / "03_carga.sql"
    contagem = gerar(RAIZ / "data" / "synthetic", RAIZ / "data" / "reference" / "municipios.xlsx", destino)
    return contagem, destino.read_text(encoding="utf-8")


def test_uma_tabela_para_cada_arquivo_mais_municipios(resultado):
    contagem, _ = resultado
    assert set(contagem) == {tabela for tabela, _ in TABELAS.values()} | {"ref_municipios"}


def test_linhas_carregadas_batem_com_os_csv(resultado):
    contagem, _ = resultado
    for arquivo, (tabela, _) in TABELAS.items():
        assert contagem[tabela] == len(ler_csv(RAIZ / "data" / "synthetic" / f"{arquivo}.csv"))
    assert contagem["stg_controle"] == 2000


def test_script_limpa_a_tabela_antes_de_carregar(resultado):
    contagem, texto = resultado
    for tabela in contagem:
        assert f"TRUNCATE TABLE {tabela};" in texto
    assert texto.startswith("-- Gerado por")
    assert "SET NAMES utf8mb4;" in texto


def test_valores_vazios_viram_null_e_nao_texto_vazio(resultado):
    _, texto = resultado
    assert ", ''," not in texto and ", '')" not in texto and "('', " not in texto


def test_csv_tem_o_numero_de_colunas_esperado():
    for arquivo, (_, colunas) in TABELAS.items():
        with open(RAIZ / "data" / "synthetic" / f"{arquivo}.csv", encoding="utf-8-sig", newline="") as f:
            assert len(next(csv.reader(f))) == len(colunas)