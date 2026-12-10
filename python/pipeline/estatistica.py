"""Estatística sobre os atrasos: o que é diferença real e o que pode ser acaso."""
import numpy as np
import pandas as pd
from scipy import stats

from .indicadores import FORA_ENTREGA, NO_PRAZO_ENTREGA

ALFA = 0.05


def entregas_avaliadas(c: pd.DataFrame) -> pd.DataFrame:
    """As OMs com entrega já avaliada (no prazo ou fora do prazo), com a coluna no_prazo (1 ou 0)."""
    avaliadas = c[c["status_entrega"].isin([NO_PRAZO_ENTREGA, FORA_ENTREGA])].copy()
    avaliadas["no_prazo"] = (avaliadas["status_entrega"] == NO_PRAZO_ENTREGA).astype(int)
    return avaliadas


def tempo_em_transito_valido(c: pd.DataFrame) -> tuple[pd.Series, int]:
    """Tempo em trânsito (dias úteis) das OMs entregues. Valores zero ou negativos são erro de data e ficam de fora."""
    entregues = c.loc[c["data_efetiva_entrega"].notna(), "tempo_em_transito"].astype(float)
    validos = entregues[entregues > 0]
    return validos, int(len(entregues) - len(validos))


def descritivas(serie: pd.Series) -> dict:
    return {"n": int(serie.count()), "media": round(float(serie.mean()), 2), "mediana": float(serie.median()),
            "desvio_padrao": round(float(serie.std()), 2), "p90": float(serie.quantile(0.9)),
            "minimo": float(serie.min()), "maximo": float(serie.max())}


def intervalo_wilson(sucessos: int, total: int, z: float = 1.96) -> tuple[float, float]:
    """Intervalo de confiança de 95% (Wilson) para uma proporção. Funciona bem mesmo com poucas observações."""
    if total == 0:
        return float("nan"), float("nan")
    p = sucessos / total
    denominador = 1 + z * z / total
    centro = (p + z * z / (2 * total)) / denominador
    margem = z * np.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / denominador
    return float(centro - margem), float(centro + margem)


def ajuste_de_holm(p_valores: list[float]) -> list[float]:
    """Corrige os p-valores quando se fazem vários testes de uma vez (método de Holm)."""
    m = len(p_valores)
    ordem = np.argsort(p_valores)
    ajustados = np.empty(m)
    maximo = 0.0
    for posicao, indice in enumerate(ordem):
        maximo = max(maximo, (m - posicao) * p_valores[indice])
        ajustados[indice] = min(1.0, maximo)
    return [float(v) for v in ajustados]


def comparar_polos(c: pd.DataFrame, alfa: float = ALFA) -> pd.DataFrame:
    """Compara a entrega no prazo de cada polo com a dos demais (teste exato de Fisher, com correção de Holm)."""
    avaliadas = entregas_avaliadas(c)
    total_no_prazo, total = int(avaliadas["no_prazo"].sum()), len(avaliadas)
    linhas = []
    for polo, grupo in avaliadas.groupby("sigla"):
        k, n = int(grupo["no_prazo"].sum()), len(grupo)
        _, p_valor = stats.fisher_exact([[k, n - k], [total_no_prazo - k, (total - n) - (total_no_prazo - k)]])
        inferior, superior = intervalo_wilson(k, n)
        linhas.append({"sigla": polo, "avaliadas": n, "no_prazo": k, "pct_no_prazo": 100 * k / n,
                       "ic_inferior": 100 * inferior, "ic_superior": 100 * superior,
                       "pct_dos_demais": 100 * (total_no_prazo - k) / (total - n), "p_valor": float(p_valor)})
    resultado = pd.DataFrame(linhas)
    resultado["p_ajustado"] = ajuste_de_holm(resultado["p_valor"].tolist())
    significativo = resultado["p_ajustado"] < alfa
    resultado["conclusao"] = np.select(
        [significativo & (resultado["pct_no_prazo"] < resultado["pct_dos_demais"]),
         significativo & (resultado["pct_no_prazo"] > resultado["pct_dos_demais"])],
        ["pior que os demais", "melhor que os demais"], default="sem diferença comprovada")
    return resultado.sort_values("p_ajustado").reset_index(drop=True)


def qui_quadrado_entre_polos(c: pd.DataFrame) -> dict:
    """Qui-quadrado: a entrega no prazo depende do polo, ou os polos são todos iguais?"""
    avaliadas = entregas_avaliadas(c)
    tabela = pd.crosstab(avaliadas["sigla"], avaliadas["no_prazo"])
    qui2, p_valor, graus, _ = stats.chi2_contingency(tabela)
    return {"qui_quadrado": float(qui2), "graus_de_liberdade": int(graus), "p_valor": float(p_valor)}


def atrasos_em_dias_uteis(c: pd.DataFrame, feriados: pd.Series) -> pd.DataFrame:
    """Para as entregas fora do prazo: quantos dias úteis depois da previsão a entrega aconteceu."""
    fora = entregas_avaliadas(c).query("no_prazo == 0")
    atraso = np.busday_count(fora["previsao_entrega"].to_numpy().astype("datetime64[D]"),
                             fora["data_efetiva_entrega"].to_numpy().astype("datetime64[D]"),
                             holidays=feriados.to_numpy().astype("datetime64[D]"))
    return pd.DataFrame({"sigla": fora["sigla"].to_numpy(), "atraso": atraso})


def comparar_atraso_do_polo(atrasos: pd.DataFrame, polo: str) -> dict:
    """O atraso do polo é maior que o dos demais? (Mann-Whitney, que não exige distribuição normal)"""
    do_polo = atrasos.loc[atrasos["sigla"] == polo, "atraso"]
    dos_demais = atrasos.loc[atrasos["sigla"] != polo, "atraso"]
    _, p_valor = stats.mannwhitneyu(do_polo, dos_demais, alternative="greater")
    return {"polo": polo, "n_polo": len(do_polo), "mediana_polo": float(do_polo.median()),
            "n_demais": len(dos_demais), "mediana_demais": float(dos_demais.median()), "p_valor": float(p_valor)}


def cobertura_por_mes(c: pd.DataFrame) -> pd.DataFrame:
    """Por mês de solicitação: quantas OMs já têm entrega registrada. Mês recente com pouca entrega = taxa enganosa."""
    avaliadas = entregas_avaliadas(c)
    por_mes = c.groupby("ano_mes").agg(oms=("om", "count"), com_entrega=("data_efetiva_entrega", lambda s: int(s.notna().sum())))
    por_mes["pct_com_entrega"] = 100 * por_mes["com_entrega"] / por_mes["oms"]
    por_mes["pct_entrega_no_prazo"] = avaliadas.groupby("ano_mes")["no_prazo"].mean() * 100
    return por_mes.reset_index()