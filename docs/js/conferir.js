// Os números que a página precisa mostrar (iguais aos do Excel, do SQL, do Python e do Power BI).
// Para ver a conferência, abra a página com ?conferir no final do endereço.
import { cidadesComMaisAtrasos, filtrar, indicadores, porMes, porPolo } from "./calculos.js";
import { curvaPorAcrescimo, primeiroAcrescimoQueAlcanca, simularColeta, simularEntrega } from "./simulador.js";

const arredondar = (fracao) => Math.round(fracao * 1000) / 10; // 0,8775 vira 87.7

export function conferir(oms) {
  const geral = indicadores(oms);
  const polo12 = indicadores(filtrar(oms, { polo: "POLO_12" }));
  const alagoas = indicadores(filtrar(oms, { uf: "AL" }));
  const setembro = porMes(oms).find((m) => m.mes === "2026-09");
  const atrasos = cidadesComMaisAtrasos(oms);
  const cincoPrimeiras = atrasos.cidades.slice(0, 5).reduce((soma, c) => soma + c.atrasos, 0);
  const polos = porPolo(oms);

  const esperados = [
    ["OMs", geral.oms, 2000],
    ["POS", geral.pos, 14286],
    ["% de coletas no prazo", arredondar(geral.pctColeta), 87.7],
    ["% de entregas no prazo", arredondar(geral.pctEntrega), 64.0],
    ["Coletas pendentes", geral.coletasPendentes, 43],
    ["Entregas pendentes", geral.entregasPendentes, 120],
    ["OMs sem previsão", geral.semPrevisao, 4],
    ["Tempo mediano em trânsito", geral.tempoMediano, 8],
    ["Tempo p90 em trânsito", geral.tempoP90, 13],
    ["Filtro POLO_12: OMs", polo12.oms, 257],
    ["Filtro POLO_12: % de coletas no prazo", arredondar(polo12.pctColeta), 91.7],
    ["Filtro POLO_12: % de entregas no prazo", arredondar(polo12.pctEntrega), 25.8],
    ["Filtro UF AL: OMs", alagoas.oms, 614],
    ["Setembro: OMs", setembro.oms, 145],
    ["Setembro: % de entregas no prazo", arredondar(setembro.pctEntrega), 81.4],
    ["Setembro: % com entrega registrada", arredondar(setembro.pctCobertura), 43.4],
    ["Polos no gráfico", polos.length, 14],
    ["Pior polo", polos[0].polo, "POLO_12"],
    ["Cidade com mais entregas fora do prazo", atrasos.cidades[0].cidade, "MARA ROSA (GO)"],
    ["Entregas fora do prazo da primeira cidade", atrasos.cidades[0].atrasos, 99],
    ["% das 5 primeiras cidades no total de atrasos", arredondar(cincoPrimeiras / atrasos.total), 48.2],
    ["Simulador, prazo 2 e acréscimo 0: coletas (igual ao atual)", arredondar(simularColeta(oms, 2).pct), 87.7],
    ["Simulador, prazo 2 e acréscimo 0: entregas (igual ao atual)", arredondar(simularEntrega(oms, 0).pct), 64.0],
    ["Simulador, prazo de coleta 3: % no prazo", arredondar(simularColeta(oms, 3).pct), 92.1],
    ["Simulador, prazo de coleta 3: coletas ganhas", simularColeta(oms, 3).ganhas, 79],
    ["Simulador, prazo de coleta 4: coletas ganhas", simularColeta(oms, 4).ganhas, 129],
    ["Simulador, acréscimo 2: % de entregas no prazo", arredondar(simularEntrega(oms, 2).pct), 79.9],
    ["Simulador, acréscimo 2: entregas ganhas", simularEntrega(oms, 2).ganhas, 276],
    ["Simulador, acréscimo 3: entregas ganhas", simularEntrega(oms, 3).ganhas, 355],
    ["POLO_12: acréscimo que alcança a média atual", primeiroAcrescimoQueAlcanca(curvaPorAcrescimo(filtrar(oms, { polo: "POLO_12" })), geral.pctEntrega), 5],
  ];
  return esperados.map(([nome, obtido, esperado]) => ({ nome, obtido, esperado, ok: obtido === esperado }));
}
