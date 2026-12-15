import json

import pandas as pd
import pytest

from exportar_web import main
from gerador.config import RAIZ
from pipeline.dados_web import CAMPOS_DAS_OMS


@pytest.fixture(scope="module")
def dados():
    main()
    pasta = RAIZ / "docs" / "dados"
    carregar = lambda nome: json.loads((pasta / nome).read_text(encoding="utf-8"))
    return carregar("oms.json"), carregar("meta.json"), carregar("qualidade.json")


def test_oms_com_os_campos_certos(dados):
    oms, _, _ = dados
    assert len(oms) == 2000
    assert list(oms[0]) == CAMPOS_DAS_OMS
    assert oms[0]["om"] == 9000001 and oms[0]["data_solicitacao"] == "2026-01-05" and oms[0]["polo"] == "POLO_12"
    assert oms[0]["uf"] == "TO" and oms[0]["cidade"] == "PRAIA NORTE"


def test_valores_vazios_viram_null(dados):
    oms, _, _ = dados
    assert sum(1 for o in oms if o["qtd"] is None) == 11
    assert sum(1 for o in oms if o["leadtime"] is None) == 4


def test_os_numeros_do_painel_saem_do_json(dados):
    oms, _, _ = dados
    f = pd.DataFrame(oms)
    assert int(f["qtd"].sum()) == 14286
    assert (f["status_coleta"] == "COLETA NÃO REALIZADA").sum() == 43
    assert (f["status_entrega"] == "ENTREGA NÃO CONFIRMADA").sum() == 120
    assert f["uf"].nunique() == 12 and f["polo"].nunique() == 14


def test_meta_e_qualidade(dados):
    _, meta, qualidade = dados
    assert meta == {"total_oms": 2000, "primeira_solicitacao": "2026-01-05", "ultima_solicitacao": "2026-09-17", "dados": "sintéticos"}
    assert len(qualidade) == 21 and sum(1 for q in qualidade if q["situacao"] == "LEGADO") == 12
