"""Monta o Excel público: a mesma estrutura do arquivo de produção, com os dados sintéticos."""
from __future__ import annotations

import datetime as dt
import re
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.formatting.rule import CellIsRule, FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.table import Table, TableFormula, TableStyleInfo

from .calendario import somar_dias_uteis, tabela_feriados

# ------------------------------------------------------------------ estilos
FN = "Calibri"
F_NORM = Font(name=FN, size=11)
F_BOLD = Font(name=FN, size=11, bold=True)
F_HDR = Font(name=FN, size=11, bold=True, color="FFFFFF")
F_TITLE = Font(name=FN, size=14, bold=True, color="1F3864")
F_NOTE = Font(name=FN, size=10, italic=True, color="595959")
FILL_IN = PatternFill("solid", fgColor="1F3864")
FILL_CALC = PatternFill("solid", fgColor="595959")
FILL_YEL = PatternFill("solid", fgColor="FFF2CC")
FILL_BLUE = PatternFill("solid", fgColor="DDEBF7")
_FINO = Side(style="thin", color="BFBFBF")
BORDA = Border(left=_FINO, right=_FINO, top=_FINO, bottom=_FINO)
CENTRO = Alignment(horizontal="center", vertical="center", wrap_text=True)
QUEBRA = Alignment(wrap_text=True, vertical="top")
FORMATO_DATA = "dd/mm/yyyy"
VERMELHO = PatternFill("solid", bgColor="FFC7CE", fgColor="FFC7CE")
AMARELO = PatternFill("solid", bgColor="FFEB9C", fgColor="FFEB9C")
VERDE = PatternFill("solid", bgColor="C6EFCE", fgColor="C6EFCE")


def _tabela(ws, nome: str, ref: str, cabecalhos: list[str], calculadas: dict[str, str] | None = None) -> None:
    tabela = Table(displayName=nome, ref=ref)
    tabela.tableStyleInfo = TableStyleInfo(name="TableStyleLight1", showRowStripes=True)
    tabela._initialise_columns()
    for coluna, nome_coluna in zip(tabela.tableColumns, cabecalhos):
        coluna.name = nome_coluna
        if calculadas and nome_coluna in calculadas:
            coluna.calculatedColumnFormula = TableFormula(attr_text=calculadas[nome_coluna].lstrip("="))
    ws.add_table(tabela)


def _cabecalho(ws, linha: int, coluna_inicial: int, nomes: list[str], calculadas: set[str] = frozenset()) -> None:
    for i, nome in enumerate(nomes):
        celula = ws.cell(linha, coluna_inicial + i, nome)
        celula.font, celula.alignment, celula.border = F_HDR, CENTRO, BORDA
        celula.fill = FILL_CALC if nome in calculadas else FILL_IN


def _largura(ws, larguras: dict[str, float]) -> None:
    for coluna, largura in larguras.items():
        ws.column_dimensions[coluna].width = largura


def _titulo(ws, celula: str, texto: str, nota_celula: str | None = None, nota: str | None = None) -> None:
    ws[celula] = texto
    ws[celula].font = F_TITLE
    if nota_celula and nota:
        ws[nota_celula] = nota
        ws[nota_celula].font = F_NOTE


def _como_data(texto: str):
    """'aaaa-mm-dd' vira data de verdade; qualquer outra coisa continua como texto."""
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", texto or ""):
        try:
            return dt.datetime.strptime(texto, "%Y-%m-%d")
        except ValueError:
            return texto
    return texto or None


def _vazio(valor):
    return None if valor in ("", None) or (isinstance(valor, float) and pd.isna(valor)) else valor


# ------------------------------------------------------------------ leitura dos dados
def ler_dados(destino: Path, municipios: pd.DataFrame) -> dict[str, pd.DataFrame]:
    def csv(nome: str) -> pd.DataFrame:
        return pd.read_csv(destino / f"{nome}.csv", encoding="utf-8-sig", keep_default_na=False, dtype=str)
    return {
        "controle": csv("controle_sintetico"), "polos": csv("polos"), "leadtime": csv("leadtime"),
        "prazos": csv("prazos_coleta_especial"), "feriados": csv("feriados"), "ocorrencias": csv("ocorrencias"),
        "excecoes": csv("excecoes"), "falhas": csv("falhas_injetadas"), "municipios": municipios,
    }


# ------------------------------------------------------------------ colunas do CONTROLE
ENTRADAS = ["OM", "ORIGEM", "UF", "QTD", "DATA DISP COLETA", "DATA SOLICITAÇÃO", "DATA EFETIVA DA COLETA", "DACTE", "OST",
            "MINUTA DE EMBARQUE", "DATA DO EMBARQUE", "DATA EFETIVA ENTREGA", "OCORRÊNCIA", "DATA OCORRÊNCIA", "OBSERVAÇÕES",
            "SIGLA_MANUAL", "PREV_COLETA_MANUAL"]
COLUNAS = ["SIGLA", "OM", "ORIGEM", "UF", "QTD", "DATA DISP COLETA", "DATA SOLICITAÇÃO", "PREVISÃO COLETA", "DIA DA SEMANA",
           "DATA EFETIVA DA COLETA", "STATUS DA COLETA", "DACTE", "OST", "REPRESENTANTE", "MINUTA DE EMBARQUE", "DATA DO EMBARQUE",
           "PREVISÃO DE ENTREGA", "LEADTIME", "STATUS EMBARQUE", "DATA EFETIVA ENTREGA", "STATUS ENTREGA", "OCORRÊNCIA",
           "DATA OCORRÊNCIA", "OBSERVAÇÕES", "TEMPO EM TRANSITO", "CHAVE", "SIGLA_MANUAL", "PREV_COLETA_MANUAL", "OVR_COLETA",
           "OVR_EMBARQUE", "OVR_ENTREGA", "ALERTAS", "MES_SOLICITACAO", "PRAZO_COLETA_OM", "DIAS_UTEIS_COLETA",
           "DIAS_UTEIS_ENTREGA", "COLETA_NO_PRAZO", "ENTREGA_NO_PRAZO", "ANO_MES", "COLETA_PENDENTE", "ENTREGA_PENDENTE",
           "SEM_PREVISAO", "PRAZO_COLETA_CEN", "COLETA_NO_PRAZO_CEN", "ACRESCIMO_ENTREGA_CEN", "ENTREGA_NO_PRAZO_CEN"]


