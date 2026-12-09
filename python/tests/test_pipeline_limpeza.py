import pandas as pd
import pytest

from gerador.config import RAIZ
from pipeline.leitura import ler_controle
from pipeline.limpeza import JANELAS_DE_DATA, converter_data, limpar_controle, resumo_da_limpeza


def _datas(*valores):
    return pd.Series(list(valores), dtype="string")


def test_data_valida_vira_data():
    resultado = converter_data(_datas("2026-03-10"), 2026, 2027)
    assert resultado.iloc[0] == pd.Timestamp("2026-03-10")


def test_ano_fora_da_janela_vira_ausente():
    assert pd.isna(converter_data(_datas("2301-03-15"), 2026, 2027).iloc[0])
    assert pd.isna(converter_data(_datas("2025-12-31"), 2026, 2027).iloc[0])


def test_texto_fora_do_formato_vira_ausente():
    assert pd.isna(converter_data(_datas("13/02/206"), 2026, 2027).iloc[0])
    assert pd.isna(converter_data(_datas("05/05/026"), 2026, 2027).iloc[0])


def test_vazio_vira_ausente():
    assert pd.isna(converter_data(pd.Series([pd.NA, ""], dtype="string"), 2026, 2027)).all()


@pytest.fixture(scope="module")
def dados():
    bruto = ler_controle(RAIZ / "data" / "synthetic")
    return bruto, limpar_controle(bruto)


def test_nenhuma_om_se_perde_na_limpeza(dados):
    bruto, limpo = dados
    assert len(bruto) == len(limpo) == 2000
    assert limpo["om"].is_unique


def test_nomes_de_coluna_iguais_aos_do_banco(dados):
    bruto, limpo = dados
    assert list(limpo.columns[:3]) == ["om", "chave", "origem"]
    assert "data_solicitacao" in limpo and "prev_coleta_manual" in limpo
    assert set(JANELAS_DE_DATA) <= set(limpo.columns)


def test_so_a_data_de_embarque_perde_valores(dados):
    bruto, limpo = dados
    resumo = resumo_da_limpeza(bruto, limpo).set_index("coluna")["descartadas"]
    assert resumo["data_embarque"] == 5
    assert resumo.drop("data_embarque").sum() == 0


def test_quantidade_vazia_e_zero_viram_valores_diferentes(dados):
    _, limpo = dados
    assert limpo["qtd"].isna().sum() == 11
    assert (limpo["qtd"] == 0).sum() == 422


def test_uf_sem_espacos_e_com_doze_valores(dados):
    _, limpo = dados
    assert limpo["uf"].nunique() == 12
    assert (limpo["uf"] == limpo["uf"].str.strip()).all()
    assert limpo["uf"].value_counts().iloc[0] == 614


def test_chave_no_formato_cidade_barra_uf(dados):
    _, limpo = dados
    assert limpo["chave"].str.fullmatch(r"[^|]+\|[A-Z]{2}").all()