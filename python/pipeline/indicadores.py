"""Os indicadores do PAINEL do Excel, calculados em Python."""
import pandas as pd

NO_PRAZO_COLETA, FORA_COLETA = "REALIZADA NO PRAZO", "REALIZADA FORA DO PRAZO"
NO_PRAZO_ENTREGA, FORA_ENTREGA = "ENTREGA REALIZADA DENTRO DO PRAZO", "ENTREGA REALIZADA FORA DO PRAZO"


def taxa_no_prazo(status: pd.Series, no_prazo: str, fora: str) -> float:
    """Entre as OMs já avaliadas (no prazo ou fora do prazo), a parte que ficou no prazo, de 0 a 100."""
    avaliadas = status[status.isin([no_prazo, fora])]
    return 100 * (avaliadas == no_prazo).mean() if len(avaliadas) else float("nan")


def cartoes(c: pd.DataFrame) -> dict:
    """Os cartões do PAINEL."""
    return {
        "oms": len(c),
        "pos": int(c["qtd"].sum()),
        "pct_coletas_no_prazo": round(taxa_no_prazo(c["status_coleta"], NO_PRAZO_COLETA, FORA_COLETA), 1),
        "pct_entregas_no_prazo": round(taxa_no_prazo(c["status_entrega"], NO_PRAZO_ENTREGA, FORA_ENTREGA), 1),
        "coletas_pendentes": int((c["status_coleta"] == "COLETA NÃO REALIZADA").sum()),
        "entregas_pendentes": int((c["status_entrega"] == "ENTREGA NÃO CONFIRMADA").sum()),
        "oms_sem_previsao": int(c["status_entrega"].str.startswith("SEM PREVISÃO").sum()),
    }


def _por_grupo(c: pd.DataFrame, coluna: str) -> pd.DataFrame:
    linhas = []
    for valor, grupo in c.groupby(coluna):
        linhas.append({
            coluna: valor,
            "oms": len(grupo),
            "pct_coleta_no_prazo": round(taxa_no_prazo(grupo["status_coleta"], NO_PRAZO_COLETA, FORA_COLETA), 1),
            "pct_entrega_no_prazo": round(taxa_no_prazo(grupo["status_entrega"], NO_PRAZO_ENTREGA, FORA_ENTREGA), 1),
        })
    return pd.DataFrame(linhas)


def por_polo(c: pd.DataFrame) -> pd.DataFrame:
    return _por_grupo(c, "sigla").sort_values("pct_entrega_no_prazo").reset_index(drop=True)


def por_mes(c: pd.DataFrame) -> pd.DataFrame:
    return _por_grupo(c, "ano_mes").sort_values("ano_mes").reset_index(drop=True)