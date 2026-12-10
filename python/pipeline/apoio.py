"""Leitura das tabelas de apoio (cidades, prazos, feriados e ocorrências) com os tipos corretos."""
from pathlib import Path

import pandas as pd

from .leitura import ler_csv_como_texto


def _chave(cidade: pd.Series, uf: pd.Series) -> pd.Series:
    """A mesma CHAVE do Excel e do SQL: CIDADE|UF, em maiúsculas e sem espaços sobrando."""
    return cidade.str.strip().str.upper() + "|" + uf.str.strip().str.upper()


def ler_apoio(pasta: Path) -> dict:
    polos = ler_csv_como_texto(pasta / "polos.csv")
    leadtime = ler_csv_como_texto(pasta / "leadtime.csv")
    prazos = ler_csv_como_texto(pasta / "prazos_coleta_especial.csv")
    feriados = ler_csv_como_texto(pasta / "feriados.csv")
    ocorrencias = ler_csv_como_texto(pasta / "ocorrencias.csv")

    cidades = pd.DataFrame({
        "chave": _chave(polos["ORIGEM"], polos["UF"]),
        "sigla_cidade": polos["SIGLA"].str.strip(),
        "representante": polos["REPRESENTANTE"].str.strip(),
        "modal": polos["MODAL"].str.strip(),
    })
    return {
        "cidades": cidades,
        "leadtime": pd.DataFrame({"chave": _chave(leadtime["MUNICIPIO"], leadtime["UF"]),
                                  "leadtime": pd.to_numeric(leadtime["TRANSIT_DIAS_UTEIS"]).astype("int64")}),
        "prazos_especiais": pd.DataFrame({"chave": _chave(prazos["CIDADE"], prazos["UF"]),
                                          "prazo_especial": pd.to_numeric(prazos["PRAZO"]).astype("int64")}),
        "feriados": pd.to_datetime(feriados["DATA"], format="%Y-%m-%d"),
        "ocorrencias": pd.DataFrame({
            "ocorrencia": ocorrencias["OCORRÊNCIA"].str.strip(),
            "imposto_coleta": ocorrencias["STATUS COLETA"].replace("", pd.NA),
            "imposto_embarque": ocorrencias["STATUS EMBARQUE"].replace("", pd.NA),
            "imposto_entrega": ocorrencias["STATUS ENTREGA"].replace("", pd.NA),
        }),
    }