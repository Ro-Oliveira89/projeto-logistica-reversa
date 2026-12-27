// Formatação dos números para o leitor brasileiro: 2.000, 87,7%, 17/09/2026.
const inteiro = new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 0 });
const percentual = new Intl.NumberFormat("pt-BR", { style: "percent", minimumFractionDigits: 1, maximumFractionDigits: 1 });
const percentualCurto = new Intl.NumberFormat("pt-BR", { style: "percent", maximumFractionDigits: 0 });
const MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"];

export function formatarInteiro(valor) {
  return valor === null || valor === undefined ? "–" : inteiro.format(valor);
}

export function formatarPercentual(fracao) {
  return fracao === null || fracao === undefined ? "–" : percentual.format(fracao);
}

export function formatarPercentualCurto(fracao) {
  return fracao === null || fracao === undefined ? "–" : percentualCurto.format(fracao);
}

export function formatarData(iso) {
  const [ano, mes, dia] = iso.split("-");
  return `${dia}/${mes}/${ano}`;
}

// "2026-09" vira "set/2026"
export function formatarMes(anoMes) {
  const [ano, mes] = anoMes.split("-");
  return `${MESES[Number(mes) - 1]}/${ano}`;
}

// "2026-09" vira "set/26" (cabe melhor no eixo dos gráficos)
export function formatarMesCurto(anoMes) {
  const [ano, mes] = anoMes.split("-");
  return `${MESES[Number(mes) - 1]}/${ano.slice(2)}`;
}

// 4.4 vira "+4,4 pontos"; zero vira "0,0 pontos"
const pontos = new Intl.NumberFormat("pt-BR", { minimumFractionDigits: 1, maximumFractionDigits: 1, signDisplay: "exceptZero" });
export function formatarPontos(valor) {
  return valor === null || valor === undefined ? "–" : `${pontos.format(valor)} pontos`;
}
