// Formatação dos números para o leitor brasileiro: 2.000, 87,7%, 17/09/2026.
const inteiro = new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 0 });
const percentual = new Intl.NumberFormat("pt-BR", { style: "percent", minimumFractionDigits: 1, maximumFractionDigits: 1 });

export function formatarInteiro(valor) {
  return valor === null || valor === undefined ? "–" : inteiro.format(valor);
}

export function formatarPercentual(fracao) {
  return fracao === null || fracao === undefined ? "–" : percentual.format(fracao);
}

export function formatarData(iso) {
  const [ano, mes, dia] = iso.split("-");
  return `${dia}/${mes}/${ano}`;
}
