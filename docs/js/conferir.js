// Os números que a página precisa mostrar (iguais aos do Excel, do SQL, do Python e do Power BI).
// Para ver a conferência, abra a página com ?conferir no final do endereço.
export function conferir(ind) {
  const esperados = [
    ["OMs", ind.oms, 2000],
    ["POS", ind.pos, 14286],
    ["% de coletas no prazo", Math.round(ind.pctColeta * 1000) / 10, 87.7],
    ["% de entregas no prazo", Math.round(ind.pctEntrega * 1000) / 10, 64.0],
    ["Coletas pendentes", ind.coletasPendentes, 43],
    ["Entregas pendentes", ind.entregasPendentes, 120],
    ["OMs sem previsão", ind.semPrevisao, 4],
    ["Tempo mediano em trânsito", ind.tempoMediano, 8],
    ["Tempo p90 em trânsito", ind.tempoP90, 13],
  ];
  return esperados.map(([nome, obtido, esperado]) => ({ nome, obtido, esperado, ok: obtido === esperado }));
}
