"""Dados para a página web (capítulo 5): arquivos JSON pequenos, lidos pelo navegador."""
import json
from pathlib import Path

import pandas as pd

CAMPOS_DAS_OMS = ["om", "data_solicitacao", "ano_mes", "uf", "cidade", "polo", "ocorrencia", "qtd", "prazo_coleta", "prazo_especial",
                  "previsao_manual", "leadtime", "tempo_em_transito", "dias_uteis_ate_coleta", "dias_uteis_ate_entrega",
                  "status_coleta", "status_entrega"]


def montar_oms_web(fato: pd.DataFrame, dim_cidade: pd.DataFrame) -> pd.DataFrame:
    """Uma linha por OM, com UF e cidade (de dim_cidade) já juntas ao fato, e só as colunas que a página usa."""
    oms = fato.merge(dim_cidade[["chave_cidade", "cidade", "uf"]], on="chave_cidade", how="left", validate="many_to_one")
    oms["polo"] = oms["sigla"]
    oms["data_solicitacao"] = oms["data_solicitacao"].dt.strftime("%Y-%m-%d")
    oms["ano_mes"] = oms["data_solicitacao"].str[:7]
    return oms[CAMPOS_DAS_OMS]


def montar_meta(oms: pd.DataFrame) -> dict:
    return {"total_oms": int(len(oms)), "primeira_solicitacao": oms["data_solicitacao"].min(),
            "ultima_solicitacao": oms["data_solicitacao"].max(), "dados": "sintéticos"}


def _gravar_json(destino: Path, conteudo) -> None:
    destino.write_text(json.dumps(conteudo, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def exportar_web(pasta: Path, oms: pd.DataFrame, qualidade: pd.DataFrame) -> dict[str, int]:
    """Grava oms.json, meta.json e qualidade.json (valores vazios viram null). Devolve o tamanho de cada arquivo em bytes."""
    pasta.mkdir(parents=True, exist_ok=True)
    _gravar_json(pasta / "oms.json", json.loads(oms.to_json(orient="records", force_ascii=False)))
    _gravar_json(pasta / "meta.json", montar_meta(oms))
    _gravar_json(pasta / "qualidade.json", json.loads(qualidade.to_json(orient="records", force_ascii=False)))
    return {nome: (pasta / nome).stat().st_size for nome in ("oms.json", "meta.json", "qualidade.json")}
