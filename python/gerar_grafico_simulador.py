"""Gráfico do simulador: quanto cada polo melhora conforme o prazo de entrega aumenta."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from gerador.config import RAIZ

AZUL, LARANJA, CINZA, VERMELHO = "#1F3864", "#ED7D31", "#A6A6A6", "#C00000"
ENTREGA_AVALIADA = ["ENTREGA REALIZADA DENTRO DO PRAZO", "ENTREGA REALIZADA FORA DO PRAZO"]


def curva_por_acrescimo(fato: pd.DataFrame, polo: str | None = None, maximo: int = 7) -> dict[int, float]:
    """% das entregas avaliadas que ficariam no prazo para cada acréscimo (em dias úteis) no leadtime."""
    entregas = fato[fato["status_entrega"].isin(ENTREGA_AVALIADA)]
    if polo is not None:
        entregas = entregas[entregas["sigla"] == polo]
    return {a: round(100 * float((entregas["dias_uteis_ate_entrega"] <= entregas["leadtime"] + a).mean()), 1) for a in range(maximo + 1)}


def main() -> None:
    fato = pd.read_csv(RAIZ / "data" / "powerbi" / "fato_om.csv", encoding="utf-8")
    todos, pior, melhor = curva_por_acrescimo(fato), curva_por_acrescimo(fato, "POLO_12"), curva_por_acrescimo(fato, "POLO_13")
    media_atual = todos[0]

    figura, eixo = plt.subplots(figsize=(8, 4.8))
    for curva, cor, rotulo in ((melhor, AZUL, "POLO_13 (o melhor)"), (todos, CINZA, "Todos os polos"), (pior, VERMELHO, "POLO_12 (o pior)")):
        eixo.plot(list(curva), list(curva.values()), marker="o", linewidth=2.5, color=cor, label=rotulo)
    eixo.axhline(media_atual, color=LARANJA, linestyle="--", linewidth=1.5)
    eixo.text(7, media_atual + 1.5, f"Média atual: {media_atual:.1f}%", color=LARANJA, ha="right", fontsize=9)
    dias_para_media = next(a for a, valor in pior.items() if valor >= media_atual)
    eixo.annotate(f"O POLO_12 só alcança a média\ncom +{dias_para_media} dias úteis ({pior[dias_para_media]:.1f}%)",
                  xy=(dias_para_media, pior[dias_para_media]), xytext=(dias_para_media - 4.2, pior[dias_para_media] + 22),
                  arrowprops={"arrowstyle": "->", "color": VERMELHO}, fontsize=9, color=VERMELHO)
    eixo.set_title("E se o prazo de entrega aumentasse? Efeito por polo", fontsize=12, color=AZUL, fontweight="bold")
    eixo.set_xlabel("Acréscimo no leadtime (dias úteis)")
    eixo.set_ylabel("% das entregas no prazo")
    eixo.set_ylim(0, 105)
    eixo.legend(frameon=False, loc="lower right")
    eixo.spines[["top", "right"]].set_visible(False)
    destino = RAIZ / "docs" / "imagens" / "py_05_acrescimo_por_polo.png"
    destino.parent.mkdir(parents=True, exist_ok=True)
    figura.savefig(destino, dpi=150, bbox_inches="tight")
    plt.close(figura)
    print("Gráfico criado: docs/imagens/py_05_acrescimo_por_polo.png")


if __name__ == "__main__":
    main()