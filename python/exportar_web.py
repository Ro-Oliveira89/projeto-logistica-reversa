"""Gera os arquivos JSON da página web em docs/dados."""
from gerador.config import RAIZ, carregar_config
from pipeline.apoio import ler_apoio
from pipeline.calculos import calcular_controle
from pipeline.dados_web import exportar_web, montar_oms_web
from pipeline.leitura import ler_controle, ler_csv_como_texto
from pipeline.limpeza import limpar_controle
from pipeline.modelo_estrela import adicionar_prazo_especial, montar_dim_calendario, montar_dim_cidade, montar_fato
from pipeline.qualidade import carregar_contexto, executar_verificacoes


def main() -> None:
    cfg = carregar_config()
    pasta = RAIZ / "data" / "synthetic"
    prazo, margem = cfg["prazos"]["coleta_padrao_dias_uteis"], cfg["prazos"]["margem_embarque_dias"]

    apoio = ler_apoio(pasta)
    limpo = limpar_controle(ler_controle(pasta))
    controle = calcular_controle(limpo, apoio, prazo, margem)
    calendario = montar_dim_calendario(ler_csv_como_texto(pasta / "feriados.csv"))
    fato = adicionar_prazo_especial(montar_fato(controle, limpo, calendario), apoio)
    oms = montar_oms_web(fato, montar_dim_cidade(apoio))

    contexto = carregar_contexto(pasta, RAIZ / "data" / "reference" / "municipios.xlsx", prazo, margem)
    qualidade = executar_verificacoes(contexto)[["codigo", "verificacao", "oms_afetadas", "legado_conhecido", "situacao"]]

    tamanhos = exportar_web(RAIZ / "docs" / "dados", oms, qualidade)
    print("Arquivos criados em docs/dados:")
    for nome, bytes_ in tamanhos.items():
        print(f"  {nome:<16} {bytes_ / 1024:>7.1f} KB")


if __name__ == "__main__":
    main()
