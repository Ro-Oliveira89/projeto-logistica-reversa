"""As 21 verificações de qualidade (Q01 a Q21) em Python, com as mesmas regras da aba QUALIDADE do Excel e do SQL."""
import re
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from gerador.dimensoes import carregar_municipios

from .apoio import ler_apoio
from .calculos import calcular_controle
from .leitura import ler_controle, ler_csv_como_texto
from .limpeza import JANELAS_DE_DATA, converter_data, limpar_controle


@dataclass
class Contexto:
    """Tudo o que as verificações precisam: o dado cru, o limpo, o calculado e as listas de referência."""
    bruto: pd.DataFrame
    limpo: pd.DataFrame
    calculado: pd.DataFrame
    apoio: dict
    municipios: set      # pares (UF, CIDADE) da lista pública de municípios
    excecoes: set        # chaves de origens fora da base já documentadas
    legado: dict         # problemas já conhecidos no início, por código
    prazo_padrao: int
    margem_embarque: int

    def com_bruto(self, novo_bruto: pd.DataFrame) -> "Contexto":
        """O mesmo contexto, mas com outro dado cru (útil nos testes, para criar um problema de propósito)."""
        limpo = limpar_controle(novo_bruto)
        calculado = calcular_controle(limpo, self.apoio, self.prazo_padrao, self.margem_embarque)
        return Contexto(novo_bruto, limpo, calculado, self.apoio, self.municipios, self.excecoes, self.legado,
                        self.prazo_padrao, self.margem_embarque)


def _legado_conhecido(falhas: pd.DataFrame) -> dict:
    legado = {}
    for codigo, medido in zip(falhas["CODIGO"], falhas["MEDIDO"]):
        if re.fullmatch(r"Q\d{2}", codigo) and codigo != "Q18":
            legado[codigo] = int(medido)
        elif codigo.startswith("Q18 "):
            legado["Q18"] = int(medido)
    return legado


def carregar_contexto(pasta: Path, municipios_xlsx: Path, prazo_padrao: int, margem_embarque: int) -> Contexto:
    bruto = ler_controle(pasta)
    apoio = ler_apoio(pasta)
    municipios = carregar_municipios(municipios_xlsx)
    excecoes = ler_csv_como_texto(pasta / "excecoes.csv")
    falhas = ler_csv_como_texto(pasta / "falhas_injetadas.csv")
    limpo = limpar_controle(bruto)
    return Contexto(
        bruto=bruto, limpo=limpo, calculado=calcular_controle(limpo, apoio, prazo_padrao, margem_embarque), apoio=apoio,
        municipios=set(zip(municipios["UF"], municipios["CIDADE"])), excecoes=set(excecoes["CHAVE"].str.strip()),
        legado=_legado_conhecido(falhas), prazo_padrao=prazo_padrao, margem_embarque=margem_embarque)


def _invalida(c: Contexto, coluna: str) -> pd.Series:
    """Data preenchida no arquivo, mas em texto ou fora da janela de anos (então virou ausente na limpeza)."""
    convertida = converter_data(c.bruto[coluna].replace("", pd.NA), *JANELAS_DE_DATA[coluna])
    return (c.bruto[coluna] != "") & convertida.isna()


