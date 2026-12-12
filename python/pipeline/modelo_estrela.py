"""Modelo estrela para o Power BI: uma tabela de fatos (as OMs) e quatro dimensões (calendário, cidade, polo e ocorrência)."""
from pathlib import Path

import numpy as np
import pandas as pd

from .leitura import ler_csv_como_texto

MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
DIAS_DA_SEMANA = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]
SEM_OCORRENCIA = "SEM OCORRÊNCIA"


def montar_dim_calendario(feriados: pd.DataFrame, inicio: str = "2025-01-01", fim: str = "2027-12-31") -> pd.DataFrame:
    """Um dia por linha, de 1º de janeiro a 31 de dezembro, com a contagem acumulada de dias úteis (seq_util)."""
    datas = pd.date_range(inicio, fim, freq="D")
    cal = pd.DataFrame({"data": datas})
    nomes = dict(zip(pd.to_datetime(feriados["DATA"]), feriados["FERIADO"]))
    cal["feriado"] = cal["data"].map(nomes).fillna("")
    cal["ano"] = cal["data"].dt.year
    cal["mes_numero"] = cal["data"].dt.month
    cal["mes_nome"] = cal["mes_numero"].map(lambda m: MESES[m - 1])
    cal["ano_mes"] = cal["data"].dt.strftime("%Y-%m")
    cal["trimestre"] = "T" + cal["data"].dt.quarter.astype(str)
    cal["dia_semana_numero"] = cal["data"].dt.day_of_week + 1
    cal["dia_semana_nome"] = cal["dia_semana_numero"].map(lambda n: DIAS_DA_SEMANA[n - 1])
    util = (cal["dia_semana_numero"] <= 5) & (cal["feriado"] == "")
    cal["eh_util"] = np.where(util, "Sim", "Não")
    cal["seq_util"] = util.astype(int).cumsum()
    return cal


def montar_dim_cidade(apoio: dict) -> pd.DataFrame:
    cidades = apoio["cidades"].copy()
    partes = cidades["chave"].str.split("|", expand=True)
    cidades["cidade"], cidades["uf"] = partes[0], partes[1]
    return cidades.rename(columns={"chave": "chave_cidade", "sigla_cidade": "polo_cadastrado"})[
        ["chave_cidade", "cidade", "uf", "polo_cadastrado", "representante", "modal"]].sort_values("chave_cidade").reset_index(drop=True)


def montar_dim_polo(dim_cidade: pd.DataFrame, controle: pd.DataFrame) -> pd.DataFrame:
    siglas = sorted(set(dim_cidade["polo_cadastrado"]) | set(controle["sigla"].dropna()))
    return pd.DataFrame({"sigla": siglas})


def montar_dim_ocorrencia(apoio: dict) -> pd.DataFrame:
    oc = apoio["ocorrencias"]
    impoe = oc[["imposto_coleta", "imposto_embarque", "imposto_entrega"]].notna().any(axis=1)
    dim = pd.DataFrame({"ocorrencia": oc["ocorrencia"], "impoe_status": np.where(impoe, "Sim", "Não")})
    sem = pd.DataFrame({"ocorrencia": [SEM_OCORRENCIA], "impoe_status": ["Não"]})
    return pd.concat([sem, dim], ignore_index=True)


def montar_fato(controle: pd.DataFrame, limpo: pd.DataFrame, dim_calendario: pd.DataFrame) -> pd.DataFrame:
    """Uma linha por OM, com as chaves das dimensões, as datas, os status e as contagens de dias úteis."""
    f = controle.merge(limpo[["om", "prev_coleta_manual"]], on="om", how="left", validate="one_to_one")
    seq = dim_calendario.set_index("data")["seq_util"]
    seq_solicitacao = f["data_solicitacao"].map(seq)
    f["chave_cidade"] = f["origem"].str.upper() + "|" + f["uf"]
    f["ocorrencia"] = f["ocorrencia"].astype("object").where(f["ocorrencia"].notna(), SEM_OCORRENCIA)
    f["previsao_manual"] = np.where(f["prev_coleta_manual"].notna(), "Sim", "Não")
    f["dias_uteis_ate_coleta"] = (f["data_efetiva_coleta"].map(seq) - seq_solicitacao).astype("Int64")
    f["dias_uteis_ate_entrega"] = (f["data_efetiva_entrega"].map(seq) - seq_solicitacao).astype("Int64")
    colunas = ["om", "data_solicitacao", "chave_cidade", "sigla", "ocorrencia", "qtd", "prazo_coleta", "leadtime", "previsao_manual",
               "previsao_coleta", "data_efetiva_coleta", "previsao_entrega", "data_embarque", "data_efetiva_entrega",
               "tempo_em_transito", "dias_uteis_ate_coleta", "dias_uteis_ate_entrega",
               "status_coleta", "status_embarque", "status_entrega"]
    return f[colunas]


def exportar_modelo(pasta_saida: Path, tabelas: dict[str, pd.DataFrame]) -> dict[str, int]:
    """Grava cada tabela em CSV (UTF-8 sem BOM, vírgula, datas aaaa-mm-dd) e devolve o número de linhas de cada uma."""
    pasta_saida.mkdir(parents=True, exist_ok=True)
    for nome, tabela in tabelas.items():
        tabela.to_csv(pasta_saida / f"{nome}.csv", index=False, encoding="utf-8", date_format="%Y-%m-%d")
    return {nome: len(tabela) for nome, tabela in tabelas.items()}



def adicionar_prazo_especial(fato: pd.DataFrame, apoio: dict) -> pd.DataFrame:
    """Marca as OMs de cidades com prazo de coleta especial. No simulador, essas cidades mantêm o próprio prazo."""
    especial = fato["chave_cidade"].isin(set(apoio["prazos_especiais"]["chave"]))
    resultado = fato.copy()
    resultado["prazo_especial"] = np.where(especial, "Sim", "Não")
    colunas = list(fato.columns)
    posicao = colunas.index("previsao_manual") + 1
    return resultado[colunas[:posicao] + ["prazo_especial"] + colunas[posicao:]]