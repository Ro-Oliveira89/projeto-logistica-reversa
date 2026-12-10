"""Calcula previsões e status de cada OM e mostra os indicadores do painel."""
from gerador.config import RAIZ, carregar_config
from pipeline.apoio import ler_apoio
from pipeline.calculos import calcular_controle
from pipeline.indicadores import cartoes, por_mes, por_polo
from pipeline.leitura import ler_controle
from pipeline.limpeza import limpar_controle


def main() -> None:
    cfg = carregar_config()
    pasta = RAIZ / "data" / "synthetic"
    controle = calcular_controle(
        limpar_controle(ler_controle(pasta)), ler_apoio(pasta),
        prazo_padrao=cfg["prazos"]["coleta_padrao_dias_uteis"], margem_embarque=cfg["prazos"]["margem_embarque_dias"])
    destino = RAIZ / "data" / "processed" / "controle_calculado.csv"
    destino.parent.mkdir(parents=True, exist_ok=True)
    controle.to_csv(destino, index=False, encoding="utf-8-sig")

    print("Cartões do painel:")
    for nome, valor in cartoes(controle).items():
        print(f"  {nome:<24} {valor}")
    print("\nTrês polos com pior entrega no prazo:")
    print(por_polo(controle).head(3).to_string(index=False))
    print("\nPor mês:")
    print(por_mes(controle).to_string(index=False))
    print("\nOM 9000001:")
    print(controle[controle["om"] == 9000001].iloc[0].to_string())


if __name__ == "__main__":
    main()