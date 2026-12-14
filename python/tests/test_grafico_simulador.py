import pandas as pd

from gerador.config import RAIZ
from gerar_grafico_simulador import curva_por_acrescimo, main


def test_curvas_do_simulador_por_polo():
    fato = pd.read_csv(RAIZ / "data" / "powerbi" / "fato_om.csv", encoding="utf-8")
    todos, pior, melhor = curva_por_acrescimo(fato), curva_por_acrescimo(fato, "POLO_12"), curva_por_acrescimo(fato, "POLO_13")
    assert (todos[0], todos[2], todos[3]) == (64.0, 79.9, 84.5)
    assert (pior[0], pior[4], pior[5]) == (25.8, 59.7, 67.4)      # só passa da média com +5 dias úteis
    assert (melhor[0], melhor[1], melhor[2]) == (96.3, 99.3, 100.0)


def test_grafico_e_gerado():
    main()
    assert (RAIZ / "docs" / "imagens" / "py_05_acrescimo_por_polo.png").stat().st_size > 20_000