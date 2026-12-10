"""Estatística dos atrasos: distribuição do tempo em trânsito, comparação entre polos e cobertura por mês."""
from gerador.config import RAIZ, carregar_config
from pipeline.apoio import ler_apoio
from pipeline.calculos import calcular_controle
from pipeline.estatistica import (atrasos_em_dias_uteis, cobertura_por_mes, comparar_atraso_do_polo, comparar_polos,
                                  descritivas, qui_quadrado_entre_polos, tempo_em_transito_valido)
from pipeline.leitura import ler_controle
from pipeline.limpeza import limpar_controle


def main() -> None:
    cfg = carregar_config()
    pasta = RAIZ / "data" / "synthetic"
    apoio = ler_apoio(pasta)
    c = calcular_controle(limpar_controle(ler_controle(pasta)), apoio,
                          cfg["prazos"]["coleta_padrao_dias_uteis"], cfg["prazos"]["margem_embarque_dias"])

    tempo, excluidos = tempo_em_transito_valido(c)
    print("1) Tempo em trânsito das OMs entregues (dias úteis):")
    for nome, valor in descritivas(tempo).items():
        print(f"   {nome:<14} {valor}")
    print(f"   excluídas por data inconsistente: {excluidos}")

    print("\n2) Cada polo contra os demais (entrega no prazo, intervalo de confiança de 95%):")
    polos = comparar_polos(c)
    print(polos[["sigla", "avaliadas", "pct_no_prazo", "ic_inferior", "ic_superior", "p_ajustado", "conclusao"]]
          .round({"pct_no_prazo": 1, "ic_inferior": 1, "ic_superior": 1}).to_string(index=False, float_format=lambda v: f"{v:.4g}"))
    print("\n   Resumo:", polos["conclusao"].value_counts().to_dict())
    teste = qui_quadrado_entre_polos(c)
    print(f"   Teste global (qui-quadrado): {teste['qui_quadrado']:.1f}, {teste['graus_de_liberdade']} graus de liberdade, p = {teste['p_valor']:.2e}")

    atrasos = atrasos_em_dias_uteis(c, apoio["feriados"])
    comparacao = comparar_atraso_do_polo(atrasos, "POLO_12")
    print(f"\n3) Atraso das entregas fora do prazo: {len(atrasos)} OMs, mediana de {atrasos['atraso'].median():.0f} dias úteis")
    print(f"   POLO_12: mediana {comparacao['mediana_polo']:.0f} (n={comparacao['n_polo']}) contra {comparacao['mediana_demais']:.0f} "
          f"nos demais (n={comparacao['n_demais']}); p = {comparacao['p_valor']:.2e}")

    print("\n4) Cobertura por mês (quantas OMs já têm entrega registrada):")
    print(cobertura_por_mes(c).round(1).to_string(index=False))


if __name__ == "__main__":
    main()