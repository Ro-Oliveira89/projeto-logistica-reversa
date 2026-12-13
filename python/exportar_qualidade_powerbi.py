"""Gera data/powerbi/qualidade.csv: as 21 verificações de qualidade, para a página de qualidade do Power BI."""
from gerador.config import RAIZ, carregar_config
from pipeline.qualidade import carregar_contexto, executar_verificacoes

CORES_DA_SITUACAO = {"OK": "#C6EFCE", "LEGADO": "#FFEB9C", "NOVO": "#FFC7CE"}  # verde, amarelo e vermelho claros


def main() -> None:
    cfg = carregar_config()
    contexto = carregar_contexto(RAIZ / "data" / "synthetic", RAIZ / "data" / "reference" / "municipios.xlsx",
                                 cfg["prazos"]["coleta_padrao_dias_uteis"], cfg["prazos"]["margem_embarque_dias"])
    resultado = executar_verificacoes(contexto)
    resultado["cor_situacao"] = resultado["situacao"].map(CORES_DA_SITUACAO)
    destino = RAIZ / "data" / "powerbi" / "qualidade.csv"
    destino.parent.mkdir(parents=True, exist_ok=True)
    resultado.to_csv(destino, index=False, encoding="utf-8")
    print(f"Arquivo criado: data/powerbi/qualidade.csv ({len(resultado)} verificações)")
    print(resultado["situacao"].value_counts().to_string())


if __name__ == "__main__":
    main()