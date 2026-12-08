"""Gera sql/03_carga.sql: comandos INSERT com os dados sintéticos, para carregar no MySQL."""

import csv
from pathlib import Path

from gerador.config import RAIZ
from gerador.dimensoes import carregar_municipios

TAMANHO_DO_LOTE = 500  # linhas por comando INSERT

TABELAS = {
    "controle_sintetico": ("stg_controle", ["om", "origem", "uf", "qtd", "data_disp_coleta", "data_solicitacao", "data_efetiva_coleta",
                                            "dacte", "ost", "minuta_embarque", "data_embarque", "data_efetiva_entrega", "ocorrencia",
                                            "data_ocorrencia", "observacoes", "sigla_manual", "prev_coleta_manual"]),
    "polos": ("stg_polos", ["origem", "uf", "sigla", "representante", "modal"]),
    "leadtime": ("stg_leadtime", ["municipio", "uf", "transit_dias_uteis", "observacoes"]),
    "prazos_coleta_especial": ("stg_prazos_coleta_especial", ["cidade", "uf", "prazo", "motivo"]),
    "feriados": ("stg_feriados", ["data", "feriado", "ambito"]),
    "ocorrencias": ("stg_ocorrencias", ["ocorrencia", "status_coleta", "status_embarque", "status_entrega"]),
    "excecoes": ("stg_excecoes", ["chave", "motivo"]),
    "falhas_injetadas": ("stg_falhas_injetadas", ["codigo", "descricao", "injetado", "medido"]),
}

def valor_sql(texto: str) -> str:
    """Texto vazio vira NULL; o resto vai entre aspas simples, com aspas e barras protegidas."""
    if texto == "":
        return "NULL"
    protegido = texto.replace("\\", "\\\\").replace("'", "''")
    return f"'{protegido}'"

def inserts(tabela: str, colunas: list[str], linhas: list[list[str]], tamanho_do_lote: int = TAMANHO_DO_LOTE) -> str:
    """Monta os comandos INSERT, em lotes, para uma tabela."""
    partes = []
    for inicio in range(0, len(linhas), tamanho_do_lote):
        lote = linhas[inicio:inicio + tamanho_do_lote]
        valores = ",\n".join("(" + ", ".join(valor_sql(v) for v in linha) + ")" for linha in lote)
        partes.append(f"INSERT INTO {tabela} ({', '.join(colunas)}) VALUES\n{valores};")
    return "\n\n".join(partes)

def ler_csv(caminho: Path) -> list[list[str]]:
    with open(caminho, encoding="utf-8-sig", newline="") as arquivo:
        leitor = csv.reader(arquivo)
        next(leitor)  # pula o cabeçalho
        return [linha for linha in leitor]

def gerar(pasta_dados: Path, municipios_xlsx: Path, destino: Path) -> dict[str, int]:
    """Escreve o arquivo SQL e devolve quantas linhas foram para cada tabela."""

    blocos = [
        "-- Gerado por python/gerar_sql.py a partir de data/synthetic. Não edite à mão.",
        "SET NAMES utf8mb4;",
        "USE logistica_reversa;",
        ""
    ]

    contagem = {}

    for arquivo, (tabela, colunas) in TABELAS.items():
        linhas = ler_csv(pasta_dados / f"{arquivo}.csv")

        assert all(
            len(linha) == len(colunas)
            for linha in linhas
        ), f"{arquivo}: número de colunas diferente do esperado"

        contagem[tabela] = len(linhas)

        blocos += [
            f"-- {tabela}: {len(linhas)} linhas",
            f"TRUNCATE TABLE {tabela};",
            inserts(tabela, colunas, linhas),
            ""
        ]

    municipios = carregar_municipios(municipios_xlsx)
    linhas = municipios[["UF", "CIDADE"]].astype(str).values.tolist()

    contagem["ref_municipios"] = len(linhas)

    blocos += [
        f"-- ref_municipios: {len(linhas)} linhas",
        "TRUNCATE TABLE ref_municipios;",
        inserts("ref_municipios", ["uf", "cidade"], linhas),
        ""
    ]

    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text("\n".join(blocos), encoding="utf-8")

    return contagem

def main() -> None:
    contagem = gerar(
        RAIZ / "data" / "synthetic",
        RAIZ / "data" / "reference" / "municipios.xlsx",
        RAIZ / "sql" / "03_carga.sql"
    )

    print("Arquivo criado: sql/03_carga.sql")

    for tabela, linhas in contagem.items():
        print(f"  {tabela:<28} {linhas:>5} linhas")


if __name__ == "__main__":
    main()