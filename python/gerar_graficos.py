"""Gera os gráficos da análise estatística em docs/imagens (PNG)."""
import matplotlib

matplotlib.use("Agg")  # desenha direto em arquivo, sem abrir janela
import matplotlib.pyplot as plt

from gerador.config import RAIZ, carregar_config
from pipeline.apoio import ler_apoio
from pipeline.calculos import calcular_controle
from pipeline.estatistica import cobertura_por_mes, comparar_polos, tempo_em_transito_valido
from pipeline.leitura import ler_controle
from pipeline.limpeza import limpar_controle

AZUL, LARANJA, CINZA, VERMELHO = "#1F3864", "#ED7D31", "#A6A6A6", "#C00000"


def _salvar(figura, nome: str) -> None:
    destino = RAIZ / "docs" / "imagens" / nome
    destino.parent.mkdir(parents=True, exist_ok=True)
    figura.savefig(destino, dpi=150, bbox_inches="tight")
    plt.close(figura)
    print(f"Gráfico criado: docs/imagens/{nome}")


def grafico_tempo_em_transito(c) -> None:
    tempo, excluidos = tempo_em_transito_valido(c)
    figura, eixo = plt.subplots(figsize=(8, 4.5))
    eixo.hist(tempo, bins=[valor - 0.5 for valor in range(1, 44)], color=AZUL, edgecolor="white")
    eixo.axvline(tempo.median(), color=LARANJA, linewidth=2, label=f"Mediana: {tempo.median():.0f} dias úteis")
    eixo.axvline(tempo.quantile(0.9), color=VERMELHO, linewidth=2, linestyle="--", label=f"90% das OMs até {tempo.quantile(0.9):.0f} dias úteis")
    eixo.set_title("Tempo em trânsito das OMs entregues", fontsize=13, color=AZUL, fontweight="bold")
    eixo.set_xlabel("Dias úteis entre a solicitação e a entrega")
    eixo.set_ylabel("Quantidade de OMs")
    eixo.legend(frameon=False)
    eixo.spines[["top", "right"]].set_visible(False)
    _salvar(figura, "py_01_tempo_em_transito.png")


def grafico_polos(c) -> None:
    polos = comparar_polos(c).sort_values("pct_no_prazo").reset_index(drop=True)
    total = 100 * polos["no_prazo"].sum() / polos["avaliadas"].sum()
    cores = polos["conclusao"].map({"pior que os demais": VERMELHO, "melhor que os demais": AZUL, "sem diferença comprovada": CINZA})
    figura, eixo = plt.subplots(figsize=(8, 6))
    eixo.hlines(polos["sigla"], polos["ic_inferior"], polos["ic_superior"], color=cores, linewidth=3)
    eixo.scatter(polos["pct_no_prazo"], polos["sigla"], color=cores, s=60, zorder=3)
    eixo.axvline(total, color=LARANJA, linestyle="--", label=f"Média geral: {total:.1f}%")
    eixo.set_title("Entrega no prazo por polo, com intervalo de confiança de 95%", fontsize=12, color=AZUL, fontweight="bold")
    eixo.set_xlabel("% das entregas avaliadas que ficaram no prazo")
    eixo.set_xlim(0, 100)
    eixo.legend(frameon=False, loc="lower right")
    eixo.spines[["top", "right"]].set_visible(False)
    eixo.text(0.0, -0.13, "Vermelho: pior que os demais · Azul: melhor que os demais · Cinza: sem diferença comprovada (teste exato de Fisher, correção de Holm)",
              transform=eixo.transAxes, fontsize=8, color="#595959")
    _salvar(figura, "py_02_polos_intervalos.png")


def grafico_cobertura(c) -> None:
    mes = cobertura_por_mes(c)
    figura, eixo = plt.subplots(figsize=(8, 4.5))
    eixo.bar(mes["ano_mes"], mes["pct_com_entrega"], color=CINZA, label="% das OMs com entrega já registrada")
    eixo.plot(mes["ano_mes"], mes["pct_entrega_no_prazo"], color=LARANJA, marker="o", linewidth=2.5, label="% das entregas no prazo")
    for x, y in zip(mes["ano_mes"], mes["pct_entrega_no_prazo"]):
        eixo.annotate(f"{y:.0f}%", (x, y), textcoords="offset points", xytext=(0, 8), ha="center", fontsize=8, color=AZUL,
                      fontweight="bold", bbox={"boxstyle": "round,pad=0.15", "facecolor": "white", "edgecolor": "none", "alpha": 0.9})
    eixo.set_ylim(0, 110)
    eixo.set_title("Setembro parece melhor, mas só 43% das OMs já têm entrega registrada", fontsize=11, color=AZUL, fontweight="bold")
    eixo.set_ylabel("%")
    eixo.legend(frameon=True, facecolor="white", edgecolor="none", framealpha=0.95, loc="lower left")
    eixo.spines[["top", "right"]].set_visible(False)
    plt.setp(eixo.get_xticklabels(), rotation=30)
    _salvar(figura, "py_03_cobertura_mensal.png")


def main() -> None:
    cfg = carregar_config()
    pasta = RAIZ / "data" / "synthetic"
    c = calcular_controle(limpar_controle(ler_controle(pasta)), ler_apoio(pasta),
                          cfg["prazos"]["coleta_padrao_dias_uteis"], cfg["prazos"]["margem_embarque_dias"])
    grafico_tempo_em_transito(c)
    grafico_polos(c)
    grafico_cobertura(c)


if __name__ == "__main__":
    main()