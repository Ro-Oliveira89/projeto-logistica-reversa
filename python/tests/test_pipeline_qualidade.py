import pandas as pd
import pytest

from gerador.config import RAIZ, carregar_config
from pipeline.qualidade import VERIFICACOES, carregar_contexto, executar_verificacoes

ESPERADO = {"Q01": 0, "Q02": 0, "Q03": 5, "Q04": 0, "Q05": 66, "Q06": 3, "Q07": 5, "Q08": 2, "Q09": 88, "Q10": 7, "Q11": 24,
            "Q12": 0, "Q13": 4, "Q14": 0, "Q15": 11, "Q16": 422, "Q17": 21, "Q18": 0, "Q19": 0, "Q20": 0, "Q21": 0}


@pytest.fixture(scope="module")
def contexto():
    cfg = carregar_config()
    return carregar_contexto(RAIZ / "data" / "synthetic", RAIZ / "data" / "reference" / "municipios.xlsx",
                             cfg["prazos"]["coleta_padrao_dias_uteis"], cfg["prazos"]["margem_embarque_dias"])


def _contagens(contexto) -> dict:
    resultado = executar_verificacoes(contexto)
    return dict(zip(resultado["codigo"], resultado["oms_afetadas"]))


def _com_alteracao(contexto, om: str, coluna: str, valor: str):
    """Cria um problema de propósito: muda uma célula do dado cru e refaz todo o caminho."""
    bruto = contexto.bruto.copy()
    bruto.loc[bruto["om"] == om, coluna] = valor
    return contexto.com_bruto(bruto)


def test_sao_21_verificacoes_na_ordem(contexto):
    assert list(VERIFICACOES) == [f"Q{i:02d}" for i in range(1, 22)]
    assert len(executar_verificacoes(contexto)) == 21


def test_os_21_numeros_sao_os_do_excel_e_do_sql(contexto):
    assert _contagens(contexto) == ESPERADO


def test_situacao_sem_problemas_novos(contexto):
    resultado = executar_verificacoes(contexto)
    assert (resultado["situacao"] == "NOVO").sum() == 0
    assert (resultado["situacao"] == "LEGADO").sum() == 12
    assert (resultado["situacao"] == "OK").sum() == 9


def test_coleta_antes_da_solicitacao_vira_problema_novo(contexto):
    alterado = _com_alteracao(contexto, "9000001", "data_efetiva_coleta", "2026-01-01")
    resultado = executar_verificacoes(alterado).set_index("codigo")
    assert resultado.loc["Q05", "oms_afetadas"] == 67 and resultado.loc["Q05", "situacao"] == "NOVO"
    assert (resultado["situacao"] == "NOVO").sum() == 1


def test_data_de_embarque_em_texto_aumenta_a_q03(contexto):
    alterado = _com_alteracao(contexto, "9000002", "data_embarque", "ontem")
    assert _contagens(alterado)["Q03"] == 6


def test_solicitacao_vazia_aumenta_a_q01(contexto):
    alterado = _com_alteracao(contexto, "9000002", "data_solicitacao", "")
    assert _contagens(alterado)["Q01"] == 1


def test_om_duplicada_aumenta_a_q12(contexto):
    bruto = pd.concat([contexto.bruto, contexto.bruto.iloc[[0]]], ignore_index=True)
    contagens = _contagens(contexto.com_bruto(bruto))
    assert contagens["Q12"] == 2 and contagens["Q20"] == 0


def test_cidade_inexistente_dispara_a_q14_e_a_q18(contexto):
    alterado = _com_alteracao(contexto, "9000002", "origem", "CIDADE QUE NAO EXISTE")
    contagens = _contagens(alterado)
    assert contagens["Q14"] == 1 and contagens["Q18"] == 1


def test_ocorrencia_inventada_dispara_a_q19(contexto):
    alterado = _com_alteracao(contexto, "9000002", "ocorrencia", "OCORRENCIA INVENTADA")
    assert _contagens(alterado)["Q19"] == 1


def test_qtd_vazia_e_dacte_vazio(contexto):
    alterado = _com_alteracao(contexto, "9000001", "qtd", "")
    assert _contagens(alterado)["Q15"] == 12
    # a OM 9000001 tem entrega registrada: sem DACTE, a Q17 sobe
    alterado = _com_alteracao(contexto, "9000001", "dacte", "")
    assert _contagens(alterado)["Q17"] == 22