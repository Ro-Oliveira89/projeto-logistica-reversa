"""Cria um relatório diário de exemplo, no formato do relatório do cliente, para demonstrar a aba ENTRADA."""
from __future__ import annotations

import datetime as dt
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Border, Side

_CABECALHO = ["ID_OM", "NF", "CONTRATANTE", "TIPO", "STATUS", "OPL_AVANCO", "OPL_REVERSA", "ORIGEM", "DESTINO",
              "quantidade", "QTD_POS", "BOBINA", "TRANSPORTADORA", "MODAL", "DATA_TRANSITO",
              "DATA_PRE_RECEBIMENTO", "DATA_DISP_COLETA"]
# Colunas antigas, com valores fixos (como no relatório real): a consulta do Power Query deve ignorá-las.
_COLUNAS_ANTIGAS = ["Data Disp Coleta", "Data Transito", "Data de Pré Recebimento", "Mês Disp Coleta", "Mês Trânsito",
                    "Mês Pré Recebimento", "POS/BOBINA", "OPERADOR LOGÍSTICO", "LEAD TIME", "SLA LIMITE", "MÊS LIMITE", "STATUS SLA"]
_VALORES_ANTIGOS = [dt.datetime(2025, 11, 7), None, None, dt.datetime(2025, 11, 1), None, None, "POS", "OPERADOR ANTIGO", 5,
                    dt.datetime(2025, 11, 13), dt.datetime(2025, 11, 1), "Dentro do prazo"]
_CANCELADAS = {"OM CANCELADA", "COLETA CANCELADA DEVIDO A INVENTÁRIO"}


def _separar_origem(origem_relatorio: str) -> tuple[str, str]:
    """'UF - CIDADE FRANQUIA' vira (UF, CIDADE), como faz a consulta do Power Query."""
    uf, _, resto = origem_relatorio.partition(" - ")
    return uf.strip().upper(), resto.replace(" FRANQUIA", "").strip().upper()


def alertas_esperados(relatorio: pd.DataFrame, dados: dict) -> pd.Series:
    """Replica a regra da coluna ALERTA da aba ENTRADA, para conferir o resultado do Power Query."""
    com_prazo = set(zip(dados["leadtime"]["MUNICIPIO"], dados["leadtime"]["UF"]))
    polos = set(zip(dados["polos"]["ORIGEM"], dados["polos"]["UF"]))
    cidades = set(zip(dados["municipios"]["CIDADE"], dados["municipios"]["UF"]))
    resultado = []
    for origem, quantidade, qtd_pos in zip(relatorio["ORIGEM"], relatorio["quantidade"], relatorio["QTD_POS"]):
        uf, cidade = _separar_origem(origem)
        chave = (cidade, uf)
        if "RENDA EXTRA" in cidade:
            resultado.append("ORIGEM SEM CIDADE (RENDA EXTRA)")
        elif chave not in com_prazo:
            resultado.append("SEM PRAZO NO LEADTIME")
        elif chave not in polos:
            resultado.append("CIDADE FORA DOS POLOS")
        elif chave not in cidades:
            resultado.append("CIDADE FORA DA BASE DE MUNICÍPIOS")
        elif qtd_pos == 0 and quantidade > 0:
            resultado.append("QTD ZERADA: CONFERIR QUANTIDADE")
        else:
            resultado.append("OK")
    return pd.Series(resultado, index=relatorio.index)


