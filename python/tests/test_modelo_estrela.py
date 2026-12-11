import pandas as pd
import pytest

from gerador.config import RAIZ, carregar_config
from pipeline.apoio import ler_apoio
from pipeline.calculos import calcular_controle
from pipeline.leitura import ler_controle, ler_csv_como_texto
from pipeline.limpeza import limpar_controle
from pipeline.modelo_estrela import (SEM_OCORRENCIA, exportar_modelo, montar_dim_calendario, montar_dim_cidade,
                                     montar_dim_ocorrencia, montar_dim_polo, montar_fato)


@pytest.fixture(scope="module")
def modelo():
    cfg = carregar_config()
    pasta = RAIZ / "data" / "synthetic"
    apoio = ler_apoio(pasta)
    limpo = limpar_controle(ler_controle(pasta))
    controle = calcular_controle(limpo, apoio, cfg["prazos"]["coleta_padrao_dias_uteis"], cfg["prazos"]["margem_embarque_dias"])
    calendario = montar_dim_calendario(ler_csv_como_texto(pasta / "feriados.csv"))
    cidade = montar_dim_cidade(apoio)
    return {"fato_om": montar_fato(controle, limpo, calendario), "dim_calendario": calendario, "dim_cidade": cidade,
            "dim_polo": montar_dim_polo(cidade, controle), "dim_ocorrencia": montar_dim_ocorrencia(apoio)}


def test_contagem_de_linhas(modelo):
    assert {nome: len(t) for nome, t in modelo.items()} == {"fato_om": 2000, "dim_calendario": 1095, "dim_cidade": 100,
                                                            "dim_polo": 14, "dim_ocorrencia": 22}


def test_chaves_das_dimensoes_sao_unicas(modelo):
    assert modelo["fato_om"]["om"].is_unique
    assert modelo["dim_calendario"]["data"].is_unique
    assert modelo["dim_cidade"]["chave_cidade"].is_unique
    assert modelo["dim_polo"]["sigla"].is_unique
    assert modelo["dim_ocorrencia"]["ocorrencia"].is_unique


def test_toda_chave_do_fato_existe_na_dimensao(modelo):
    f = modelo["fato_om"]
    assert f["chave_cidade"].isin(modelo["dim_cidade"]["chave_cidade"]).all()
    assert f["sigla"].isin(modelo["dim_polo"]["sigla"]).all()
    assert f["ocorrencia"].isin(modelo["dim_ocorrencia"]["ocorrencia"]).all()
    assert f["data_solicitacao"].isin(modelo["dim_calendario"]["data"]).all()


def test_om_sem_ocorrencia_aponta_para_a_linha_propria(modelo):
    assert (modelo["fato_om"]["ocorrencia"] == SEM_OCORRENCIA).sum() == 1694


def test_calendario_continuo_e_com_feriados(modelo):
    cal = modelo["dim_calendario"].set_index("data")
    assert cal.index.min() == pd.Timestamp("2025-01-01") and cal.index.max() == pd.Timestamp("2027-12-31")
    assert (cal.index.to_series().diff().dropna() == pd.Timedelta(days=1)).all()
    assert cal.loc["2026-02-16", "eh_util"] == "Não" and cal.loc["2026-02-16", "feriado"] == "Carnaval"
    assert cal.loc["2026-02-19", "seq_util"] - cal.loc["2026-02-13", "seq_util"] == 2  # o Carnaval não conta


def test_dias_uteis_explicam_os_status(modelo):
    """É o que permite simular prazos diferentes no Power BI: o status vem da comparação com o prazo."""
    f = modelo["fato_om"]
    coleta = f[f["status_coleta"].isin(["REALIZADA NO PRAZO", "REALIZADA FORA DO PRAZO"])]
    assert ((coleta["dias_uteis_ate_coleta"] <= coleta["prazo_coleta"]) == (coleta["status_coleta"] == "REALIZADA NO PRAZO")).all()
    entrega = f[f["status_entrega"].isin(["ENTREGA REALIZADA DENTRO DO PRAZO", "ENTREGA REALIZADA FORA DO PRAZO"])]
    assert ((entrega["dias_uteis_ate_entrega"] <= entrega["leadtime"]) == (entrega["status_entrega"] == "ENTREGA REALIZADA DENTRO DO PRAZO")).all()


def test_exportacao_em_csv(modelo, tmp_path):
    contagem = exportar_modelo(tmp_path, modelo)
    assert contagem["fato_om"] == 2000
    texto = (tmp_path / "fato_om.csv").read_text(encoding="utf-8").splitlines()
    assert texto[0].startswith("om,data_solicitacao,chave_cidade,sigla,ocorrencia,qtd")
    assert texto[1].split(",")[1] == "2026-01-05"  # datas em aaaa-mm-dd