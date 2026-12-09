"""Leitura dos arquivos CSV do projeto, sem converter nada: tudo entra como texto."""
from pathlib import Path

import pandas as pd

COLUNAS_DO_CONTROLE = {
    "OM": "om", "ORIGEM": "origem", "UF": "uf", "QTD": "qtd",
    "DATA DISP COLETA": "data_disp_coleta", "DATA SOLICITAÇÃO": "data_solicitacao",
    "DATA EFETIVA DA COLETA": "data_efetiva_coleta", "DACTE": "dacte", "OST": "ost",
    "MINUTA DE EMBARQUE": "minuta_embarque", "DATA DO EMBARQUE": "data_embarque",
    "DATA EFETIVA ENTREGA": "data_efetiva_entrega", "OCORRÊNCIA": "ocorrencia",
    "DATA OCORRÊNCIA": "data_ocorrencia", "OBSERVAÇÕES": "observacoes",
    "SIGLA_MANUAL": "sigla_manual", "PREV_COLETA_MANUAL": "prev_coleta_manual",
}


def ler_csv_como_texto(caminho: Path) -> pd.DataFrame:
    """Lê um CSV com tudo como texto. Célula vazia vira texto vazio (e não NaN), para não esconder nada."""
    return pd.read_csv(caminho, encoding="utf-8-sig", dtype=str, keep_default_na=False)


def ler_controle(pasta: Path) -> pd.DataFrame:
    """O arquivo do controle, com os nomes de coluna iguais aos do banco de dados (sem acento, minúsculos)."""
    bruto = ler_csv_como_texto(pasta / "controle_sintetico.csv")
    return bruto.rename(columns=COLUNAS_DO_CONTROLE)