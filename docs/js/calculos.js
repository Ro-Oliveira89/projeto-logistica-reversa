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

const taxaDeColeta = (oms) => taxaNoPrazo(oms, "status_coleta", STATUS.coletaNoPrazo, STATUS.coletaForaDoPrazo);
const taxaDeEntrega = (oms) => taxaNoPrazo(oms, "status_entrega", STATUS.entregaNoPrazo, STATUS.entregaForaDoPrazo);
const contar = (oms, campo, valor) => oms.filter((om) => om[campo] === valor).length;

export function indicadores(oms) {
  // tempo em trânsito: só valores positivos (zero ou negativo é data inconsistente)
  const tempos = oms.map((om) => om.tempo_em_transito).filter((t) => t !== null && t > 0);
  return {
    oms: oms.length,
    pos: oms.reduce((soma, om) => soma + (om.qtd ?? 0), 0),
    pctColeta: taxaDeColeta(oms),
    pctEntrega: taxaDeEntrega(oms),
    coletasPendentes: contar(oms, "status_coleta", STATUS.coletaPendente),
    entregasPendentes: contar(oms, "status_entrega", STATUS.entregaPendente),
    semPrevisao: contar(oms, "status_entrega", STATUS.semPrevisao),
    tempoMediano: percentil(tempos, 0.5),
    tempoP90: percentil(tempos, 0.9),
  };
}

// ---- Filtros e agrupamentos (usados pelos filtros e pelos gráficos) ----

// Mantém só as OMs que combinam com os filtros preenchidos ("" = sem filtro).
export function filtrar(oms, { uf = "", polo = "", mes = "" } = {}) {
  return oms.filter((om) => (!uf || om.uf === uf) && (!polo || om.polo === polo) && (!mes || om.ano_mes === mes));
}

export function valoresUnicos(oms, campo) {
  return [...new Set(oms.map((om) => om[campo]))].sort();
}

function agrupar(oms, campo) {
  const grupos = new Map();
  for (const om of oms) {
    if (!grupos.has(om[campo])) grupos.set(om[campo], []);
    grupos.get(om[campo]).push(om);
  }
  return grupos;
}

// Por mês de solicitação: entrega no prazo e % das OMs que já têm entrega registrada (a cobertura).
export function porMes(oms) {
  return [...agrupar(oms, "ano_mes")]
    .sort(([a], [b]) => a.localeCompare(b))
    .map(([mes, grupo]) => ({
      mes,
      oms: grupo.length,
      pctEntrega: taxaDeEntrega(grupo),
      pctCobertura: grupo.filter((om) => om.dias_uteis_ate_entrega !== null).length / grupo.length,
    }));
}

// Por polo, do pior para o melhor na entrega no prazo.
export function porPolo(oms) {
  return [...agrupar(oms, "polo")]
    .map(([polo, grupo]) => ({ polo, oms: grupo.length, pctColeta: taxaDeColeta(grupo), pctEntrega: taxaDeEntrega(grupo) }))
    .sort((a, b) => (a.pctEntrega ?? 2) - (b.pctEntrega ?? 2) || a.polo.localeCompare(b.polo));
}

// As cidades com mais entregas fora do prazo (empates desfeitos pela ordem alfabética, como no SQL).
export function cidadesComMaisAtrasos(oms, limite = 10) {
  const contagem = new Map();
  for (const om of oms) {
    if (om.status_entrega !== STATUS.entregaForaDoPrazo) continue;
    const nome = `${om.cidade} (${om.uf})`;
    contagem.set(nome, (contagem.get(nome) ?? 0) + 1);
  }
  const total = [...contagem.values()].reduce((soma, n) => soma + n, 0);
  const lista = [...contagem]
    .map(([cidade, atrasos]) => ({ cidade, atrasos }))
    .sort((a, b) => b.atrasos - a.atrasos || a.cidade.localeCompare(b.cidade));
  return { total, cidades: lista.slice(0, limite) };
}