def formulas_do_controle() -> dict[str, str]:
    r = lambda c: f"tbl_Controle[[#This Row],[{c}]]"
    sol, col, emb, ent = r("DATA SOLICITAÇÃO"), r("DATA EFETIVA DA COLETA"), r("DATA DO EMBARQUE"), r("DATA EFETIVA ENTREGA")
    disp, prev_c, prev_e, lead = r("DATA DISP COLETA"), r("PREVISÃO COLETA"), r("PREVISÃO DE ENTREGA"), r("LEADTIME")
    chave = r("CHAVE")
    def janela(c, ano_min):
        return f'OR(NOT(ISNUMBER({c})),{c}<DATE({ano_min},1,1),{c}>DATE(2027,12,31))'
    def invalida_se_preenchida(c, ano_min):
        return f'AND({c}<>"",{janela(c, ano_min)})'
    def indice(tabela, coluna):
        return f'INDEX({tabela}[{coluna}],MATCH({chave},{tabela}[CHAVE],0))'
    alertas = ",".join([
        f'IF({janela(sol, 2025)},"Q01","")',
        f'IF({invalida_se_preenchida(disp, 2025)},"Q02","")',
        f'IF({invalida_se_preenchida(emb, 2026)},"Q03","")',
        f'IF(OR({invalida_se_preenchida(col, 2026)},{invalida_se_preenchida(ent, 2026)}),"Q04","")',
        f'IF(AND(ISNUMBER({col}),ISNUMBER({sol}),{col}<{sol}),"Q05","")',
        f'IF(AND(ISNUMBER({emb}),ISNUMBER({col}),{emb}<=DATE(2027,12,31),{emb}<{col}),"Q06","")',
        f'IF(AND(ISNUMBER({ent}),ISNUMBER({emb}),{emb}<=DATE(2027,12,31),{ent}<{emb}),"Q07","")',
        f'IF(AND(ISNUMBER({ent}),ISNUMBER({sol}),{ent}<{sol}),"Q08","")',
        f'IF(AND({ent}<>"",{emb}=""),"Q09","")',
        f'IF(AND(ISNUMBER({disp}),ISNUMBER({sol}),{disp}>{sol}),"Q10","")',
        f'IF(OR({r("UF")}<>TRIM({r("UF")}),{r("ORIGEM")}<>TRIM({r("ORIGEM")})),"Q11","")',
        f'IF(COUNTIF(tbl_Controle[OM],{r("OM")})>1,"Q12","")',
        f'IF({lead}="","Q13","")',
        f'IF({r("SIGLA")}="AGUARDANDO CIDADE","Q14","")',
        f'IF({r("QTD")}="","Q15","")',
        f'IF(AND(ISNUMBER({r("QTD")}),{r("QTD")}=0),"Q16","")',
        f'IF(AND({ent}<>"",OR({r("DACTE")}="",{r("DACTE")}="-")),"Q17","")',
        f'IF(AND(COUNTIF(tbl_Cidades[CHAVE],{chave})=0,COUNTIF(tbl_Excecoes[CHAVE],{chave})=0),"Q18","")',
        f'IF(AND({r("OCORRÊNCIA")}<>"",COUNTIF(tbl_Ocorrencias[OCORRÊNCIA],{r("OCORRÊNCIA")})=0),"Q19","")',
    ])
    ovr = lambda coluna: f'IFERROR(INDEX(tbl_Ocorrencias[{coluna}],MATCH({r("OCORRÊNCIA")},tbl_Ocorrencias[OCORRÊNCIA],0))&"","")'
    return {
        "CHAVE": f'UPPER(TRIM({r("ORIGEM")}))&"|"&UPPER(TRIM({r("UF")}))',
        "SIGLA": f'IF({r("SIGLA_MANUAL")}<>"",{r("SIGLA_MANUAL")},IFERROR({indice("tbl_Polos", "SIGLA")},"AGUARDANDO CIDADE"))',
        "PREVISÃO COLETA": f'IF({r("PREV_COLETA_MANUAL")}<>"",{r("PREV_COLETA_MANUAL")},IF({sol}="","",WORKDAY({sol},IFERROR(INDEX(tbl_PrazoColeta[PRAZO],MATCH({chave},tbl_PrazoColeta[CHAVE],0)),PRAZO_COLETA_PADRAO),LISTA_FERIADOS)))',
        "DIA DA SEMANA": f'IF({prev_c}="","",TEXT({prev_c},"ddd"))',
        "OVR_COLETA": ovr("STATUS COLETA"), "OVR_EMBARQUE": ovr("STATUS EMBARQUE"), "OVR_ENTREGA": ovr("STATUS ENTREGA"),
        "STATUS DA COLETA": f'IF({r("OVR_COLETA")}<>"",{r("OVR_COLETA")},IF({col}="","COLETA NÃO REALIZADA",IF({col}<={prev_c},"REALIZADA NO PRAZO","REALIZADA FORA DO PRAZO")))',
        "REPRESENTANTE": f'IFERROR(IF({indice("tbl_Polos", "REPRESENTANTE")}="","",{indice("tbl_Polos", "REPRESENTANTE")}),"")',
        "LEADTIME": f'IFERROR(IF({indice("tbl_LeadTime", "TRANSIT_DIAS_UTEIS")}="","",{indice("tbl_LeadTime", "TRANSIT_DIAS_UTEIS")}),"")',
        "PREVISÃO DE ENTREGA": f'IFERROR(WORKDAY.INTL({sol},{lead},1,LISTA_FERIADOS),"")',
        "STATUS EMBARQUE": f'IF({r("OVR_EMBARQUE")}<>"",{r("OVR_EMBARQUE")},IF(OR({emb}="",NOT(ISNUMBER({emb}))),"ATENÇÃO AGUARDANDO CONFIRMAÇÃO DE EMBARQUE",IF(NOT(ISNUMBER({prev_e})),"SEM PREVISÃO - VERIFICAR LEADTIME",IF({prev_e}-{emb}<=MARGEM_EMBARQUE_DIAS,"EMBARQUE EXCEDE O PRAZO DE ENTREGA","ENTREGA SERÁ REALIZADA DENTRO DO PRAZO"))))',
        "STATUS ENTREGA": f'IF({r("OVR_ENTREGA")}<>"",{r("OVR_ENTREGA")},IF({ent}="","ENTREGA NÃO CONFIRMADA",IF(NOT(ISNUMBER({prev_e})),"SEM PREVISÃO - VERIFICAR LEADTIME",IF({ent}<={prev_e},"ENTREGA REALIZADA DENTRO DO PRAZO","ENTREGA REALIZADA FORA DO PRAZO"))))',
        "TEMPO EM TRANSITO": f'IFERROR(IF(OR({sol}="",{ent}=""),"",NETWORKDAYS({sol},{ent},LISTA_FERIADOS)),"")',
        "ALERTAS": f'_xlfn.TEXTJOIN("; ",TRUE,{alertas})',
        "MES_SOLICITACAO": f'IF(ISNUMBER({sol}),DATE(YEAR({sol}),MONTH({sol}),1),"")',
        "PRAZO_COLETA_OM": f'IFERROR(INDEX(tbl_PrazoColeta[PRAZO],MATCH({chave},tbl_PrazoColeta[CHAVE],0)),PRAZO_COLETA_PADRAO)',
        "DIAS_UTEIS_COLETA": f'IF(OR(NOT(ISNUMBER({sol})),NOT(ISNUMBER({col}))),"",MAX(0,NETWORKDAYS({sol}+1,{col},LISTA_FERIADOS)))',
        "DIAS_UTEIS_ENTREGA": f'IF(OR(NOT(ISNUMBER({sol})),NOT(ISNUMBER({ent}))),"",MAX(0,NETWORKDAYS({sol}+1,{ent},LISTA_FERIADOS)))',
        "COLETA_NO_PRAZO": f'IF({r("STATUS DA COLETA")}="REALIZADA NO PRAZO",1,IF({r("STATUS DA COLETA")}="REALIZADA FORA DO PRAZO",0,""))',
        "ENTREGA_NO_PRAZO": f'IF({r("STATUS ENTREGA")}="ENTREGA REALIZADA DENTRO DO PRAZO",1,IF({r("STATUS ENTREGA")}="ENTREGA REALIZADA FORA DO PRAZO",0,""))',
        "ANO_MES": f'IF(ISNUMBER({sol}),TEXT({sol},"yyyy-mm"),"")',
        "COLETA_PENDENTE": f'IF({r("STATUS DA COLETA")}="COLETA NÃO REALIZADA",1,0)',
        "ENTREGA_PENDENTE": f'IF({r("STATUS ENTREGA")}="ENTREGA NÃO CONFIRMADA",1,0)',
        "SEM_PREVISAO": f'IF(LEFT({r("STATUS ENTREGA")},12)="SEM PREVISÃO",1,0)',
        "PRAZO_COLETA_CEN": f'IFERROR(INDEX(tbl_CenarioColeta[PRAZO_CENARIO],MATCH({chave},tbl_CenarioColeta[CHAVE],0)),CEN_PRAZO_PADRAO)',
        "COLETA_NO_PRAZO_CEN": f'IF({r("COLETA_NO_PRAZO")}="","",IF({col}<=IF({r("PREV_COLETA_MANUAL")}<>"",{r("PREV_COLETA_MANUAL")},WORKDAY({sol},{r("PRAZO_COLETA_CEN")},LISTA_FERIADOS)),1,0))',
        "ACRESCIMO_ENTREGA_CEN": f'CEN_ACRESCIMO_GERAL+IFERROR(INDEX(tbl_CenarioEntrega[ACRESCIMO_DIAS],MATCH({r("SIGLA")},tbl_CenarioEntrega[SIGLA],0)),0)',
        "ENTREGA_NO_PRAZO_CEN": f'IF({r("ENTREGA_NO_PRAZO")}="","",IF({ent}<=WORKDAY.INTL({sol},{lead}+{r("ACRESCIMO_ENTREGA_CEN")},1,LISTA_FERIADOS),1,0))',
    }


