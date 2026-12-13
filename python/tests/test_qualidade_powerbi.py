import pandas as pd

from exportar_qualidade_powerbi import CORES_DA_SITUACAO, main
from gerador.config import RAIZ


def test_arquivo_de_qualidade_para_o_power_bi():
    main()
    q = pd.read_csv(RAIZ / "data" / "powerbi" / "qualidade.csv", encoding="utf-8")
    assert list(q.columns) == ["codigo", "verificacao", "oms_afetadas", "legado_conhecido", "situacao", "cor_situacao"]
    assert len(q) == 21 and q["codigo"].tolist() == [f"Q{i:02d}" for i in range(1, 22)]


def test_contagem_por_situacao_e_cores():
    q = pd.read_csv(RAIZ / "data" / "powerbi" / "qualidade.csv", encoding="utf-8")
    assert q["situacao"].value_counts().to_dict() == {"LEGADO": 12, "OK": 9}
    assert (q["situacao"].map(CORES_DA_SITUACAO) == q["cor_situacao"]).all()
    assert q.set_index("codigo").loc["Q16", "oms_afetadas"] == 422