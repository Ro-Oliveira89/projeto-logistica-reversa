"""Limpeza do controle: o equivalente em Python das tabelas stg_controle -> om do SQL."""
import pandas as pd

PADRAO_DE_DATA = r"\d{4}-\d{2}-\d{2}"

# coluna de data -> (ano mínimo, ano máximo) aceitos. São as mesmas janelas da aba QUALIDADE e do SQL.
JANELAS_DE_DATA = {
    "data_disp_coleta": (2025, 2027),
    "data_solicitacao": (2025, 2027),
    "data_efetiva_coleta": (2026, 2027),
    "data_embarque": (2026, 2027),
    "data_efetiva_entrega": (2026, 2027),
    "data_ocorrencia": (2025, 2027),
    "prev_coleta_manual": (2025, 2027),
}


def converter_data(serie: pd.Series, ano_minimo: int, ano_maximo: int) -> pd.Series:
    """Texto 'aaaa-mm-dd' vira data. Texto fora do formato, ano fora da janela ou vazio vira NaT (data ausente)."""
    texto = serie.astype("string")
    formato_ok = texto.str.fullmatch(PADRAO_DE_DATA).fillna(False)
    ano = pd.to_numeric(texto.str[:4], errors="coerce")
    valida = formato_ok & ano.between(ano_minimo, ano_maximo)
    return pd.to_datetime(texto.where(valida), format="%Y-%m-%d", errors="coerce")


def limpar_controle(bruto: pd.DataFrame) -> pd.DataFrame:
    """Devolve o controle com tipos corretos, uma linha por OM."""
    limpo = pd.DataFrame(index=bruto.index)
    limpo["om"] = pd.to_numeric(bruto["om"]).astype("int64")
    limpo["origem"] = bruto["origem"].str.strip()
    limpo["uf"] = bruto["uf"].str.strip().str.upper()
    limpo["chave"] = bruto["origem"].str.strip().str.upper() + "|" + limpo["uf"]
    limpo["qtd"] = pd.to_numeric(bruto["qtd"].replace("", pd.NA)).astype("Int64")
    for coluna, (ano_minimo, ano_maximo) in JANELAS_DE_DATA.items():
        limpo[coluna] = converter_data(bruto[coluna].replace("", pd.NA), ano_minimo, ano_maximo)
    for coluna in ["dacte", "ost", "minuta_embarque", "ocorrencia", "observacoes", "sigla_manual"]:
        limpo[coluna] = bruto[coluna].str.strip().replace("", pd.NA).astype("string")
    colunas = ["om", "chave", "origem", "uf", "qtd", "data_disp_coleta", "data_solicitacao", "data_efetiva_coleta", "dacte", "ost",
               "minuta_embarque", "data_embarque", "data_efetiva_entrega", "ocorrencia", "data_ocorrencia", "observacoes",
               "sigla_manual", "prev_coleta_manual"]
    return limpo[colunas]


def resumo_da_limpeza(bruto: pd.DataFrame, limpo: pd.DataFrame) -> pd.DataFrame:
    """Por coluna de data: quantas vinham preenchidas, quantas foram convertidas e quantas foram descartadas."""
    linhas = []
    for coluna in JANELAS_DE_DATA:
        no_arquivo = int((bruto[coluna] != "").sum())
        convertidas = int(limpo[coluna].notna().sum())
        linhas.append({"coluna": coluna, "no_arquivo": no_arquivo, "convertidas": convertidas, "descartadas": no_arquivo - convertidas})
    return pd.DataFrame(linhas)