"""As colunas calculadas do CONTROLE em Python: o equivalente das views vw_controle_base e vw_controle do SQL."""
import numpy as np
import pandas as pd

UM_DIA = np.timedelta64(1, "D")


def somar_dias_uteis(datas: pd.Series, dias: pd.Series, feriados: pd.Series) -> pd.Series:
    """Equivalente do DIATRABALHO do Excel. Linhas sem data ou sem prazo ficam vazias (NaT)."""
    resultado = pd.Series(pd.NaT, index=datas.index, dtype="datetime64[ns]")
    ok = datas.notna() & dias.notna()
    inicio = datas[ok].to_numpy().astype("datetime64[D]")
    fim = np.busday_offset(inicio, dias[ok].astype(int).to_numpy(), roll="backward",
                           holidays=feriados.to_numpy().astype("datetime64[D]"))
    resultado[ok] = fim.astype("datetime64[ns]")
    return resultado


def dias_uteis_inclusivos(inicio: pd.Series, fim: pd.Series, feriados: pd.Series) -> pd.Series:
    """Equivalente do DIATRABALHOTOTAL do Excel: conta os dois extremos; fica negativo se o fim vier antes do início."""
    resultado = pd.Series(pd.NA, index=inicio.index, dtype="Int64")
    ok = inicio.notna() & fim.notna()
    a = inicio[ok].to_numpy().astype("datetime64[D]")
    b = fim[ok].to_numpy().astype("datetime64[D]")
    h = feriados.to_numpy().astype("datetime64[D]")
    contagem = np.where(b >= a, np.busday_count(a, b + UM_DIA, holidays=h), -np.busday_count(b, a + UM_DIA, holidays=h))
    resultado[ok] = contagem
    return resultado


def _valores(serie: pd.Series) -> np.ndarray:
    return serie.astype("object").to_numpy()


def calcular_controle(limpo: pd.DataFrame, apoio: dict, prazo_padrao: int, margem_embarque: int) -> pd.DataFrame:
    """Junta o controle limpo com as tabelas de apoio e calcula previsões, status e tempo em trânsito."""
    c = limpo.merge(apoio["cidades"], on="chave", how="left", validate="many_to_one")
    c = c.merge(apoio["prazos_especiais"], on="chave", how="left", validate="many_to_one")
    c = c.merge(apoio["leadtime"], on="chave", how="left", validate="many_to_one")
    c = c.merge(apoio["ocorrencias"], on="ocorrencia", how="left", validate="many_to_one")
    feriados = apoio["feriados"]

    c["leadtime"] = c["leadtime"].astype("Int64")  # inteiro que aceita vazio (cidades sem prazo)
    c["sigla"] = c["sigla_manual"].fillna(c["sigla_cidade"])
    c["prazo_coleta"] = c["prazo_especial"].fillna(prazo_padrao).astype("int64")
    c["previsao_coleta"] = c["prev_coleta_manual"].fillna(somar_dias_uteis(c["data_solicitacao"], c["prazo_coleta"], feriados))
    c["previsao_entrega"] = somar_dias_uteis(c["data_solicitacao"], c["leadtime"], feriados)
    c["tempo_em_transito"] = dias_uteis_inclusivos(c["data_solicitacao"], c["data_efetiva_entrega"], feriados)

    sem = lambda serie: serie.isna().to_numpy()
    tem = lambda serie: serie.notna().to_numpy()
    dias_embarque_ate_entrega = (c["previsao_entrega"] - c["data_embarque"]).dt.days

    c["status_coleta"] = np.select(
        [tem(c["imposto_coleta"]), sem(c["data_efetiva_coleta"]), (c["data_efetiva_coleta"] <= c["previsao_coleta"]).to_numpy()],
        [_valores(c["imposto_coleta"]), "COLETA NÃO REALIZADA", "REALIZADA NO PRAZO"],
        default="REALIZADA FORA DO PRAZO")
    c["status_embarque"] = np.select(
        [tem(c["imposto_embarque"]), sem(c["data_embarque"]), sem(c["previsao_entrega"]),
         (dias_embarque_ate_entrega <= margem_embarque).to_numpy()],
        [_valores(c["imposto_embarque"]), "ATENÇÃO AGUARDANDO CONFIRMAÇÃO DE EMBARQUE", "SEM PREVISÃO - VERIFICAR LEADTIME",
         "EMBARQUE EXCEDE O PRAZO DE ENTREGA"],
        default="ENTREGA SERÁ REALIZADA DENTRO DO PRAZO")
    c["status_entrega"] = np.select(
        [tem(c["imposto_entrega"]), sem(c["data_efetiva_entrega"]), sem(c["previsao_entrega"]),
         (c["data_efetiva_entrega"] <= c["previsao_entrega"]).to_numpy()],
        [_valores(c["imposto_entrega"]), "ENTREGA NÃO CONFIRMADA", "SEM PREVISÃO - VERIFICAR LEADTIME",
         "ENTREGA REALIZADA DENTRO DO PRAZO"],
        default="ENTREGA REALIZADA FORA DO PRAZO")
    c["ano_mes"] = c["data_solicitacao"].dt.strftime("%Y-%m")

    colunas = ["om", "origem", "uf", "qtd", "data_disp_coleta", "data_solicitacao", "data_efetiva_coleta", "data_embarque",
               "data_efetiva_entrega", "ocorrencia", "sigla", "representante", "prazo_coleta", "previsao_coleta", "leadtime",
               "previsao_entrega", "tempo_em_transito", "status_coleta", "status_embarque", "status_entrega", "ano_mes"]
    return c[colunas]