def _q01(c): return int(converter_data(c.bruto["data_solicitacao"].replace("", pd.NA), *JANELAS_DE_DATA["data_solicitacao"]).isna().sum())
def _q02(c): return int(_invalida(c, "data_disp_coleta").sum())
def _q03(c): return int(_invalida(c, "data_embarque").sum())
def _q04(c): return int(_invalida(c, "data_efetiva_coleta").sum() + _invalida(c, "data_efetiva_entrega").sum())
def _q05(c): return int((c.limpo["data_efetiva_coleta"] < c.limpo["data_solicitacao"]).sum())
def _q06(c): return int((c.limpo["data_embarque"] < c.limpo["data_efetiva_coleta"]).sum())
def _q07(c): return int((c.limpo["data_efetiva_entrega"] < c.limpo["data_embarque"]).sum())
def _q08(c): return int((c.limpo["data_efetiva_entrega"] < c.limpo["data_solicitacao"]).sum())
def _q09(c): return int(((c.bruto["data_efetiva_entrega"] != "") & (c.bruto["data_embarque"] == "")).sum())
def _q10(c): return int((c.limpo["data_disp_coleta"] > c.limpo["data_solicitacao"]).sum())
def _q11(c): return int(((c.bruto["uf"] != c.bruto["uf"].str.strip()) | (c.bruto["origem"] != c.bruto["origem"].str.strip())).sum())
def _q12(c): return int(c.bruto["om"].duplicated(keep=False).sum())
def _q13(c): return int(c.calculado["leadtime"].isna().sum())
def _q14(c): return int((~c.limpo["chave"].isin(set(c.apoio["cidades"]["chave"]))).sum())
def _q15(c): return int((c.bruto["qtd"] == "").sum())
def _q16(c): return int((c.bruto["qtd"] == "0").sum())
def _q17(c): return int(((c.bruto["data_efetiva_entrega"] != "") & ((c.bruto["dacte"] == "") | (c.bruto["dacte"] == "-"))).sum())


def _q18(c):
    fora_da_base = [(uf, origem.upper()) not in c.municipios and chave not in c.excecoes
                    for uf, origem, chave in zip(c.limpo["uf"], c.limpo["origem"], c.limpo["chave"])]
    return int(sum(fora_da_base))


def _q19(c): return int((c.limpo["ocorrencia"].notna() & ~c.limpo["ocorrencia"].isin(set(c.apoio["ocorrencias"]["ocorrencia"]))).sum())
def _q20(c): return len(c.bruto) - len(c.limpo)   # integridade da carga: nenhuma OM pode se perder
def _q21(c): return 0                              # fórmula sobrescrita: só existe no Excel


VERIFICACOES = {
    "Q01": ("DATA SOLICITAÇÃO vazia, em texto ou fora de 2025 a 2027", _q01),
    "Q02": ("DATA DISP COLETA em texto ou fora de 2025 a 2027", _q02),
    "Q03": ("DATA DO EMBARQUE em texto ou fora de 2026 a 2027", _q03),
    "Q04": ("DATA EFETIVA DA COLETA ou DA ENTREGA em texto ou fora de 2026 a 2027", _q04),
    "Q05": ("Coleta efetiva anterior à solicitação", _q05),
    "Q06": ("Embarque anterior à coleta efetiva", _q06),
    "Q07": ("Entrega anterior ao embarque", _q07),
    "Q08": ("Entrega anterior à solicitação", _q08),
    "Q09": ("Entrega registrada sem data de embarque", _q09),
    "Q10": ("Disponibilização posterior à solicitação", _q10),
    "Q11": ("UF ou ORIGEM com espaço sobrando", _q11),
    "Q12": ("OM duplicada", _q12),
    "Q13": ("OM sem prazo no LEADTIME", _q13),
    "Q14": ("OM de cidade que não está nos polos (SIGLA pendente)", _q14),
    "Q15": ("QTD vazia", _q15),
    "Q16": ("QTD igual a zero", _q16),
    "Q17": ("Entrega registrada com DACTE vazio", _q17),
    "Q18": ("Cidade fora da base de municípios e sem exceção documentada", _q18),
    "Q19": ("OCORRÊNCIA fora da lista (grafia)", _q19),
    "Q20": ("Linhas do arquivo que não chegaram ao modelo limpo (integridade da carga)", _q20),
    "Q21": ("Fórmula sobrescrita por valor digitado (não se aplica fora do Excel)", _q21),
}


def executar_verificacoes(c: Contexto) -> pd.DataFrame:
    """Roda as 21 verificações e classifica cada uma em OK, LEGADO ou NOVO."""
    linhas = []
    for codigo, (texto, funcao) in VERIFICACOES.items():
        afetadas = funcao(c)
        legado = c.legado.get(codigo, 0)
        situacao = "OK" if afetadas == 0 else ("LEGADO" if afetadas <= legado else "NOVO")
        linhas.append({"codigo": codigo, "verificacao": texto, "oms_afetadas": afetadas,
                       "legado_conhecido": legado, "situacao": situacao})
    return pd.DataFrame(linhas)