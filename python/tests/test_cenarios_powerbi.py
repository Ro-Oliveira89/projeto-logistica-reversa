"""Os resultados que o simulador do Power BI deve mostrar (iguais aos do SIMULADOR do Excel)."""
import pandas as pd
import pytest

from gerador.config import RAIZ

COLETA_AVALIADA = ["REALIZADA NO PRAZO", "REALIZADA FORA DO PRAZO"]
ENTREGA_AVALIADA = ["ENTREGA REALIZADA DENTRO DO PRAZO", "ENTREGA REALIZADA FORA DO PRAZO"]


@pytest.fixture(scope="module")
def fato():
    return pd.read_csv(RAIZ / "data" / "powerbi" / "fato_om.csv", encoding="utf-8")


def simular(f: pd.DataFrame, prazo_coleta: int, acrescimo_entrega: int) -> dict:
    """A mesma regra das medidas DAX do cenário (e das colunas de cenário do Excel)."""
    coleta = f[f["status_coleta"].isin(COLETA_AVALIADA)]
    no_prazo_coleta = [
        (status == "REALIZADA NO PRAZO") if manual == "Sim" else (dias <= (prazo_original if especial == "Sim" else prazo_coleta))
        for status, manual, dias, especial, prazo_original in zip(
            coleta["status_coleta"], coleta["previsao_manual"], coleta["dias_uteis_ate_coleta"],
            coleta["prazo_especial"], coleta["prazo_coleta"])]
    entrega = f[f["status_entrega"].isin(ENTREGA_AVALIADA)]
    no_prazo_entrega = entrega["dias_uteis_ate_entrega"] <= entrega["leadtime"] + acrescimo_entrega
    return {
        "pct_coleta": round(100 * pd.Series(no_prazo_coleta).mean(), 1),
        "coletas_que_passam_a_ficar_no_prazo": int(((coleta["status_coleta"] == "REALIZADA FORA DO PRAZO").to_numpy() & pd.Series(no_prazo_coleta).to_numpy()).sum()),
        "pct_entrega": round(100 * no_prazo_entrega.mean(), 1),
        "entregas_que_passam_a_ficar_no_prazo": int(((entrega["status_entrega"] == "ENTREGA REALIZADA FORA DO PRAZO") & no_prazo_entrega).sum()),
    }


def test_marca_de_prazo_especial(fato):
    assert (fato["prazo_especial"] == "Sim").sum() == 358
    assert list(fato.columns).index("prazo_especial") == list(fato.columns).index("previsao_manual") + 1
    assert set(fato.loc[fato["prazo_especial"] == "Sim", "prazo_coleta"]) == {3, 4, 5}


def test_cenario_atual_reproduz_os_indicadores_do_painel(fato):
    cenario = simular(fato, prazo_coleta=2, acrescimo_entrega=0)
    assert (cenario["pct_coleta"], cenario["pct_entrega"]) == (87.7, 64.0)
    assert cenario["coletas_que_passam_a_ficar_no_prazo"] == 0 and cenario["entregas_que_passam_a_ficar_no_prazo"] == 0


def test_prazo_de_coleta_maior_melhora_a_coleta(fato):
    assert simular(fato, 3, 0)["pct_coleta"] == 92.1 and simular(fato, 3, 0)["coletas_que_passam_a_ficar_no_prazo"] == 79
    assert simular(fato, 4, 0)["pct_coleta"] == 94.9 and simular(fato, 4, 0)["coletas_que_passam_a_ficar_no_prazo"] == 129
    assert simular(fato, 4, 0)["pct_entrega"] == 64.0  # mexer no prazo de coleta não muda a entrega


def test_acrescimo_na_entrega_melhora_a_entrega(fato):
    esperado = {1: (73.0, 157), 2: (79.9, 276), 3: (84.5, 355)}
    for acrescimo, (pct, ganhos) in esperado.items():
        cenario = simular(fato, 2, acrescimo)
        assert (cenario["pct_entrega"], cenario["entregas_que_passam_a_ficar_no_prazo"]) == (pct, ganhos)
        assert cenario["pct_coleta"] == 87.7  # mexer na entrega não muda a coleta


def test_cenario_combinado_igual_ao_simulador_do_excel(fato):
    cenario = simular(fato, 3, 2)
    assert (cenario["pct_coleta"], cenario["coletas_que_passam_a_ficar_no_prazo"]) == (92.1, 79)
    assert (cenario["pct_entrega"], cenario["entregas_que_passam_a_ficar_no_prazo"]) == (79.9, 276)