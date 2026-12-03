"""Monta o esqueleto do Excel público (estrutura de produção com dados sintéticos) e o relatório de exemplo."""
from gerador.config import RAIZ, carregar_config
from gerador.dimensoes import carregar_municipios
from gerador.excel_publico import ler_dados, montar
from gerador.relatorio_exemplo import montar_relatorio


def main() -> None:
    cfg = carregar_config()
    municipios = carregar_municipios(RAIZ / "data" / "reference" / "municipios.xlsx")
    dados = ler_dados(RAIZ / "data" / "synthetic", municipios)

    # O esqueleto NÃO é o arquivo final: o final recebe Power Query, tabelas dinâmicas e painel feitos no Excel.
    caminho = montar(dados, RAIZ / "excel" / "Controle_Reversa_Portfolio_esqueleto.xlsx")
    print(f"Esqueleto do Excel criado: {caminho.relative_to(RAIZ)}")

    resumo = montar_relatorio(cfg, dados, RAIZ / "data" / "synthetic" / "relatorio_cliente_exemplo.xlsx")
    print("Relatório de exemplo: data/synthetic/relatorio_cliente_exemplo.xlsx")
    print(f"  linhas: {resumo['linhas']} | novas: {resumo['novas']} | já cadastradas: {resumo['ja_cadastradas']} | soma de QTD_POS: {resumo['pos']}")
    for alerta, quantidade in sorted(resumo["alertas"].items()):
        print(f"  {alerta:<36} {quantidade:>3}")


if __name__ == "__main__":
    main()
