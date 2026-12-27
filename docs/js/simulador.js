// O simulador de prazos: "e se o prazo de coleta mudasse? e se a entrega ganhasse dias?"
// Usa as colunas dias_uteis_ate_coleta e dias_uteis_ate_entrega, que reproduzem os status originais sem exceção.
import { STATUS } from "./calculos.js";

const coletaAvaliada = (om) => om.status_coleta === STATUS.coletaNoPrazo || om.status_coleta === STATUS.coletaForaDoPrazo;
const entregaAvaliada = (om) => om.status_entrega === STATUS.entregaNoPrazo || om.status_entrega === STATUS.entregaForaDoPrazo;

// Cidades de prazo especial mantêm o próprio prazo; OMs com previsão combinada à mão mantêm o resultado original.
function coletaNoPrazoNoCenario(om, prazoDoCenario) {
  if (om.previsao_manual === "Sim") return om.status_coleta === STATUS.coletaNoPrazo;
  const prazo = om.prazo_especial === "Sim" ? om.prazo_coleta : prazoDoCenario;
  return om.dias_uteis_ate_coleta <= prazo;
}

// Devolve a fração de coletas no prazo no cenário e quantas OMs passam de "fora do prazo" para "no prazo".
export function simularColeta(oms, prazoDoCenario) {
  const avaliadas = oms.filter(coletaAvaliada);
  if (avaliadas.length === 0) return { pct: null, ganhas: 0 };
  const noPrazo = avaliadas.filter((om) => coletaNoPrazoNoCenario(om, prazoDoCenario));
  return {
    pct: noPrazo.length / avaliadas.length,
    ganhas: noPrazo.filter((om) => om.status_coleta === STATUS.coletaForaDoPrazo).length,
  };
}

// A entrega fica no prazo se os dias úteis gastos couberem no leadtime da cidade mais o acréscimo.
export function simularEntrega(oms, acrescimo) {
  const avaliadas = oms.filter(entregaAvaliada);
  if (avaliadas.length === 0) return { pct: null, ganhas: 0 };
  const noPrazo = avaliadas.filter((om) => om.dias_uteis_ate_entrega <= om.leadtime + acrescimo);
  return {
    pct: noPrazo.length / avaliadas.length,
    ganhas: noPrazo.filter((om) => om.status_entrega === STATUS.entregaForaDoPrazo).length,
  };
}

// A entrega no prazo para cada acréscimo de 0 a "maximo" dias úteis.
export function curvaPorAcrescimo(oms, maximo = 10) {
  return Array.from({ length: maximo + 1 }, (_, acrescimo) => simularEntrega(oms, acrescimo).pct);
}

// O menor acréscimo em que a curva chega à meta (ou null se nunca chega).
export function primeiroAcrescimoQueAlcanca(curva, meta) {
  const indice = curva.findIndex((valor) => valor !== null && valor >= meta);
  return indice === -1 ? null : indice;
}