# ------------------------------------------------------------------ abas
def _aba_controle(wb: Workbook, controle: pd.DataFrame) -> None:
    ws = wb.create_sheet("CONTROLE")
    ws.sheet_properties.tabColor = "1F3864"
    formulas = formulas_do_controle()
    _cabecalho(ws, 1, 1, COLUNAS, calculadas=set(formulas))
    ws.row_dimensions[1].height = 32
    colunas_data = {"DATA DISP COLETA", "DATA SOLICITAÇÃO", "DATA EFETIVA DA COLETA", "DATA DO EMBARQUE", "DATA EFETIVA ENTREGA",
                    "DATA OCORRÊNCIA", "PREV_COLETA_MANUAL", "PREVISÃO COLETA", "PREVISÃO DE ENTREGA", "MES_SOLICITACAO"}
    for i, linha in enumerate(controle.to_dict("records"), start=2):
        for j, nome in enumerate(COLUNAS, start=1):
            if nome in formulas:
                valor = "=" + formulas[nome]
            elif nome in ("OM", "QTD"):
                valor = int(linha[nome]) if linha[nome] != "" else None
            elif nome in colunas_data:
                valor = _como_data(linha[nome])
            else:
                valor = _vazio(linha[nome])
            celula = ws.cell(i, j, valor)
            if nome in colunas_data:
                celula.number_format = FORMATO_DATA
    ultima = len(controle) + 1
    _tabela(ws, "tbl_Controle", f"A1:{ws.cell(1, len(COLUNAS)).column_letter}{ultima}", COLUNAS,
            calculadas={nome: "=" + f for nome, f in formulas.items()})
    larguras = {"SIGLA": 10, "OM": 11, "ORIGEM": 26, "UF": 6, "QTD": 7, "DATA DISP COLETA": 14, "DATA SOLICITAÇÃO": 14, "PREVISÃO COLETA": 14,
                "DIA DA SEMANA": 10, "DATA EFETIVA DA COLETA": 14, "STATUS DA COLETA": 26, "DACTE": 12, "OST": 12, "REPRESENTANTE": 22,
                "MINUTA DE EMBARQUE": 16, "DATA DO EMBARQUE": 14, "PREVISÃO DE ENTREGA": 14, "LEADTIME": 10, "STATUS EMBARQUE": 40,
                "DATA EFETIVA ENTREGA": 14, "STATUS ENTREGA": 36, "OCORRÊNCIA": 36, "DATA OCORRÊNCIA": 14, "OBSERVAÇÕES": 40,
                "TEMPO EM TRANSITO": 12, "CHAVE": 28, "SIGLA_MANUAL": 14, "PREV_COLETA_MANUAL": 18, "OVR_COLETA": 18, "OVR_EMBARQUE": 18,
                "OVR_ENTREGA": 18, "ALERTAS": 28}
    for j, nome in enumerate(COLUNAS, start=1):
        ws.column_dimensions[ws.cell(1, j).column_letter].width = larguras.get(nome, 18)
    for nome in ("SIGLA_MANUAL", "PREV_COLETA_MANUAL"):
        letra = ws.cell(1, COLUNAS.index(nome) + 1).column_letter
        for i in range(2, ultima + 1):
            ws[f"{letra}{i}"].fill = FILL_YEL
    ws.freeze_panes = "C2"
    # validação de dados na digitação
    limites = DataValidation(type="date", operator="between", formula1="DATE(2026,1,1)", formula2="DATE(2027,12,31)", allow_blank=True,
                             errorTitle="Data inválida", error="Digite uma data entre 01/01/2026 e 31/12/2027, no formato dd/mm/aaaa.")
    for nome in ("DATA SOLICITAÇÃO", "DATA EFETIVA DA COLETA", "DATA DO EMBARQUE", "DATA EFETIVA ENTREGA", "DATA OCORRÊNCIA"):
        letra = ws.cell(1, COLUNAS.index(nome) + 1).column_letter
        limites.add(f"{letra}2:{letra}5000")
    ws.add_data_validation(limites)
    ocorrencia = DataValidation(type="list", formula1="=LISTA_OCORRENCIAS", allow_blank=True, errorTitle="Ocorrência inválida",
                                error="Escolha uma ocorrência da lista (aba PARÂMETROS).")
    letra = ws.cell(1, COLUNAS.index("OCORRÊNCIA") + 1).column_letter
    ocorrencia.add(f"{letra}2:{letra}5000")
    ws.add_data_validation(ocorrencia)
    quantidade = DataValidation(type="whole", operator="greaterThanOrEqual", formula1="0", allow_blank=True,
                                errorTitle="Quantidade inválida", error="Digite um número inteiro igual ou maior que zero.")
    letra = ws.cell(1, COLUNAS.index("QTD") + 1).column_letter
    quantidade.add(f"{letra}2:{letra}5000")
    ws.add_data_validation(quantidade)
    # cores dos status
    regras = {"STATUS DA COLETA": [("FORA DO PRAZO", VERMELHO), ("NÃO REALIZADA", AMARELO), ("ATRASADA", AMARELO), ("NO PRAZO", VERDE)],
              "STATUS EMBARQUE": [("EXCEDE", VERMELHO), ("SEM PREVISÃO", VERMELHO), ("ATENÇÃO", AMARELO), ("ATRASADO", AMARELO), ("DENTRO DO PRAZO", VERDE)],
              "STATUS ENTREGA": [("FORA DO PRAZO", VERMELHO), ("SEM PREVISÃO", VERMELHO), ("NÃO CONFIRMADA", AMARELO), ("ATRASADA", AMARELO), ("DENTRO DO PRAZO", VERDE)],
              "ALERTAS": [("Q", AMARELO)]}
    for nome, lista in regras.items():
        letra = ws.cell(1, COLUNAS.index(nome) + 1).column_letter
        for texto, preenchimento in lista:
            ws.conditional_formatting.add(f"{letra}2:{letra}{max(ultima, 5000)}",
                                          FormulaRule(formula=[f'ISNUMBER(SEARCH("{texto}",{letra}2))'], fill=preenchimento))


