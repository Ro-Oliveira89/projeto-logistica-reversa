"""Os números que as medidas DAX do Power BI devem mostrar, calculados aqui direto dos CSVs do modelo estrela."""
import pandas as pd
import pytest

from gerador.config import RAIZ

NO_PRAZO_COLETA, FORA_COLETA = "REALIZADA NO PRAZO", "REALIZADA FORA DO PRAZO"
NO_PRAZO_ENTREGA, FORA_ENTREGA = "ENTREGA REALIZADA DENTRO DO PRAZO", "ENTREGA REALIZADA FORA DO PRAZO"


@pytest.fixture(scope="module")
def fato():
    return pd.read_csv(RAIZ / "data" / "powerbi" / "fato_om.csv", encoding="utf-8")


def _pct(f: pd.DataFrame, coluna: str, no_prazo: str, fora: str) -> float:
    avaliadas = f[f[coluna].isin([no_prazo, fora])]
    return 100 * (avaliadas[coluna] == no_prazo).sum() / len(avaliadas)


def test_cartoes_do_painel(fato):
    assert len(fato) == 2000 and int(fato["qtd"].sum()) == 14286
    assert round(_pct(fato, "status_coleta", NO_PRAZO_COLETA, FORA_COLETA), 1) == 87.7
    assert round(_pct(fato, "status_entrega", NO_PRAZO_ENTREGA, FORA_ENTREGA), 1) == 64.0
    assert (fato["status_coleta"] == "COLETA NÃO REALIZADA").sum() == 43
    assert (fato["status_entrega"] == "ENTREGA NÃO CONFIRMADA").sum() == 120
    assert (fato["status_entrega"] == "SEM PREVISÃO - VERIFICAR LEADTIME").sum() == 4


def test_tempo_em_transito_mediano_e_percentil_90(fato):
    tempo = fato.loc[fato["tempo_em_transito"] > 0, "tempo_em_transito"]
    assert len(tempo) == 1867 and tempo.median() == 8 and tempo.quantile(0.9) == 13  # PERCENTILE.INC do DAX


def test_cobertura_de_entrega_por_mes(fato):
    fato = fato.assign(ano_mes=fato["data_solicitacao"].str[:7])
    cobertura = fato.groupby("ano_mes")["data_efetiva_entrega"].apply(lambda s: 100 * s.notna().mean())
    assert round(cobertura["2026-09"], 1) == 43.4 and round(cobertura["2026-01"], 1) == 97.1
    assert fato["data_efetiva_entrega"].notna().sum() == 1869


def test_polos_mais_criticos(fato):
    por_polo = {p: round(_pct(g, "status_entrega", NO_PRAZO_ENTREGA, FORA_ENTREGA), 1) for p, g in fato.groupby("sigla")}
    assert por_polo["POLO_12"] == 25.8 and por_polo["POLO_07"] == 28.4 and por_polo["POLO_13"] == 96.3
    assert len(fato[fato["sigla"] == "POLO_12"]) == 257


def test_variacao_contra_o_mes_anterior(fato):
    fato = fato.assign(ano_mes=fato["data_solicitacao"].str[:7])
    pct = {m: _pct(g, "status_entrega", NO_PRAZO_ENTREGA, FORA_ENTREGA) for m, g in fato.groupby("ano_mes")}
    meses = sorted(pct)
    variacao = {m: round(pct[m] - pct[ant], 1) for ant, m in zip(meses, meses[1:])}
    assert variacao["2026-02"] == -4.7 and variacao["2026-07"] == 10.6 and variacao["2026-09"] == 24.8