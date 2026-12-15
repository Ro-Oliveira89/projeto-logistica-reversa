// Os cálculos do painel. São as mesmas regras do Excel, do SQL, do Python e do Power BI.
export const STATUS = {
  coletaNoPrazo: "REALIZADA NO PRAZO",
  coletaForaDoPrazo: "REALIZADA FORA DO PRAZO",
  coletaPendente: "COLETA NÃO REALIZADA",
  entregaNoPrazo: "ENTREGA REALIZADA DENTRO DO PRAZO",
  entregaForaDoPrazo: "ENTREGA REALIZADA FORA DO PRAZO",
  entregaPendente: "ENTREGA NÃO CONFIRMADA",
  semPrevisao: "SEM PREVISÃO - VERIFICAR LEADTIME",
};

// Percentil com interpolação linear (o mesmo método do PERCENTIL.INC do Excel e do DAX).
export function percentil(valores, p) {
  if (valores.length === 0) return null;
  const ordenados = [...valores].sort((a, b) => a - b);
  const posicao = (ordenados.length - 1) * p;
  const base = Math.floor(posicao);
  const resto = posicao - base;
  if (base + 1 >= ordenados.length) return ordenados[base];
  return ordenados[base] + resto * (ordenados[base + 1] - ordenados[base]);
}

// Entre as OMs já avaliadas (no prazo ou fora do prazo), a fração que ficou no prazo (de 0 a 1).
export function taxaNoPrazo(oms, campo, noPrazo, foraDoPrazo) {
  const avaliadas = oms.filter((om) => om[campo] === noPrazo || om[campo] === foraDoPrazo);
  if (avaliadas.length === 0) return null;
  return avaliadas.filter((om) => om[campo] === noPrazo).length / avaliadas.length;
}

const contar = (oms, campo, valor) => oms.filter((om) => om[campo] === valor).length;

export function indicadores(oms) {
  // tempo em trânsito: só valores positivos (zero ou negativo é data inconsistente)
  const tempos = oms.map((om) => om.tempo_em_transito).filter((t) => t !== null && t > 0);
  return {
    oms: oms.length,
    pos: oms.reduce((soma, om) => soma + (om.qtd ?? 0), 0),
    pctColeta: taxaNoPrazo(oms, "status_coleta", STATUS.coletaNoPrazo, STATUS.coletaForaDoPrazo),
    pctEntrega: taxaNoPrazo(oms, "status_entrega", STATUS.entregaNoPrazo, STATUS.entregaForaDoPrazo),
    coletasPendentes: contar(oms, "status_coleta", STATUS.coletaPendente),
    entregasPendentes: contar(oms, "status_entrega", STATUS.entregaPendente),
    semPrevisao: contar(oms, "status_entrega", STATUS.semPrevisao),
    tempoMediano: percentil(tempos, 0.5),
    tempoP90: percentil(tempos, 0.9),
  };
}
