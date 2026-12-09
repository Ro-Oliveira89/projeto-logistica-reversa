"""Lê o controle sintético, limpa e salva o resultado em data/processed/om_limpo.csv."""
from gerador.config import RAIZ
from pipeline.leitura import ler_controle
from pipeline.limpeza import limpar_controle, resumo_da_limpeza


def main() -> None:
    bruto = ler_controle(RAIZ / "data" / "synthetic")
    limpo = limpar_controle(bruto)
    destino = RAIZ / "data" / "processed" / "om_limpo.csv"
    destino.parent.mkdir(parents=True, exist_ok=True)
    limpo.to_csv(destino, index=False, encoding="utf-8-sig")

    print(f"OMs lidas: {len(bruto)} | OMs limpas: {len(limpo)} | arquivo: data/processed/om_limpo.csv")
    print("\nDatas convertidas e descartadas:")
    print(resumo_da_limpeza(bruto, limpo).to_string(index=False))
    print(f"\nQTD vazia: {int(limpo['qtd'].isna().sum())} | QTD zero: {int((limpo['qtd'] == 0).sum())}")
    print(f"UFs distintas: {limpo['uf'].nunique()} | maior UF: {limpo['uf'].value_counts().index[0]} ({limpo['uf'].value_counts().iloc[0]} OMs)")


if __name__ == "__main__":
    main()