def _aba_parametros(wb: Workbook, dados: dict) -> None:
    ws = wb.create_sheet("PARÂMETROS")
    ws.sheet_properties.tabColor = "FFE699"
    _titulo(ws, "A1", "PARÂMETROS DO CONTROLE", "A2", "Células amarelas são editáveis. Toda regra de prazo vive nesta aba.")
    ws["A4"], ws["B4"] = "Prazo padrão de coleta (dias úteis)", 2
    ws["A5"], ws["B5"] = "Margem mínima entre embarque e previsão de entrega (dias)", 2
    for linha in (4, 5):
        ws.cell(linha, 1).font = F_BOLD
        celula = ws.cell(linha, 2)
        celula.fill, celula.font, celula.alignment, celula.border = FILL_YEL, Font(name=FN, size=11, bold=True, color="0000FF"), CENTRO, BORDA
    wb.defined_names["PRAZO_COLETA_PADRAO"] = DefinedName("PRAZO_COLETA_PADRAO", attr_text="'PARÂMETROS'!$B$4")
    wb.defined_names["MARGEM_EMBARQUE_DIAS"] = DefinedName("MARGEM_EMBARQUE_DIAS", attr_text="'PARÂMETROS'!$B$5")
    wb.defined_names["LISTA_FERIADOS"] = DefinedName("LISTA_FERIADOS", attr_text="tbl_Feriados[DATA]")
    wb.defined_names["LISTA_OCORRENCIAS"] = DefinedName("LISTA_OCORRENCIAS", attr_text="tbl_Ocorrencias[OCORRÊNCIA]")

    # prazos de coleta especiais (A:E)
    prazos = dados["prazos"]
    cab = ["CIDADE", "UF", "PRAZO", "MOTIVO", "CHAVE"]
    _cabecalho(ws, 7, 1, cab, {"CHAVE"})
    chave = 'UPPER(TRIM(tbl_PrazoColeta[[#This Row],[CIDADE]]))&"|"&UPPER(TRIM(tbl_PrazoColeta[[#This Row],[UF]]))'
    for i, p in enumerate(prazos.to_dict("records"), start=8):
        for j, v in enumerate([p["CIDADE"], p["UF"], int(p["PRAZO"]), p["MOTIVO"], "=" + chave], start=1):
            ws.cell(i, j, v)
    _tabela(ws, "tbl_PrazoColeta", f"A7:E{7 + len(prazos)}", cab, {"CHAVE": "=" + chave})
    # feriados (G:K)
    feriados = tabela_feriados()
    cab = ["DATA", "FERIADO", "SEMANA", "ÂMBITO", "OBSERVAÇÃO"]
    _cabecalho(ws, 7, 7, cab, {"SEMANA"})
    semana = 'TEXT(tbl_Feriados[[#This Row],[DATA]],"ddd")'
    for i, f in enumerate(feriados.to_dict("records"), start=8):
        for j, v in enumerate([f["DATA"].to_pydatetime(), f["FERIADO"], "=" + semana, f["AMBITO"], None], start=7):
            c = ws.cell(i, j, v)
            if j == 7:
                c.number_format = FORMATO_DATA
    _tabela(ws, "tbl_Feriados", f"G7:K{7 + len(feriados)}", cab, {"SEMANA": "=" + semana})
    # ocorrências (M:Q)
    oc = dados["ocorrencias"]
    cab = ["OCORRÊNCIA", "STATUS COLETA", "STATUS EMBARQUE", "STATUS ENTREGA", "EFEITO"]
    _cabecalho(ws, 7, 13, cab, {"EFEITO"})
    efeito = 'IF(tbl_Ocorrencias[[#This Row],[STATUS COLETA]]="","Não altera o status","Substitui o status calculado")'
    for i, o in enumerate(oc.to_dict("records"), start=8):
        for j, v in enumerate([o["OCORRÊNCIA"], _vazio(o["STATUS COLETA"]), _vazio(o["STATUS EMBARQUE"]), _vazio(o["STATUS ENTREGA"]), "=" + efeito], start=13):
            ws.cell(i, j, v)
    _tabela(ws, "tbl_Ocorrencias", f"M7:Q{7 + len(oc)}", cab, {"EFEITO": "=" + efeito})
    # exceções documentadas (S:U)
    ex = dados["excecoes"]
    cab = ["CHAVE", "MOTIVO", "OMS"]
    _cabecalho(ws, 7, 19, cab, {"OMS"})
    oms = 'COUNTIF(tbl_Controle[CHAVE],tbl_Excecoes[[#This Row],[CHAVE]])'
    ws["S6"] = "EXCEÇÕES DOCUMENTADAS (origens fora da base de municípios)"
    ws["S6"].font = Font(name=FN, size=11, bold=True, color="1F3864")
    for i, e in enumerate(ex.to_dict("records"), start=8):
        for j, v in enumerate([e["CHAVE"], e["MOTIVO"], "=" + oms], start=19):
            ws.cell(i, j, v)
    _tabela(ws, "tbl_Excecoes", f"S7:U{7 + len(ex)}", cab, {"OMS": "=" + oms})
    # testes de aceitação (A30)
    ws["A30"] = "TESTES DE ACEITAÇÃO"
    ws["A30"].font = Font(name=FN, size=11, bold=True, color="1F3864")
    cab = ["CIDADE", "UF", "SOLICITAÇÃO", "PREVISÃO", "ESPERADO", "RESULTADO"]
    _cabecalho(ws, 31, 1, cab, {"PREVISÃO", "RESULTADO"})
    feriados_serie = feriados["DATA"]
    casos = [(p["CIDADE"], p["UF"], int(p["PRAZO"])) for p in prazos.to_dict("records")]
    nao_especial = dados["polos"].iloc[0]
    casos.append((nao_especial["ORIGEM"], nao_especial["UF"], 2))
    for i, (cidade, uf, prazo) in enumerate(casos, start=32):
        solicitacao = dt.datetime(2026, 1, 5)
        esperado = somar_dias_uteis(solicitacao, prazo, feriados_serie).to_pydatetime()
        ws.cell(i, 1, cidade); ws.cell(i, 2, uf); ws.cell(i, 3, solicitacao).number_format = FORMATO_DATA
        ws.cell(i, 4, f'=WORKDAY(C{i},IFERROR(INDEX(tbl_PrazoColeta[PRAZO],MATCH(UPPER(TRIM(A{i}))&"|"&UPPER(TRIM(B{i})),tbl_PrazoColeta[CHAVE],0)),PRAZO_COLETA_PADRAO),LISTA_FERIADOS)').number_format = FORMATO_DATA
        ws.cell(i, 5, esperado).number_format = FORMATO_DATA
        ws.cell(i, 6, f'=IF(D{i}=E{i},"OK","REVISAR")')
    _largura(ws, {"A": 52, "B": 8, "C": 14, "D": 56, "E": 26, "F": 12, "G": 14, "H": 34, "I": 10, "J": 22, "K": 30, "L": 3,
                  "M": 40, "N": 34, "O": 34, "P": 34, "Q": 28, "R": 3, "S": 36, "T": 62, "U": 8})


def _aba_apoio(wb: Workbook, nome_aba: str, tabela: str, cabecalhos: list[str], linhas: list[list], chave_formula: str, cor: str) -> None:
    ws = wb.create_sheet(nome_aba)
    ws.sheet_properties.tabColor = cor
    _cabecalho(ws, 1, 1, cabecalhos, {"CHAVE"})
    for i, linha in enumerate(linhas, start=2):
        for j, v in enumerate(linha + ["=" + chave_formula], start=1):
            ws.cell(i, j, v)
    _tabela(ws, tabela, f"A1:{ws.cell(1, len(cabecalhos)).column_letter}{len(linhas) + 1}", cabecalhos, {"CHAVE": "=" + chave_formula})
    ws.freeze_panes = "A2"
    for j in range(1, len(cabecalhos) + 1):
        ws.column_dimensions[ws.cell(1, j).column_letter].width = 30 if j in (1, len(cabecalhos)) else 18


