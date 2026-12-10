"""Roda as 21 verificações de qualidade sobre o controle sintético."""
from gerador.config import RAIZ, carregar_config
from pipeline.qualidade import carregar_contexto, executar_verificacoes


def main() -> None:
    cfg = carregar_config()
    contexto = carregar_contexto(RAIZ / "data" / "synthetic", RAIZ / "data" / "reference" / "municipios.xlsx",
                                 cfg["prazos"]["coleta_padrao_dias_uteis"], cfg["prazos"]["margem_embarque_dias"])
    resultado = executar_verificacoes(contexto)
    print(resultado[["codigo", "oms_afetadas", "legado_conhecido", "situacao"]].to_string(index=False))
    print(f"\nProblemas novos: {int((resultado['situacao'] == 'NOVO').sum())} | com legado: "
          f"{int((resultado['situacao'] == 'LEGADO').sum())} | OK: {int((resultado['situacao'] == 'OK').sum())}")
    destino = RAIZ / "data" / "processed" / "qualidade.csv"
    destino.parent.mkdir(parents=True, exist_ok=True)
    resultado.to_csv(destino, index=False, encoding="utf-8-sig")


if __name__ == "__main__":
    main()