def montar_relatorio(cfg: dict, dados: dict, caminho: Path, data_relatorio: str = "2026-09-18") -> dict:
    """Relatório do dia seguinte ao corte: OMs ainda sem coleta (repetidas) mais 4 OMs novas."""
    controle = dados["controle"]
    pendentes = controle[(controle["DATA EFETIVA DA COLETA"] == "") & (~controle["OCORRÊNCIA"].isin(_CANCELADAS))].copy()
    linhas = []
    for linha in pendentes.itertuples():
        uf = linha.UF.strip()
        qtd = int(linha.QTD) if linha.QTD != "" else 0
        renda_extra = "RENDA EXTRA" in linha.ORIGEM
        linhas.append({
            "ID_OM": int(linha.OM), "ORIGEM": f"{uf} - {linha.ORIGEM}" + ("" if renda_extra else " FRANQUIA"),
            "OPL_AVANCO": "RENDA EXTRA" if renda_extra else "FRANQUIA",
            "quantidade": qtd if qtd > 0 else 8 + int(linha.OM) % 10, "QTD_POS": qtd,
            "DATA_DISP_COLETA": dt.datetime.strptime(controle.loc[linha.Index, "DATA DISP COLETA"], "%Y-%m-%d"),
        })
    proxima = cfg["numeracao"]["primeira_om"] + len(controle)
    normais = [(r["ORIGEM"], r["UF"]) for r in dados["polos"].to_dict("records")
               if (r["ORIGEM"], r["UF"]) in set(zip(dados["leadtime"]["MUNICIPIO"], dados["leadtime"]["UF"]))
               and not r["ORIGEM"].startswith(("PONTO", "DISTRITO"))]
    renda = next(e["CHAVE"] for e in dados["excecoes"].to_dict("records") if e["CHAVE"].startswith("PONTO RENDA EXTRA"))
    cidade_renda, uf_renda = renda.split("|")
    novas = [
        (normais[0], 6, 6, "FRANQUIA"), (normais[1], 3, 3, "FRANQUIA"),
        ((cidade_renda, uf_renda), 4, 4, "RENDA EXTRA"), (normais[2], 12, 0, "FRANQUIA"),
    ]
    for deslocamento, ((cidade, uf), quantidade, qtd_pos, tipo) in enumerate(novas):
        linhas.append({
            "ID_OM": proxima + deslocamento,
            "ORIGEM": f"{uf} - {cidade}" + ("" if tipo == "RENDA EXTRA" else " FRANQUIA"),
            "OPL_AVANCO": tipo, "quantidade": quantidade, "QTD_POS": qtd_pos,
            "DATA_DISP_COLETA": dt.datetime.strptime(data_relatorio, "%Y-%m-%d") - dt.timedelta(days=1),
        })
    relatorio = pd.DataFrame(linhas)

    wb = Workbook()
    ws = wb.active
    ws.title = "Plan1"
    ws.append(_CABECALHO + _COLUNAS_ANTIGAS)
    contratantes = ["CLIENTE A", "CLIENTE B"]
    for i, linha in enumerate(relatorio.to_dict("records")):
        valores = {"NF": None, "CONTRATANTE": contratantes[i % 2], "TIPO": "BASE/CD", "STATUS": "DISPONÍVEL P/ COLETA",
                   "OPL_REVERSA": "OPERADOR REVERSA", "DESTINO": "CD CENTRAL", "BOBINA": 0, "TRANSPORTADORA": "TRANSPORTADORA 01",
                   "MODAL": None, "DATA_TRANSITO": None, "DATA_PRE_RECEBIMENTO": None, **linha}
        ws.append([valores.get(coluna) for coluna in _CABECALHO] + _VALORES_ANTIGOS)
        ws.cell(i + 2, _CABECALHO.index("DATA_DISP_COLETA") + 1).number_format = "dd/mm/yyyy"
    # linhas vazias formatadas até a linha 200, como no relatório real (a consulta precisa ignorá-las)
    fino = Side(style="thin", color="D9D9D9")
    for linha in range(len(relatorio) + 2, 201):
        for coluna in range(1, len(_CABECALHO) + 1):
            ws.cell(linha, coluna).border = Border(bottom=fino)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    wb.save(caminho)

    alertas = alertas_esperados(relatorio, dados)
    return {"linhas": len(relatorio), "novas": len(novas), "ja_cadastradas": len(relatorio) - len(novas),
            "pos": int(relatorio["QTD_POS"].sum()), "alertas": alertas.value_counts().to_dict()}