def _aba_qualidade(wb: Workbook, falhas: pd.DataFrame) -> None:
    ws = wb.create_sheet("QUALIDADE")
    ws.sheet_properties.tabColor = "C00000"
    t = lambda c: f"tbl_Controle[{c}]"
    def datas_invalidas(c, ano):
        return (f'SUMPRODUCT(({t(c)}<>"")*(1-ISNUMBER({t(c)})))+SUMPRODUCT(ISNUMBER({t(c)})*((({t(c)}<DATE({ano},1,1))+({t(c)}>DATE(2027,12,31)))>0))')
    sol = t("DATA SOLICITAÇÃO")
    ressalva = ["DATA EFETIVA DA COLETA", "DATA EFETIVA ENTREGA"]
    sobrescritas = ["SIGLA", "PREVISÃO COLETA", "DIA DA SEMANA", "STATUS DA COLETA", "REPRESENTANTE", "PREVISÃO DE ENTREGA", "LEADTIME",
                    "STATUS EMBARQUE", "STATUS ENTREGA", "TEMPO EM TRANSITO", "CHAVE"]
    verificacoes = [
        ("Q01", "DATA SOLICITAÇÃO vazia, em texto ou fora de 2025 a 2027", f'SUMPRODUCT(1-ISNUMBER({sol}))+SUMPRODUCT(ISNUMBER({sol})*((({sol}<DATE(2025,1,1))+({sol}>DATE(2027,12,31)))>0))', "Corrigir a data digitada no CONTROLE"),
        ("Q02", "DATA DISP COLETA em texto ou fora de 2025 a 2027", datas_invalidas("DATA DISP COLETA", 2025), "Conferir o relatório e a coluna"),
        ("Q03", "DATA DO EMBARQUE em texto ou fora de 2026 a 2027", datas_invalidas("DATA DO EMBARQUE", 2026), "Filtrar e corrigir a data (ano errado ou texto)"),
        ("Q04", "DATA EFETIVA DA COLETA ou DA ENTREGA em texto ou fora de 2026 a 2027", "+".join(datas_invalidas(c, 2026) for c in ressalva), "Filtrar e corrigir a data digitada"),
        ("Q05", "Coleta efetiva anterior à solicitação", f'SUMPRODUCT(ISNUMBER({t("DATA EFETIVA DA COLETA")})*ISNUMBER({sol})*({t("DATA EFETIVA DA COLETA")}<{sol}))', "Conferir a data efetiva da coleta e a solicitação"),
        ("Q06", "Embarque anterior à coleta efetiva", f'SUMPRODUCT(ISNUMBER({t("DATA DO EMBARQUE")})*ISNUMBER({t("DATA EFETIVA DA COLETA")})*({t("DATA DO EMBARQUE")}<=DATE(2027,12,31))*({t("DATA DO EMBARQUE")}<{t("DATA EFETIVA DA COLETA")}))', "Conferir as datas de embarque e coleta"),
        ("Q07", "Entrega anterior ao embarque", f'SUMPRODUCT(ISNUMBER({t("DATA EFETIVA ENTREGA")})*ISNUMBER({t("DATA DO EMBARQUE")})*({t("DATA DO EMBARQUE")}<=DATE(2027,12,31))*({t("DATA EFETIVA ENTREGA")}<{t("DATA DO EMBARQUE")}))', "Conferir as datas de embarque e entrega"),
        ("Q08", "Entrega anterior à solicitação", f'SUMPRODUCT(ISNUMBER({t("DATA EFETIVA ENTREGA")})*ISNUMBER({sol})*({t("DATA EFETIVA ENTREGA")}<{sol}))', "Conferir a data efetiva de entrega e a solicitação"),
        ("Q09", "Entrega registrada sem data de embarque", f'SUMPRODUCT(({t("DATA EFETIVA ENTREGA")}<>"")*({t("DATA DO EMBARQUE")}=""))', "Preencher a data do embarque da OM"),
        ("Q10", "Disponibilização posterior à solicitação", f'SUMPRODUCT(ISNUMBER({t("DATA DISP COLETA")})*ISNUMBER({sol})*({t("DATA DISP COLETA")}>{sol}))', "Conferir DATA DISP COLETA e DATA SOLICITAÇÃO"),
        ("Q11", "UF ou ORIGEM com espaço sobrando", f'SUMPRODUCT(--((({t("UF")}<>TRIM({t("UF")}))+({t("ORIGEM")}<>TRIM({t("ORIGEM")})))>0))', "Remover espaços (Localizar e Substituir)"),
        ("Q12", "OM duplicada", f'SUMPRODUCT(--(COUNTIF({t("OM")},{t("OM")})>1))', "Remover ou renumerar a OM duplicada"),
        ("Q13", "OM sem prazo no LEADTIME", f'SUMPRODUCT(--({t("LEADTIME")}=""))', "Cadastrar o prazo da cidade na aba LEADTIME"),
        ("Q14", "SIGLA pendente (AGUARDANDO CIDADE)", f'COUNTIF({t("SIGLA")},"AGUARDANDO CIDADE")', "Cadastrar a cidade na aba POLOS"),
        ("Q15", "QTD vazia", f'SUMPRODUCT(--({t("QTD")}=""))', "Preencher a quantidade de POS"),
        ("Q16", "QTD igual a zero", f'COUNTIF({t("QTD")},0)', "Conferir com o relatório (QUANTIDADE_RELATORIO)"),
        ("Q17", "Entrega registrada com DACTE vazio", f'SUMPRODUCT(({t("DATA EFETIVA ENTREGA")}<>"")*((({t("DACTE")}="")+({t("DACTE")}="-"))>0))', "Preencher o DACTE"),
        ("Q18", "Cidade fora da base e sem exceção documentada", f'SUMPRODUCT((COUNTIF(tbl_Cidades[CHAVE],{t("CHAVE")})=0)*(COUNTIF(tbl_Excecoes[CHAVE],{t("CHAVE")})=0))', "Conferir grafia e UF, ou registrar a exceção em tbl_Excecoes"),
        ("Q19", "OCORRÊNCIA fora da lista (grafia)", f'SUMPRODUCT(({t("OCORRÊNCIA")}<>"")*(COUNTIF(tbl_Ocorrencias[OCORRÊNCIA],{t("OCORRÊNCIA")})=0))', "Escolher a ocorrência pela lista"),
        ("Q20", "Células com erro de fórmula no CONTROLE", "SUMPRODUCT(--ISERROR(tbl_Controle[#Data]))", "Corrigir a fórmula ou o dado com erro"),
        ("Q21", "Fórmula sobrescrita por valor digitado nas colunas calculadas", "+".join(f'SUMPRODUCT(--NOT(_xlfn.ISFORMULA(tbl_Controle[{c}])))' for c in sobrescritas), "Restaurar a fórmula (ou usar SIGLA_MANUAL / PREV_COLETA_MANUAL)"),
    ]
    legado = {linha.CODIGO: int(linha.MEDIDO) for linha in falhas.itertuples() if linha.CODIGO.startswith("Q")}
    legado["Q18"] = int(falhas.loc[falhas["CODIGO"] == "Q18 após exceções", "MEDIDO"].iloc[0])
    _titulo(ws, "A1", "QUALIDADE DOS DADOS: CONTROLE", "A2", "LEGADO = problema já conhecido na data de início. NOVO = passou do legado e precisa de correção.")
    ws["D2"], ws["E2"] = "Problemas novos:", f'=COUNTIF(E5:E{4 + len(verificacoes)},"NOVO")'
    ws["D2"].font, ws["E2"].font, ws["E2"].alignment = F_BOLD, Font(name=FN, size=14, bold=True), CENTRO
    _cabecalho(ws, 4, 1, ["CÓDIGO", "VERIFICAÇÃO", "OMs AFETADAS", "LEGADO CONHECIDO", "SITUAÇÃO", "COMO CORRIGIR"])
    ws.row_dimensions[4].height = 32
    for i, (codigo, texto, formula, como) in enumerate(verificacoes, start=5):
        ws.cell(i, 1, codigo).alignment = CENTRO
        ws.cell(i, 2, texto)
        ws.cell(i, 3, "=" + formula).alignment = CENTRO
        d = ws.cell(i, 4, legado.get(codigo, 0))
        d.fill, d.font, d.alignment = FILL_YEL, Font(name=FN, size=11, color="0000FF"), CENTRO
        ws.cell(i, 5, f'=IF(C{i}=0,"OK",IF(C{i}<=D{i},"LEGADO","NOVO"))').alignment = CENTRO
        ws.cell(i, 6, como)
        for j in range(1, 7):
            ws.cell(i, j).border = BORDA
            if j not in (4,):
                ws.cell(i, j).font = F_NORM
    ultima = 4 + len(verificacoes)
    for texto, preenchimento in (("OK", VERDE), ("LEGADO", AMARELO), ("NOVO", VERMELHO)):
        ws.conditional_formatting.add(f"E5:E{ultima}", FormulaRule(formula=[f'E5="{texto}"'], fill=preenchimento))
    _largura(ws, {"A": 10, "B": 62, "C": 16, "D": 18, "E": 14, "F": 56})
    ws.freeze_panes = "A5"


