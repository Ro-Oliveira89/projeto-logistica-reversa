import pandas as pd
import pytest

from gerador.config import RAIZ, carregar_config
from pipeline.apoio import ler_apoio
from pipeline.calculos import calcular_controle
from pipeline.estatistica import (ajuste_de_holm, atrasos_em_dias_uteis, cobertura_por_mes, comparar_atraso_do_polo,
                                  comparar_polos, descritivas, intervalo_wilson, qui_quadrado_entre_polos,
                                  tempo_em_transito_valido)
from pipeline.leitura import ler_controle
from pipeline.limpeza import limpar_controle


def test_intervalo_de_wilson_conhecido():
    inferior, superior = intervalo_wilson(57, 221)
    assert round(100 * inferior, 1) == 20.5 and round(100 * superior, 1) == 31.9


def test_intervalo_de_wilson_nunca_sai_de_zero_a_um():
    inferior, superior = intervalo_wilson(0, 10)
    assert inferior == pytest.approx(0, abs=1e-12) and 0 < superior < 1
    inferior, superior = intervalo_wilson(10, 10)
    assert 0 < inferior < 1 and superior == pytest.approx(1, abs=1e-12)
    assert pd.isna(intervalo_wilson(0, 0)[0])


def test_ajuste_de_holm():
    assert ajuste_de_holm([0.01, 0.04, 0.03]) == pytest.approx([0.03, 0.06, 0.06])
    assert ajuste_de_holm([0.5, 0.9]) == pytest.approx([1.0, 1.0])


@pytest.fixture(scope="module")
def dados():
    cfg = carregar_config()
    pasta = RAIZ / "data" / "synthetic"
    apoio = ler_apoio(pasta)
    controle = calcular_controle(limpar_controle(ler_controle(pasta)), apoio,
                                 cfg["prazos"]["coleta_padrao_dias_uteis"], cfg["prazos"]["margem_embarque_dias"])
    return controle, apoio


def test_tempo_em_transito_exclui_datas_inconsistentes(dados):
    controle, _ = dados
    tempo, excluidos = tempo_em_transito_valido(controle)
    resumo = descritivas(tempo)
    assert excluidos == 2
    assert (resumo["n"], resumo["mediana"], resumo["p90"], resumo["minimo"], resumo["maximo"]) == (1867, 8.0, 13.0, 2.0, 41.0)


def test_polos_significativamente_piores_e_melhores(dados):
    controle, _ = dados
    polos = comparar_polos(controle).set_index("sigla")
    assert len(polos) == 14
    assert set(polos.index[polos["conclusao"] == "pior que os demais"]) == {"POLO_12", "POLO_07", "POLO_04", "POLO_08"}
    assert set(polos.index[polos["conclusao"] == "melhor que os demais"]) == {"POLO_01", "POLO_13", "POLO_11", "POLO_03"}
    assert (polos["conclusao"] == "sem diferença comprovada").sum() == 6
    assert polos.loc["POLO_12", "p_ajustado"] < 1e-30
    assert (polos["p_ajustado"] >= polos["p_valor"]).all()  # a correção nunca diminui o p-valor


def test_teste_global_rejeita_a_igualdade_entre_polos(dados):
    controle, _ = dados
    teste = qui_quadrado_entre_polos(controle)
    assert teste["graus_de_liberdade"] == 13 and round(teste["qui_quadrado"], 1) == 446.2
    assert teste["p_valor"] < 1e-50


def test_atraso_do_polo_12_e_maior(dados):
    controle, apoio = dados
    atrasos = atrasos_em_dias_uteis(controle, apoio["feriados"])
    assert len(atrasos) == 624 and atrasos["atraso"].median() == 3
    comparacao = comparar_atraso_do_polo(atrasos, "POLO_12")
    assert (comparacao["mediana_polo"], comparacao["mediana_demais"]) == (5.0, 2.0)
    assert comparacao["p_valor"] < 1e-10


def test_setembro_tem_pouca_entrega_registrada(dados):
    controle, _ = dados
    setembro = cobertura_por_mes(controle).set_index("ano_mes").loc["2026-09"]
    assert (setembro["oms"], setembro["com_entrega"]) == (145, 63)
    assert round(setembro["pct_com_entrega"], 1) == 43.4 and round(setembro["pct_entrega_no_prazo"], 1) == 81.4