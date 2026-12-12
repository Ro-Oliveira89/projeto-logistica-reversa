"""Gera as cinco tabelas do modelo estrela (CSV) para o Power BI, em data/powerbi."""
from gerador.config import RAIZ, carregar_config
from pipeline.apoio import ler_apoio
from pipeline.calculos import calcular_controle
from pipeline.leitura import ler_controle, ler_csv_como_texto
from pipeline.limpeza import limpar_controle
from pipeline.modelo_estrela import (adicionar_prazo_especial, exportar_modelo, montar_dim_calendario, montar_dim_cidade,
                                     montar_dim_ocorrencia, montar_dim_polo, montar_fato)


def main() -> None:
    cfg = carregar_config()
    pasta = RAIZ / "data" / "synthetic"
    apoio = ler_apoio(pasta)
    limpo = limpar_controle(ler_controle(pasta))
    controle = calcular_controle(limpo, apoio, cfg["prazos"]["coleta_padrao_dias_uteis"], cfg["prazos"]["margem_embarque_dias"])

    dim_calendario = montar_dim_calendario(ler_csv_como_texto(pasta / "feriados.csv"))
    dim_cidade = montar_dim_cidade(apoio)
    tabelas = {
        "fato_om": adicionar_prazo_especial(montar_fato(controle, limpo, dim_calendario), apoio),
        "dim_calendario": dim_calendario,
        "dim_cidade": dim_cidade,
        "dim_polo": montar_dim_polo(dim_cidade, controle),
        "dim_ocorrencia": montar_dim_ocorrencia(apoio),
    }
    contagem = exportar_modelo(RAIZ / "data" / "powerbi", tabelas)
    print("Arquivos criados em data/powerbi:")
    for nome, linhas in contagem.items():
        print(f"  {nome + '.csv':<22} {linhas:>5} linhas | {len(tabelas[nome].columns)} colunas")


if __name__ == "__main__":
    main()