def _aba_simulador(wb: Workbook, dados: dict) -> None:
    ws = wb.create_sheet("SIMULADOR")
    ws.sheet_properties.tabColor = "FFC000"
    ws.sheet_view.showGridLines = False
    _titulo(ws, "B1", "SIMULADOR DE PRAZOS", "B2", "Mude os valores amarelos. Os resultados mudam na hora; as tabelas dinâmicas mudam com Dados > Atualizar Tudo.")
    ws["B1"].font = Font(name=FN, size=18, bold=True, color="1F3864")
    sec = Font(name=FN, size=12, bold=True, color="1F3864")
    ws["B4"], ws["C4"], ws["D4"] = "1) PRAZO DE COLETA (dias úteis)", "CENÁRIO", "ATUAL"
    ws["B4"].font = sec
    for c in ("C4", "D4"):
        ws[c].font, ws[c].alignment = Font(name=FN, size=9, bold=True, color="595959"), CENTRO
    ws["B5"], ws["C5"], ws["D5"] = "Prazo padrão", 2, "=PRAZO_COLETA_PADRAO"
    ws["C5"].fill, ws["C5"].font, ws["C5"].alignment = FILL_YEL, Font(name=FN, size=11, bold=True, color="0000FF"), CENTRO
    ws["D5"].fill, ws["D5"].alignment = FILL_BLUE, CENTRO
    wb.defined_names["CEN_PRAZO_PADRAO"] = DefinedName("CEN_PRAZO_PADRAO", attr_text="SIMULADOR!$C$5")
    ws["B7"] = "Prazos especiais por cidade"
    ws["B7"].font = F_BOLD
    prazos = dados["prazos"].to_dict("records")
    cab = ["CHAVE", "PRAZO_ATUAL", "PRAZO_CENARIO"]
    _cabecalho(ws, 8, 2, cab)
    for i, p in enumerate(prazos, start=9):
        chave = f'{p["CIDADE"].upper().strip()}|{p["UF"].upper().strip()}'
        ws.cell(i, 2, chave)
        ws.cell(i, 3, '=IFERROR(INDEX(tbl_PrazoColeta[PRAZO],MATCH(tbl_CenarioColeta[[#This Row],[CHAVE]],tbl_PrazoColeta[CHAVE],0)),"")').fill = FILL_BLUE
        d = ws.cell(i, 4, int(p["PRAZO"]))
        d.fill, d.font = FILL_YEL, Font(name=FN, size=11, color="0000FF")
    _tabela(ws, "tbl_CenarioColeta", f"B8:D{8 + len(prazos)}", cab,
            {"PRAZO_ATUAL": '=IFERROR(INDEX(tbl_PrazoColeta[PRAZO],MATCH(tbl_CenarioColeta[[#This Row],[CHAVE]],tbl_PrazoColeta[CHAVE],0)),"")'})
    ws["B14"], ws["B15"], ws["C15"] = "2) ACRÉSCIMO NO LEADTIME (dias úteis)", "Acréscimo geral (todos os polos)", 0
    ws["B14"].font = sec
    ws["C15"].fill, ws["C15"].font, ws["C15"].alignment = FILL_YEL, Font(name=FN, size=11, bold=True, color="0000FF"), CENTRO
    wb.defined_names["CEN_ACRESCIMO_GERAL"] = DefinedName("CEN_ACRESCIMO_GERAL", attr_text="SIMULADOR!$C$15")
    ws["B17"] = "Acréscimo por polo"
    ws["B17"].font = F_BOLD
    polos = sorted(dados["polos"]["SIGLA"].unique())
    _cabecalho(ws, 18, 2, ["SIGLA", "ACRESCIMO_DIAS"])
    for i, polo in enumerate(polos, start=19):
        ws.cell(i, 2, polo)
        c = ws.cell(i, 3, 0)
        c.fill, c.font, c.alignment = FILL_YEL, Font(name=FN, size=11, color="0000FF"), CENTRO
    _tabela(ws, "tbl_CenarioEntrega", f"B18:C{18 + len(polos)}", ["SIGLA", "ACRESCIMO_DIAS"])
    entradas = DataValidation(type="whole", operator="between", formula1="0", formula2="30", errorTitle="Valor inválido", error="Digite um número inteiro de 0 a 30.")
    for faixa in ("C5", f"D9:D{8 + len(prazos)}", "C15", f"C19:C{18 + len(polos)}"):
        entradas.add(faixa)
    ws.add_data_validation(entradas)
    # resultados
    ws["F4"] = "RESULTADO DO CENÁRIO"
    ws["F4"].font = sec
    for linha, titulo in ((5, "COLETA"), (12, "ENTREGA")):
        for col in ("F", "G"):
            ws[f"{col}{linha}"].fill, ws[f"{col}{linha}"].font = FILL_IN, F_HDR
        ws[f"F{linha}"] = titulo
    base = {6: "COLETA_NO_PRAZO", 13: "ENTREGA_NO_PRAZO"}
    for linha, coluna in base.items():
        cen = coluna + "_CEN"
        ws[f"F{linha}"], ws[f"G{linha}"] = "% no prazo: atual", f"=AVERAGE(tbl_Controle[{coluna}])"
        ws[f"F{linha + 1}"], ws[f"G{linha + 1}"] = "% no prazo: cenário", f"=AVERAGE(tbl_Controle[{cen}])"
        ws[f"F{linha + 2}"], ws[f"G{linha + 2}"] = "Variação (pontos percentuais)", f"=(G{linha + 1}-G{linha})*100"
        ws[f"F{linha + 3}"], ws[f"G{linha + 3}"] = "OMs que passam a ficar no prazo", f"=SUMPRODUCT((tbl_Controle[{coluna}]=0)*(tbl_Controle[{cen}]=1))"
        ws[f"F{linha + 4}"], ws[f"G{linha + 4}"] = "OMs que passam a ficar fora do prazo", f"=SUMPRODUCT((tbl_Controle[{coluna}]=1)*(tbl_Controle[{cen}]=0))"
        for k in range(5):
            ws[f"G{linha + k}"].fill, ws[f"G{linha + k}"].alignment = FILL_BLUE, CENTRO
        ws[f"G{linha}"].number_format = ws[f"G{linha + 1}"].number_format = "0.0%"
        ws[f"G{linha + 2}"].number_format = '+0.0" p.p.";-0.0" p.p.";0.0" p.p."'
        ws.conditional_formatting.add(f"G{linha + 2}", CellIsRule(operator="greaterThan", formula=["0"], fill=VERDE))
        ws.conditional_formatting.add(f"G{linha + 2}", CellIsRule(operator="lessThan", formula=["0"], fill=VERMELHO))
    _largura(ws, {"A": 3, "B": 34, "C": 14, "D": 16, "E": 3, "F": 42, "G": 16})


def _aba_painel(wb: Workbook) -> None:
    ws = wb.create_sheet("PAINEL")
    ws.sheet_properties.tabColor = "70AD47"
    ws.sheet_view.showGridLines = False
    ws["B1"] = "PAINEL DE ACOMPANHAMENTO: LOGÍSTICA REVERSA"
    ws["B1"].font = Font(name=FN, size=18, bold=True, color="1F3864")
    ws["B2"] = '="Última solicitação registrada: "&TEXT(MAX(tbl_Controle[DATA SOLICITAÇÃO]),"dd/mm/yyyy")'
    ws["B2"].font = F_NOTE
    ws["B3"] = "Indicadores calculados por fórmula. Gráficos e filtros (tabelas dinâmicas) são acrescentados no Excel, conforme o guia do projeto."
    ws["B3"].font = F_NOTE
    cartoes = [
        ("B4", "OMs registradas", "=ROWS(tbl_Controle[OM])", "#,##0"),
        ("C4", "POS (quantidade)", "=SUM(tbl_Controle[QTD])", "#,##0"),
        ("D4", "Coletas no prazo", '=COUNTIF(tbl_Controle[STATUS DA COLETA],"REALIZADA NO PRAZO")/(COUNTIF(tbl_Controle[STATUS DA COLETA],"REALIZADA NO PRAZO")+COUNTIF(tbl_Controle[STATUS DA COLETA],"REALIZADA FORA DO PRAZO"))', "0.0%"),
        ("E4", "Entregas no prazo", '=COUNTIF(tbl_Controle[STATUS ENTREGA],"ENTREGA REALIZADA DENTRO DO PRAZO")/(COUNTIF(tbl_Controle[STATUS ENTREGA],"ENTREGA REALIZADA DENTRO DO PRAZO")+COUNTIF(tbl_Controle[STATUS ENTREGA],"ENTREGA REALIZADA FORA DO PRAZO"))', "0.0%"),
        ("B7", "Coletas pendentes", '=COUNTIF(tbl_Controle[STATUS DA COLETA],"COLETA NÃO REALIZADA")', "#,##0"),
        ("C7", "Entregas pendentes", '=COUNTIF(tbl_Controle[STATUS ENTREGA],"ENTREGA NÃO CONFIRMADA")', "#,##0"),
        ("D7", "OMs sem previsão", '=COUNTIF(tbl_Controle[STATUS ENTREGA],"SEM PREVISÃO*")', "#,##0"),
        ("E7", "Problemas novos (QUALIDADE)", "=QUALIDADE!E2", "0"),
    ]
    for celula, rotulo, formula, formato in cartoes:
        coluna, linha = celula[0], int(celula[1:])
        r, v = ws[f"{coluna}{linha}"], ws[f"{coluna}{linha + 1}"]
        r.value, v.value = rotulo, formula
        r.font, v.font = Font(name=FN, size=10, color="595959"), Font(name=FN, size=20, bold=True, color="1F3864")
        r.fill = v.fill = FILL_BLUE
        r.alignment = v.alignment = CENTRO
        v.number_format = formato
        ws.row_dimensions[linha].height, ws.row_dimensions[linha + 1].height = 20, 36
    ws.conditional_formatting.add("E8", CellIsRule(operator="greaterThan", formula=["0"], fill=VERMELHO))
    ws.conditional_formatting.add("E8", CellIsRule(operator="equal", formula=["0"], fill=VERDE))
    _largura(ws, {"A": 3, "B": 24, "C": 24, "D": 24, "E": 24})


