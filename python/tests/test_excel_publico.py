import pandas as pd
import pytest
from openpyxl import load_workbook

from gerador.config import carregar_config
from gerador.dimensoes import gerar_dimensoes
from gerador.excel_publico import COLUNAS, ler_dados, montar
from gerador.falhas import COLUNAS_FINAIS, injetar_falhas, medir_falhas, montar_resumo
from gerador.oms import gerar_oms
from gerador.relatorio_exemplo import montar_relatorio


@pytest.fixture(scope="module")
def cfg() -> dict:
    return carregar_config()


@pytest.fixture(scope="module")
def municipios_falsos() -> pd.DataFrame:
    linhas = [(f"U{u:02d}", f"CIDADE {u:02d}-{c:02d}") for u in range(1, 16) for c in range(1, 31)]
    return pd.DataFrame(linhas, columns=["UF", "CIDADE"])


@pytest.fixture(scope="module")
def arquivos(cfg, municipios_falsos, tmp_path_factory):
    pasta = tmp_path_factory.mktemp("sinteticos")
    tabelas = gerar_dimensoes(cfg, municipios_falsos)
    oms, _ = gerar_oms(cfg, tabelas)
    controle, tabelas, excecoes, injetado = injetar_falhas(cfg, tabelas, oms, municipios_falsos)
    medidas = medir_falhas(controle, tabelas, municipios_falsos, excecoes)
    resumo = montar_resumo(injetado, medidas, controle)
    for nome, tabela in tabelas.items():
        tabela.to_csv(pasta / f"{nome}.csv", index=False, encoding="utf-8-sig")
    excecoes.to_csv(pasta / "excecoes.csv", index=False, encoding="utf-8-sig")
    controle[COLUNAS_FINAIS].to_csv(pasta / "controle_sintetico.csv", index=False, encoding="utf-8-sig")
    resumo.to_csv(pasta / "falhas_injetadas.csv", index=False, encoding="utf-8-sig")
    dados = ler_dados(pasta, municipios_falsos)
    excel = montar(dados, pasta / "teste.xlsx")
    relatorio = pasta / "relatorio.xlsx"
    resumo_relatorio = montar_relatorio(cfg, dados, relatorio)
    return {"excel": excel, "relatorio": relatorio, "dados": dados, "resumo_relatorio": resumo_relatorio, "resumo": resumo}


def test_abas_na_ordem_do_arquivo_de_producao(arquivos):
    wb = load_workbook(arquivos["excel"])
    assert wb.sheetnames == ["LEIA-ME", "ENTRADA", "CONTROLE", "PAINEL", "SIMULADOR", "QUALIDADE", "LOG",
                             "PARÂMETROS", "LEADTIME", "POLOS", "CIDADES", "ANALISE"]


def test_tabelas_e_nomes_definidos(arquivos):
    wb = load_workbook(arquivos["excel"])
    tabelas = {nome for ws in wb.worksheets for nome in ws.tables}
    esperadas = {"tbl_Controle", "tbl_PrazoColeta", "tbl_Feriados", "tbl_Ocorrencias", "tbl_Excecoes", "tbl_LeadTime",
                 "tbl_Polos", "tbl_Cidades", "tbl_CenarioColeta", "tbl_CenarioEntrega", "tbl_Log"}
    assert esperadas <= tabelas
    nomes = set(wb.defined_names)
    assert {"PRAZO_COLETA_PADRAO", "MARGEM_EMBARQUE_DIAS", "LISTA_FERIADOS", "LISTA_OCORRENCIAS", "DATA_RELATORIO",
            "CEN_PRAZO_PADRAO", "CEN_ACRESCIMO_GERAL"} <= nomes


def test_controle_tem_as_46_colunas_e_todas_as_oms(arquivos, cfg):
    ws = load_workbook(arquivos["excel"])["CONTROLE"]
    assert len(COLUNAS) == 46
    assert [c.value for c in ws[1]] == COLUNAS
    assert ws.max_row == cfg["volume"]["total_oms"] + 1


def test_formulas_cabem_no_limite_do_excel(arquivos):
    ws = load_workbook(arquivos["excel"])["CONTROLE"]
    maior = max(len(str(c.value)) for c in ws[2] if isinstance(c.value, str) and c.value.startswith("="))
    assert maior < 8192


def test_legado_da_qualidade_vem_das_medicoes(arquivos):
    ws = load_workbook(arquivos["excel"])["QUALIDADE"]
    resumo = arquivos["resumo"].set_index("CODIGO")["MEDIDO"]
    legado = {ws.cell(i, 1).value: ws.cell(i, 4).value for i in range(5, 26)}
    for codigo in ["Q03", "Q05", "Q06", "Q07", "Q08", "Q09", "Q10", "Q11", "Q13", "Q15", "Q16", "Q17"]:
        assert legado[codigo] == int(resumo[codigo])
    assert legado["Q18"] == 0


def test_relatorio_de_exemplo(arquivos):
    ws = load_workbook(arquivos["relatorio"])["Plan1"]
    cabecalho = [c.value for c in ws[1]]
    assert len(cabecalho) == 29 and cabecalho[0] == "ID_OM" and cabecalho[16] == "DATA_DISP_COLETA"
    resumo = arquivos["resumo_relatorio"]
    assert resumo["novas"] == 4
    assert resumo["linhas"] == resumo["novas"] + resumo["ja_cadastradas"]
    assert sum(resumo["alertas"].values()) == resumo["linhas"]
    ids = [ws.cell(i, 1).value for i in range(2, 2 + resumo["linhas"])]
    assert len(set(ids)) == len(ids)