import pandas as pd
import pytest

from gerador.config import RAIZ, carregar_config
from pipeline.apoio import ler_apoio
from pipeline.calculos import calcular_controle, dias_uteis_inclusivos, somar_dias_uteis
from pipeline.indicadores import cartoes, por_mes, por_polo
from pipeline.leitura import ler_controle
from pipeline.limpeza import limpar_controle

FERIADOS = pd.Series(pd.to_datetime(["2026-02-16", "2026-02-17"]))


def _datas(*valores):
    return pd.Series(pd.to_datetime(list(valores)))


def test_somar_dias_uteis_simples():
    resultado = somar_dias_uteis(_datas("2026-01-05"), pd.Series([3]), FERIADOS)  # segunda-feira + 3
    assert resultado.iloc[0] == pd.Timestamp("2026-01-08")


def test_somar_dias_uteis_pula_o_carnaval():
    resultado = somar_dias_uteis(_datas("2026-02-13"), pd.Series([2]), FERIADOS)  # sexta-feira + 2
    assert resultado.iloc[0] == pd.Timestamp("2026-02-19")


def test_somar_dias_uteis_sem_data_fica_vazio():
    resultado = somar_dias_uteis(pd.Series([pd.NaT]), pd.Series([2]), FERIADOS)
    assert pd.isna(resultado.iloc[0])


def test_dias_uteis_inclusivos_conta_os_dois_extremos_e_fica_negativo_ao_contrario():
    a, b = _datas("2026-01-05"), _datas("2026-01-09")
    assert dias_uteis_inclusivos(a, b, FERIADOS).iloc[0] == 5
    assert dias_uteis_inclusivos(b, a, FERIADOS).iloc[0] == -5


@pytest.fixture(scope="module")
def controle():
    cfg = carregar_config()
    pasta = RAIZ / "data" / "synthetic"
    return calcular_controle(limpar_controle(ler_controle(pasta)), ler_apoio(pasta),
                             prazo_padrao=cfg["prazos"]["coleta_padrao_dias_uteis"],
                             margem_embarque=cfg["prazos"]["margem_embarque_dias"])


def test_cartoes_do_painel(controle):
    assert cartoes(controle) == {"oms": 2000, "pos": 14286, "pct_coletas_no_prazo": 87.7, "pct_entregas_no_prazo": 64.0,
                                 "coletas_pendentes": 43, "entregas_pendentes": 120, "oms_sem_previsao": 4}


def test_distribuicao_dos_status(controle):
    coleta = controle["status_coleta"].value_counts()
    entrega = controle["status_entrega"].value_counts()
    assert coleta["REALIZADA NO PRAZO"] == 1590 and coleta["REALIZADA FORA DO PRAZO"] == 222
    assert entrega["ENTREGA REALIZADA DENTRO DO PRAZO"] == 1107 and entrega["ENTREGA REALIZADA FORA DO PRAZO"] == 624


def test_pior_polo_e_o_polo_12(controle):
    pior = por_polo(controle).iloc[0]
    assert (pior["sigla"], pior["oms"], pior["pct_entrega_no_prazo"], pior["pct_coleta_no_prazo"]) == ("POLO_12", 257, 25.8, 91.7)


def test_setembro_tem_145_oms_e_81_4_de_entrega_no_prazo(controle):
    setembro = por_mes(controle).set_index("ano_mes").loc["2026-09"]
    assert setembro["oms"] == 145 and setembro["pct_entrega_no_prazo"] == 81.4


def test_om_de_exemplo(controle):
    om = controle[controle["om"] == 9000001].iloc[0]
    assert om["previsao_coleta"] == pd.Timestamp("2026-01-07")
    assert om["previsao_entrega"] == pd.Timestamp("2026-01-09")
    assert om["tempo_em_transito"] == 8
    assert om["status_entrega"] == "ENTREGA REALIZADA FORA DO PRAZO"


def test_data_de_embarque_absurda_vira_aguardando_confirmacao(controle):
    # as OMs com embarque 2301-03-15 (descartado na limpeza) ficam como o SQL: embarque não confirmado
    om = controle[controle["om"] == 9000003].iloc[0]
    assert om["status_embarque"] == "ATENÇÃO AGUARDANDO CONFIRMAÇÃO DE EMBARQUE"


def test_cidades_sem_prazo_ficam_sem_previsao(controle):
    sem_leadtime = controle[controle["leadtime"].isna()]
    assert len(sem_leadtime) == 4
    assert sem_leadtime["previsao_entrega"].isna().all()