def _aba_log(wb: Workbook) -> None:
    ws = wb.create_sheet("LOG")
    ws.sheet_properties.tabColor = "A6A6A6"
    ws.sheet_view.showGridLines = False
    _titulo(ws, "A1", "LOG DIÁRIO DO RELATÓRIO", "A2", "Uma linha por dia. Copie K3:K5 da ENTRADA e cole transposto (valores) nas colunas B a D.")
    cab = ["DATA", "LINHAS_NO_RELATORIO", "OMS_NOVAS", "COM_AVISO", "JA_CADASTRADAS", "OBSERVACAO"]
    _cabecalho(ws, 4, 1, cab, {"JA_CADASTRADAS"})
    ws.row_dimensions[4].height = 32
    formula = "tbl_Log[[#This Row],[LINHAS_NO_RELATORIO]]-tbl_Log[[#This Row],[OMS_NOVAS]]"
    for j, v in enumerate([dt.datetime(2026, 9, 17), 0, 0, 0, "=" + formula, "Exemplo: substitua por uma linha real"], start=1):
        ws.cell(5, j, v)
    ws["A5"].number_format = FORMATO_DATA
    _tabela(ws, "tbl_Log", "A4:F5", cab, {"JA_CADASTRADAS": "=" + formula})
    _largura(ws, {"A": 14, "B": 22, "C": 14, "D": 14, "E": 18, "F": 44})


def _aba_entrada(wb: Workbook) -> None:
    ws = wb.create_sheet("ENTRADA")
    ws.sheet_properties.tabColor = "ED7D31"
    ws["A1"] = "ENTRADA DIÁRIA: RELATÓRIO DO CLIENTE"
    ws["A1"].font = F_TITLE
    ws["A2"] = "Atualize com Dados > Atualizar Tudo. O arquivo do dia fica na pasta de entrada, com o nome relatorio_cliente.xlsx."
    ws["A2"].font = F_NOTE
    ws["A3"], ws["A3"].font = "Data do relatório (vira DATA SOLICITAÇÃO):", F_BOLD
    ws["E3"] = "=TODAY()"
    ws["E3"].number_format, ws["E3"].fill = FORMATO_DATA, FILL_YEL
    ws["E3"].font, ws["E3"].alignment, ws["E3"].border = Font(name=FN, size=11, bold=True, color="0000FF"), CENTRO, BORDA
    ws["F3"] = "Já vem com a data de hoje. Digite outra data se for lançar o relatório de outro dia."
    ws["F3"].font = F_NOTE
    wb.defined_names["DATA_RELATORIO"] = DefinedName("DATA_RELATORIO", attr_text="ENTRADA!$E$3")
    passos = ["1) Salve o relatório do dia na pasta de entrada, com o nome relatorio_cliente.xlsx, substituindo o anterior.",
              "2) Confira a data em E3 e use Dados > Atualizar Tudo.",
              "3) Resolva os avisos da coluna ALERTA. Depois filtre SITUACAO = NOVA.",
              "4) Copie as colunas A a F e cole como VALORES na primeira linha vazia do CONTROLE, coluna B. Depois registre o dia na aba LOG."]
    for i, passo in enumerate(passos, start=4):
        ws.cell(i, 1, passo).font = Font(name=FN, size=10, color="404040")
    ws["A9"] = "A tabela tbl_Entrada é criada pelo Power Query (consulta qry_Relatorio), a partir da linha 8. Veja o guia do projeto."
    ws["A9"].font = F_NOTE
    _largura(ws, {"A": 11, "B": 28, "C": 6, "D": 7, "E": 16, "F": 16, "G": 22, "H": 18, "I": 30, "J": 18, "K": 38})


def _aba_analise(wb: Workbook) -> None:
    ws = wb.create_sheet("ANALISE")
    ws.sheet_properties.tabColor = "A9D08E"
    ws["A1"] = "ANÁLISE: tabelas dinâmicas que alimentam o PAINEL"
    ws["A1"].font = F_TITLE
    ws["A2"] = "As tabelas dinâmicas (pvt_PoloPrazo, pvt_MesPrazo, pvt_Volume, pvt_UF e pvt_Resumo) são criadas no Excel. Atualize com Dados > Atualizar Tudo."
    ws["A2"].font = F_NOTE


def _aba_leia_me(wb: Workbook) -> None:
    ws = wb.create_sheet("LEIA-ME")
    ws.sheet_properties.tabColor = "4472C4"
    ws.sheet_view.showGridLines = False
    _largura(ws, {"A": 3, "B": 30, "C": 66, "D": 30})
    ws["B1"] = "CONTROLE DE REVERSAS: LOGÍSTICA REVERSA"
    ws["B1"].font = Font(name=FN, size=20, bold=True, color="1F3864")
    ws["B2"] = '="Versão pública | Dados sintéticos | Dados até "&TEXT(MAX(tbl_Controle[DATA SOLICITAÇÃO]),"dd/mm/yyyy")'
    ws["B2"].font = F_NOTE
    linha = 4

    def faixa(texto):
        nonlocal linha
        for col in "BCD":
            ws[f"{col}{linha}"].fill = FILL_IN
        ws[f"B{linha}"], ws[f"B{linha}"].font = texto, Font(name=FN, size=12, bold=True, color="FFFFFF")
        linha += 1

    def texto_mesclado(texto, altura=32, fonte=F_NORM):
        nonlocal linha
        ws.merge_cells(f"B{linha}:D{linha}")
        ws[f"B{linha}"], ws[f"B{linha}"].font, ws[f"B{linha}"].alignment = texto, fonte, QUEBRA
        ws.row_dimensions[linha].height = altura
        linha += 1

    def tabela3(cabecalhos, linhas):
        nonlocal linha
        for col, nome in zip("BCD", cabecalhos):
            c = ws[f"{col}{linha}"]
            c.value, c.font, c.fill, c.alignment, c.border = nome, F_HDR, FILL_CALC, CENTRO, BORDA
        linha += 1
        for a, b, c in linhas:
            for col, valor in zip("BCD", (a, b, c)):
                ws[f"{col}{linha}"].value, ws[f"{col}{linha}"].alignment, ws[f"{col}{linha}"].border = valor, QUEBRA, BORDA
                ws[f"{col}{linha}"].font = F_BOLD if col == "B" else F_NORM
            ws.row_dimensions[linha].height = 34
            linha += 1

    faixa("PARA QUE SERVE")
    texto_mesclado("Controla as OMs de coleta de POS (logística reversa) enviadas por um cliente: da solicitação à coleta, ao embarque e à entrega na base. Calcula prazos, status e indicadores sozinho e avisa quando um dado está errado. Todos os dados deste arquivo são sintéticos (fictícios).", 48)
    linha += 1
    faixa("COMO O ARQUIVO FUNCIONA")
    texto_mesclado("Relatório do cliente  →  ENTRADA  →  CONTROLE  →  PAINEL · SIMULADOR · QUALIDADE", 28, Font(name=FN, size=12, bold=True, color="1F3864"))
    texto_mesclado("A ENTRADA limpa e confere o relatório. O CONTROLE guarda uma linha por OM e calcula prazos e status. O PAINEL, o SIMULADOR e a QUALIDADE leem o CONTROLE.", 34)
    linha += 1
    faixa("ROTINA DIÁRIA")
    tabela3(["PASSO", "O QUE FAZER", "ONDE"], [
        ("1. Salvar o relatório", "Salve o relatório do dia na pasta de entrada com o nome relatorio_cliente.xlsx, substituindo o anterior.", "Pasta de entrada"),
        ("2. Atualizar", "Confira a data em E3 e use Dados > Atualizar Tudo.", "Aba ENTRADA"),
        ("3. Conferir os avisos", "Resolva os avisos da coluna ALERTA e filtre SITUACAO = NOVA.", "Aba ENTRADA"),
        ("4. Levar para o controle", "Copie as colunas A a F e cole como VALORES na primeira linha vazia do CONTROLE, coluna B.", "ENTRADA e CONTROLE"),
        ("5. Registrar o dia", "Registre uma linha no LOG e confira a QUALIDADE (Problemas novos = 0).", "Abas LOG e QUALIDADE"),
    ])
    linha += 1
    faixa("MAPA DAS ABAS")
    tabela3(["ABA", "PARA QUE SERVE", "QUEM EDITA"], [
        ("ENTRADA", "Limpa o relatório e marca cada OM como NOVA ou JÁ CADASTRADA, com avisos.", "Ninguém (só a data em E3)"),
        ("CONTROLE", "Uma linha por OM, com prazos, status e alertas calculados.", "Você (colunas azul-escuro)"),
        ("PAINEL", "Indicadores, gráficos e filtros por polo, UF e mês.", "Ninguém"),
        ("SIMULADOR", "Testa o efeito de mudar prazos de coleta e de entrega.", "Você (células amarelas)"),
        ("QUALIDADE", "21 verificações automáticas dos dados, com o legado conhecido.", "Responsável (só o legado)"),
        ("LOG", "Registro diário do relatório.", "Você"),
        ("PARÂMETROS", "Prazos de coleta, feriados, ocorrências e exceções documentadas.", "Responsável pelo controle"),
        ("LEADTIME, POLOS, CIDADES", "Prazo por cidade; polo, representante e modal por cidade; lista de municípios.", "Responsável pelo controle"),
        ("ANALISE", "Tabelas dinâmicas que alimentam o PAINEL.", "Ninguém"),
    ])
    linha += 1
    faixa("CORES E CÓDIGOS")
    for texto, preenchimento, fonte, explicacao in (("Azul-escuro", FILL_IN, F_HDR, "Cabeçalho de coluna que você digita ou cola."),
                                                    ("Cinza", FILL_CALC, F_HDR, "Coluna de fórmula: não digite por cima (a QUALIDADE avisa)."),
                                                    ("Amarelo", FILL_YEL, Font(name=FN, size=11, bold=True, color="0000FF"), "Valor editável ou parâmetro.")):
        ws[f"B{linha}"], ws[f"B{linha}"].fill, ws[f"B{linha}"].font = texto, preenchimento, fonte
        ws.merge_cells(f"C{linha}:D{linha}")
        ws[f"C{linha}"], ws[f"C{linha}"].font = explicacao, F_NORM
        linha += 1
    ws[f"B{linha}"], ws[f"B{linha}"].font = "Q01 a Q21", F_BOLD
    ws.merge_cells(f"C{linha}:D{linha}")
    ws[f"C{linha}"], ws[f"C{linha}"].font, ws[f"C{linha}"].alignment = "Cada código é uma verificação da aba QUALIDADE. A coluna ALERTAS do CONTROLE mostra os que falham em cada OM.", F_NORM, QUEBRA
    ws.row_dimensions[linha].height = 32
    linha += 2
    faixa("REGRAS DE NEGÓCIO")
    for a, b in (("Prazo de coleta", "2 dias úteis a partir da DATA SOLICITAÇÃO. Cidades com prazo especial ficam na tabela de prazos da aba PARÂMETROS."),
                 ("Previsão de entrega", "DATA SOLICITAÇÃO mais o LEADTIME da cidade, em dias úteis (sem sábados, domingos e feriados)."),
                 ("Status de embarque", "EMBARQUE EXCEDE O PRAZO quando a previsão de entrega está a no máximo 2 dias do embarque (parâmetro em PARÂMETROS)."),
                 ("Ocorrências", "Algumas ocorrências substituem o status calculado. A lista fica em PARÂMETROS.")):
        ws[f"B{linha}"], ws[f"B{linha}"].font = a, F_BOLD
        ws.merge_cells(f"C{linha}:D{linha}")
        ws[f"C{linha}"], ws[f"C{linha}"].font, ws[f"C{linha}"].alignment = b, F_NORM, QUEBRA
        ws.row_dimensions[linha].height = 32
        linha += 1
    linha += 1
    faixa("CUIDADOS")
    for texto in ("Use o Excel 365 para Windows: o arquivo usa Power Query e funções recentes.",
                  "Cole as OMs novas sempre como VALORES. Não renomeie nem exclua abas, tabelas ou colunas.",
                  "Resolva os avisos da coluna ALERTAS e da aba QUALIDADE antes de colar novas OMs.",
                  "Os dados são sintéticos: nenhum número, nome ou prazo corresponde a uma operação real."):
        texto_mesclado(texto, 22)


def montar(dados: dict, caminho: Path) -> Path:
    """Cria o arquivo Excel público e devolve o caminho."""
    wb = Workbook()
    wb.remove(wb.active)
    _aba_leia_me(wb)
    _aba_entrada(wb)
    _aba_controle(wb, dados["controle"])
    _aba_painel(wb)
    _aba_simulador(wb, dados)
    _aba_qualidade(wb, dados["falhas"])
    _aba_log(wb)
    _aba_parametros(wb, dados)

    leadtime, polos, municipios = dados["leadtime"], dados["polos"], dados["municipios"]
    chave = lambda tabela, a, b: f'UPPER(TRIM({tabela}[[#This Row],[{a}]]))&"|"&UPPER(TRIM({tabela}[[#This Row],[{b}]]))'
    _aba_apoio(wb, "LEADTIME", "tbl_LeadTime", ["MUNICIPIO", "UF", "TRANSIT_DIAS_UTEIS", "OBSERVACOES", "CHAVE"],
               [[r["MUNICIPIO"], r["UF"], int(r["TRANSIT_DIAS_UTEIS"]), _vazio(r["OBSERVACOES"])] for r in leadtime.to_dict("records")],
               chave("tbl_LeadTime", "MUNICIPIO", "UF"), "7F7F7F")
    _aba_apoio(wb, "POLOS", "tbl_Polos", ["ORIGEM", "UF", "SIGLA", "REPRESENTANTE", "MODAL", "CHAVE"],
               [[r["ORIGEM"], r["UF"], r["SIGLA"], r["REPRESENTANTE"], r["MODAL"]] for r in polos.to_dict("records")],
               chave("tbl_Polos", "ORIGEM", "UF"), "7F7F7F")
    _aba_apoio(wb, "CIDADES", "tbl_Cidades", ["UF", "CIDADE", "CHAVE"],
               [[r["UF"], r["CIDADE"]] for r in municipios.to_dict("records")],
               chave("tbl_Cidades", "CIDADE", "UF"), "7F7F7F")
    _aba_analise(wb)
    wb.calculation.fullCalcOnLoad = True
    caminho.parent.mkdir(parents=True, exist_ok=True)
    wb.save(caminho)
    return caminho
