import { carregarDados } from "./dados.js";
import { cidadesComMaisAtrasos, filtrar, indicadores, porMes, porPolo, valoresUnicos } from "./calculos.js";
import { conferir } from "./conferir.js";
import { curvaPorAcrescimo, primeiroAcrescimoQueAlcanca, simularColeta, simularEntrega } from "./simulador.js";
import { iniciarTema, paleta } from "./tema.js";
import { desenharTabela } from "./tabelas.js";
import { formatarData, formatarInteiro, formatarMes, formatarMesCurto, formatarPercentual, formatarPercentualCurto, formatarPontos } from "./formatos.js";

// As cores mudam com o tema (claro ou escuro). carregarPaleta() as atualiza antes de desenhar os gráficos.
let AZUL, LARANJA, LARANJA_TEXTO, CINZA, VERMELHO, TEXTO, TEXTO_SUAVE, GRADE;
function carregarPaleta() {
  ({ azul: AZUL, laranja: LARANJA, laranjaTexto: LARANJA_TEXTO, cinza: CINZA, vermelho: VERMELHO,
     texto: TEXTO, textoSuave: TEXTO_SUAVE, grade: GRADE } = paleta());
}
const FAIXA_FRACA = 0.35; // transparência das barras que não estão selecionadas

const estado = { uf: "", polo: "", mes: "" }; // os filtros que estão ativos
let todasAsOms = [];
const simulador = { prazo: 2, acrescimo: 0 }; // os valores dos dois controles deslizantes
const graficos = {};

// ---------- Cartões ----------
function montarCartoes(ind) {
  return [
    { rotulo: "OMs", valor: formatarInteiro(ind.oms), dica: "ordens de coleta" },
    { rotulo: "POS", valor: formatarInteiro(ind.pos), dica: "equipamentos nas OMs" },
    { rotulo: "Coletas no prazo", valor: formatarPercentual(ind.pctColeta), dica: "das coletas já avaliadas", destaque: true },
    { rotulo: "Entregas no prazo", valor: formatarPercentual(ind.pctEntrega), dica: "das entregas já avaliadas", destaque: true },
    { rotulo: "Coletas pendentes", valor: formatarInteiro(ind.coletasPendentes), dica: "ainda sem coleta" },
    { rotulo: "Entregas pendentes", valor: formatarInteiro(ind.entregasPendentes), dica: "sem entrega confirmada" },
    { rotulo: "OMs sem previsão", valor: formatarInteiro(ind.semPrevisao), dica: "cidade sem prazo cadastrado" },
    { rotulo: "Tempo mediano (dias úteis)", valor: formatarInteiro(ind.tempoMediano), dica: `9 em cada 10 chegam em até ${formatarInteiro(ind.tempoP90)}` },
  ];
}

function desenharCartoes(cartoes, idDaArea = "cartoes") {
  const area = document.getElementById(idDaArea);
  area.innerHTML = "";
  for (const c of cartoes) {
    const cartao = document.createElement("article");
    cartao.className = c.destaque ? "cartao cartao--destaque" : "cartao";
    cartao.innerHTML = `<h3 class="cartao__rotulo"></h3><p class="cartao__valor"></p><p class="cartao__dica"></p>`;
    cartao.querySelector(".cartao__rotulo").textContent = c.rotulo;
    cartao.querySelector(".cartao__valor").textContent = c.valor;
    cartao.querySelector(".cartao__dica").textContent = c.dica;
    area.appendChild(cartao);
  }
}

// ---------- Gráficos ----------
// Plugin que escreve o valor no fim de cada barra horizontal.
const rotulosNasBarras = {
  id: "rotulosNasBarras",
  afterDatasetsDraw(grafico, _argumentos, opcoes) {
    if (!opcoes.formatar) return;
    const { ctx } = grafico;
    ctx.save();
    ctx.font = "600 11px 'Segoe UI', system-ui, sans-serif";
    ctx.fillStyle = TEXTO;
    ctx.textBaseline = "middle";
    grafico.getDatasetMeta(0).data.forEach((barra, i) => {
      const valor = grafico.data.datasets[0].data[i];
      if (valor !== null && valor !== undefined) ctx.fillText(opcoes.formatar(valor), barra.x + 6, barra.y);
    });
    ctx.restore();
  },
};

// Plugin que desenha uma linha vertical tracejada (a média) com um rótulo.
const linhaDeReferencia = {
  id: "linhaDeReferencia",
  afterDatasetsDraw(grafico, _argumentos, opcoes) {
    if (opcoes.valor === null || opcoes.valor === undefined) return;
    const { ctx, chartArea } = grafico;
    const x = grafico.scales.x.getPixelForValue(opcoes.valor);
    ctx.save();
    ctx.strokeStyle = LARANJA;
    ctx.lineWidth = 1.5;
    ctx.setLineDash([6, 4]);
    ctx.beginPath();
    ctx.moveTo(x, chartArea.top);
    ctx.lineTo(x, chartArea.bottom);
    ctx.stroke();
    ctx.setLineDash([]);
    ctx.fillStyle = LARANJA_TEXTO;
    ctx.font = "600 11px 'Segoe UI', system-ui, sans-serif";
    ctx.fillText(opcoes.rotulo, x + 6, chartArea.top + 12);
    ctx.restore();
  },
};

// Plugin do gráfico da curva: linha horizontal (média atual) e linha vertical (acréscimo escolhido).
const marcadoresDoSimulador = {
  id: "marcadoresDoSimulador",
  afterDatasetsDraw(grafico, _argumentos, opcoes) {
    const { ctx, chartArea, scales } = grafico;
    ctx.save();
    ctx.lineWidth = 1.5;
    ctx.setLineDash([6, 4]);
    ctx.font = "600 11px 'Segoe UI', system-ui, sans-serif";
    if (opcoes.media !== null && opcoes.media !== undefined) {
      const y = scales.y.getPixelForValue(opcoes.media);
      ctx.strokeStyle = LARANJA;
      ctx.fillStyle = LARANJA_TEXTO;
      ctx.beginPath(); ctx.moveTo(chartArea.left, y); ctx.lineTo(chartArea.right, y); ctx.stroke();
      ctx.textAlign = "right";
      ctx.fillText(`Média atual: ${formatarPercentual(opcoes.media)}`, chartArea.right - 4, y - 5);
    }
    if (opcoes.acrescimo !== undefined) {
      const x = scales.x.getPixelForValue(opcoes.acrescimo);
      ctx.strokeStyle = TEXTO_SUAVE;
      ctx.fillStyle = TEXTO_SUAVE;
      ctx.beginPath(); ctx.moveTo(x, chartArea.top); ctx.lineTo(x, chartArea.bottom); ctx.stroke();
      ctx.textAlign = "left";
      ctx.fillText(`Cenário: +${opcoes.acrescimo}`, x + 5, chartArea.top + 12);
    }
    ctx.restore();
  },
};

function aoClicar(campo, obterValor) {
  return (_evento, elementos, grafico) => {
    if (elementos.length) alternarFiltro(campo, obterValor(grafico, elementos[0].index));
  };
}

function cursorDeMao(evento, elementos) {
  evento.native.target.style.cursor = elementos.length ? "pointer" : "default";
}

function criarGraficos() {
  Chart.defaults.font.family = "'Segoe UI', system-ui, -apple-system, Roboto, Arial, sans-serif";
  Chart.defaults.color = TEXTO_SUAVE;
  // Quem pede "reduzir movimento" no sistema não vê animação nos gráficos.
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) Chart.defaults.animation = false;
  const eixoPercentual = { min: 0, max: 1, ticks: { callback: (v) => formatarPercentualCurto(v) }, grid: { color: GRADE } };

  graficos.mes = new Chart(document.getElementById("grafico-mes"), {
    data: {
      labels: [],
      datasets: [
        { type: "bar", label: "% das OMs com entrega registrada", data: [], backgroundColor: [], borderRadius: 3, order: 2 },
        { type: "line", label: "% das entregas no prazo", data: [], borderColor: LARANJA, backgroundColor: LARANJA, borderWidth: 3,
          pointRadius: 5, pointBackgroundColor: [], order: 1, tension: 0.2 },
      ],
    },
    options: {
      maintainAspectRatio: false,
      animation: { duration: 250 },
      interaction: { mode: "index", intersect: false },
      scales: { y: eixoPercentual, x: { grid: { display: false }, ticks: { autoSkip: false, maxRotation: 0 } } },
      plugins: {
        legend: { position: "bottom" },
        tooltip: { callbacks: { title: (itens) => formatarMes(itens[0].chart.$meses[itens[0].dataIndex]), label: (item) => ` ${item.dataset.label}: ${formatarPercentual(item.raw)}` } },
      },
      onClick: aoClicar("mes", (grafico, indice) => grafico.$meses[indice]),
      onHover: cursorDeMao,
    },
  });

  graficos.polos = new Chart(document.getElementById("grafico-polos"), {
    type: "bar",
    data: { labels: [], datasets: [{ label: "% das entregas no prazo", data: [], backgroundColor: [], borderRadius: 3 }] },
    options: {
      indexAxis: "y",
      maintainAspectRatio: false,
      animation: { duration: 250 },
      layout: { padding: { right: 52 } },
      scales: { x: eixoPercentual, y: { grid: { display: false } } },
      plugins: {
        legend: { display: false },
        tooltip: { callbacks: { label: (item) => ` ${formatarPercentual(item.raw)} das entregas no prazo` } },
        rotulosNasBarras: { formatar: formatarPercentual },
        linhaDeReferencia: {},
      },
      onClick: aoClicar("polo", (grafico, indice) => grafico.data.labels[indice]),
      onHover: cursorDeMao,
    },
    plugins: [rotulosNasBarras, linhaDeReferencia],
  });

  graficos.cidades = new Chart(document.getElementById("grafico-cidades"), {
    type: "bar",
    data: { labels: [], datasets: [{ label: "Entregas fora do prazo", data: [], backgroundColor: AZUL, borderRadius: 3 }] },
    options: {
      indexAxis: "y",
      maintainAspectRatio: false,
      animation: { duration: 250 },
      layout: { padding: { right: 36 } },
      scales: { x: { beginAtZero: true, grid: { color: GRADE } }, y: { grid: { display: false } } },
      plugins: { legend: { display: false }, rotulosNasBarras: { formatar: formatarInteiro } },
    },
    plugins: [rotulosNasBarras],
  });

  graficos.simPolos = new Chart(document.getElementById("grafico-simulador-polos"), {
    type: "bar",
    data: {
      labels: [],
      datasets: [
        { label: "Atual", data: [], backgroundColor: CINZA, borderRadius: 3 },
        { label: "Cenário", data: [], backgroundColor: LARANJA, borderRadius: 3 },
      ],
    },
    options: {
      maintainAspectRatio: false,
      animation: { duration: 250 },
      scales: { y: eixoPercentual, x: { grid: { display: false }, ticks: { autoSkip: false, maxRotation: 60, minRotation: 45 } } },
      plugins: {
        legend: { position: "bottom" },
        tooltip: { callbacks: { label: (item) => ` ${item.dataset.label}: ${formatarPercentual(item.raw)}` } },
      },
    },
  });

  graficos.curva = new Chart(document.getElementById("grafico-curva"), {
    type: "line",
    data: {
      labels: Array.from({ length: 11 }, (_, i) => String(i)),
      datasets: [
        { label: "Todos os polos", data: [], borderColor: CINZA, backgroundColor: CINZA, borderWidth: 3, pointRadius: 3, tension: 0.2 },
        { label: "Pior polo", data: [], borderColor: VERMELHO, backgroundColor: VERMELHO, borderWidth: 3, pointRadius: 3, tension: 0.2 },
        { label: "Melhor polo", data: [], borderColor: AZUL, backgroundColor: AZUL, borderWidth: 3, pointRadius: 3, tension: 0.2 },
      ],
    },
    options: {
      maintainAspectRatio: false,
      animation: { duration: 250 },
      interaction: { mode: "index", intersect: false },
      scales: {
        y: { ...eixoPercentual, min: 0, max: 1 },
        x: { title: { display: true, text: "Acréscimo no prazo de entrega (dias úteis)" }, grid: { display: false } },
      },
      plugins: {
        legend: { position: "bottom" },
        tooltip: { callbacks: { title: (itens) => `Acréscimo de ${itens[0].label} dia(s) útil(eis)`, label: (item) => ` ${item.dataset.label}: ${formatarPercentual(item.raw)}` } },
        marcadoresDoSimulador: {},
      },
    },
    plugins: [marcadoresDoSimulador],
  });
}

// Bolinhas e barras do item selecionado ficam fortes; as outras, apagadas.
function corDestacada(rotulos, selecionado, cor) {
  return rotulos.map((rotulo) => (!selecionado || rotulo === selecionado ? cor : `${cor}59`));
}

function atualizarGraficoMes(oms) {
  const meses = porMes(oms);
  const g = graficos.mes;
  g.$meses = meses.map((m) => m.mes);
  g.data.labels = meses.map((m) => formatarMesCurto(m.mes));
  g.data.datasets[0].data = meses.map((m) => m.pctCobertura);
  g.data.datasets[0].backgroundColor = corDestacada(g.$meses, estado.mes, CINZA);
  g.data.datasets[1].data = meses.map((m) => m.pctEntrega);
  g.data.datasets[1].pointBackgroundColor = corDestacada(g.$meses, estado.mes, LARANJA);
  g.update();
  desenharTabela("tabela-mes", "Entrega no prazo e cobertura por mês", ["Mês da solicitação", "OMs", "Entregas no prazo", "OMs com entrega registrada"],
    meses.map((m) => [formatarMes(m.mes), formatarInteiro(m.oms), formatarPercentual(m.pctEntrega), formatarPercentual(m.pctCobertura)]));
  const ultimo = meses[meses.length - 1];
  document.getElementById("grafico-mes").setAttribute("aria-label",
    ultimo ? `Entrega no prazo e cobertura por mês, de ${formatarMes(meses[0].mes)} a ${formatarMes(ultimo.mes)}. No último mês, ${formatarPercentual(ultimo.pctEntrega)} de entregas no prazo e ${formatarPercentual(ultimo.pctCobertura)} das OMs com entrega registrada.` : "Sem dados");
}

function atualizarGraficoPolos(oms) {
  const polos = porPolo(oms);
  const media = indicadores(oms).pctEntrega;
  const g = graficos.polos;
  const rotulos = polos.map((p) => p.polo);
  g.data.labels = rotulos;
  g.data.datasets[0].data = polos.map((p) => p.pctEntrega);
  g.data.datasets[0].backgroundColor = rotulos.map((rotulo, i) => {
    const cor = polos[i].pctEntrega !== null && media !== null && polos[i].pctEntrega < media ? LARANJA : AZUL;
    return !estado.polo || rotulo === estado.polo ? cor : `${cor}59`;
  });
  g.options.plugins.linhaDeReferencia = { valor: media, rotulo: `Média: ${formatarPercentual(media)}` };
  g.update();
  desenharTabela("tabela-polos", "Entrega no prazo por polo, do pior para o melhor", ["Polo", "OMs", "Coletas no prazo", "Entregas no prazo"],
    polos.map((p) => [p.polo, formatarInteiro(p.oms), formatarPercentual(p.pctColeta), formatarPercentual(p.pctEntrega)]));
  const pior = polos[0];
  const melhor = polos[polos.length - 1];
  document.getElementById("grafico-polos").setAttribute("aria-label",
    pior ? `Entrega no prazo por polo. Pior: ${pior.polo}, com ${formatarPercentual(pior.pctEntrega)}. Melhor: ${melhor.polo}, com ${formatarPercentual(melhor.pctEntrega)}.` : "Sem dados");
}

function atualizarGraficoCidades(oms) {
  const { total, cidades } = cidadesComMaisAtrasos(oms);
  const g = graficos.cidades;
  g.data.labels = cidades.map((c) => c.cidade);
  g.data.datasets[0].data = cidades.map((c) => c.atrasos);
  g.update();
  desenharTabela("tabela-cidades", "Cidades com mais entregas fora do prazo", ["Cidade", "Entregas fora do prazo"],
    cidades.map((c) => [c.cidade, formatarInteiro(c.atrasos)]));
  const soma = cidades.slice(0, 5).reduce((s, c) => s + c.atrasos, 0);
  document.getElementById("nota-cidades").textContent = total
    ? `${formatarInteiro(total)} entregas fora do prazo no conjunto filtrado. As 5 primeiras cidades concentram ${formatarPercentual(soma / total)} delas.`
    : "Nenhuma entrega fora do prazo no conjunto filtrado.";
  document.getElementById("grafico-cidades").setAttribute("aria-label",
    cidades.length ? `As 10 cidades com mais entregas fora do prazo. A primeira é ${cidades[0].cidade}, com ${cidades[0].atrasos}.` : "Sem dados");
}

// ---------- Simulador ----------
function montarCartoesDoSimulador(filtradas) {
  const atual = indicadores(filtradas);
  const coleta = simularColeta(filtradas, simulador.prazo);
  const entrega = simularEntrega(filtradas, simulador.acrescimo);
  const variacao = (cenario, base) => (cenario === null || base === null ? null : (cenario - base) * 100);
  return [
    { rotulo: "Coletas no prazo (atual)", valor: formatarPercentual(atual.pctColeta), dica: "situação de hoje" },
    { rotulo: "Coletas no prazo (cenário)", valor: formatarPercentual(coleta.pct), dica: `com prazo de ${simulador.prazo} dia(s) útil(eis)`, destaque: true },
    { rotulo: "Variação da coleta", valor: formatarPontos(variacao(coleta.pct, atual.pctColeta)), dica: "cenário menos atual" },
    { rotulo: "Coletas que passam a ficar no prazo", valor: formatarInteiro(coleta.ganhas), dica: "estavam fora do prazo" },
    { rotulo: "Entregas no prazo (atual)", valor: formatarPercentual(atual.pctEntrega), dica: "situação de hoje" },
    { rotulo: "Entregas no prazo (cenário)", valor: formatarPercentual(entrega.pct), dica: `com +${simulador.acrescimo} dia(s) útil(eis)`, destaque: true },
    { rotulo: "Variação da entrega", valor: formatarPontos(variacao(entrega.pct, atual.pctEntrega)), dica: "cenário menos atual" },
    { rotulo: "Entregas que passam a ficar no prazo", valor: formatarInteiro(entrega.ganhas), dica: "estavam fora do prazo" },
  ];
}

function atualizarSimulador() {
  if (todasAsOms.length === 0) return;
  const filtradas = filtrar(todasAsOms, estado);
  const semPolo = filtrar(todasAsOms, { ...estado, polo: "" }); // os gráficos mostram todos os polos
  document.getElementById("saida-prazo").textContent = simulador.prazo;
  document.getElementById("saida-acrescimo").textContent = simulador.acrescimo;
  desenharCartoes(montarCartoesDoSimulador(filtradas), "cartoes-simulador");

  const polos = porPolo(semPolo);
  const g = graficos.simPolos;
  g.data.labels = polos.map((p) => p.polo);
  g.data.datasets[0].data = polos.map((p) => p.pctEntrega);
  g.data.datasets[1].data = polos.map((p) => simularEntrega(filtrar(semPolo, { polo: p.polo }), simulador.acrescimo).pct);
  g.update();
  desenharTabela("tabela-simulador-polos", "Entrega no prazo por polo, atual e no cenário", ["Polo", "Atual", "Cenário"],
    polos.map((p, i) => [p.polo, formatarPercentual(g.data.datasets[0].data[i]), formatarPercentual(g.data.datasets[1].data[i])]));

  const mediaAtual = indicadores(semPolo).pctEntrega;
  const curva = graficos.curva;
  const pior = polos[0];
  const melhor = polos[polos.length - 1];
  const umSoPolo = polos.length < 2;
  const curvaDo = (polo) => curvaPorAcrescimo(filtrar(semPolo, { polo }));
  curva.data.datasets[0].data = curvaPorAcrescimo(semPolo);
  curva.data.datasets[1].data = pior ? curvaDo(pior.polo) : [];
  curva.data.datasets[1].label = pior ? `Pior polo (${pior.polo})` : "Pior polo";
  curva.data.datasets[2].data = melhor && !umSoPolo ? curvaDo(melhor.polo) : [];
  curva.data.datasets[2].label = melhor ? `Melhor polo (${melhor.polo})` : "Melhor polo";
  curva.options.plugins.marcadoresDoSimulador = { media: mediaAtual, acrescimo: simulador.acrescimo };
  curva.update();
  desenharTabela("tabela-curva", "Entrega no prazo conforme o acréscimo no prazo de entrega",
    ["Acréscimo (dias úteis)", ...curva.data.datasets.map((d) => d.label)],
    curva.data.labels.map((rotulo, i) => [`+${rotulo}`, ...curva.data.datasets.map((d) => formatarPercentual(d.data[i] ?? null))]));

  let nota = "";
  if (pior && mediaAtual !== null) {
    const alcance = primeiroAcrescimoQueAlcanca(curvaDo(pior.polo), mediaAtual);
    const quando = alcance === null ? "não alcança a média atual nem com +10 dias úteis"
      : alcance === 0 ? "já está na média atual"
      : `só alcança a média atual (${formatarPercentual(mediaAtual)}) com +${alcance} ${alcance === 1 ? "dia útil" : "dias úteis"}`;
    nota = `O pior polo (${pior.polo}) está em ${formatarPercentual(pior.pctEntrega)} e ${quando}.`;
  }
  document.getElementById("nota-curva").textContent = nota;
  document.getElementById("grafico-curva").setAttribute("aria-label", `Entrega no prazo conforme o acréscimo de 0 a 10 dias úteis. ${nota}`);
  document.getElementById("grafico-simulador-polos").setAttribute("aria-label",
    `Entrega no prazo por polo, atual e no cenário com acréscimo de ${simulador.acrescimo} dia(s) útil(eis) e prazo de coleta de ${simulador.prazo}.`);
}

function ligarSimulador() {
  const prazo = document.getElementById("prazo-coleta");
  const acrescimo = document.getElementById("acrescimo-entrega");
  prazo.addEventListener("input", () => { simulador.prazo = Number(prazo.value); atualizarSimulador(); });
  acrescimo.addEventListener("input", () => { simulador.acrescimo = Number(acrescimo.value); atualizarSimulador(); });
  document.getElementById("restaurar-simulador").addEventListener("click", () => {
    simulador.prazo = 2;
    simulador.acrescimo = 0;
    prazo.value = "2";
    acrescimo.value = "0";
    atualizarSimulador();
  });
}

// ---------- Filtros ----------
function preencherSelect(id, rotuloTodos, valores, formatar = (v) => v) {
  const select = document.getElementById(id);
  select.innerHTML = "";
  select.add(new Option(rotuloTodos, ""));
  for (const valor of valores) select.add(new Option(formatar(valor), valor));
}

function alternarFiltro(campo, valor) {
  estado[campo] = estado[campo] === valor ? "" : valor;
  atualizar();
}

function resumoDosFiltros() {
  const ativos = [];
  if (estado.uf) ativos.push(`UF ${estado.uf}`);
  if (estado.polo) ativos.push(estado.polo);
  if (estado.mes) ativos.push(formatarMes(estado.mes));
  return ativos.length ? `Filtros ativos: ${ativos.join(" · ")}` : "Sem filtros: mostrando todas as OMs.";
}

function atualizar() {
  const filtradas = filtrar(todasAsOms, estado);
  document.getElementById("filtro-uf").value = estado.uf;
  document.getElementById("filtro-polo").value = estado.polo;
  document.getElementById("filtro-mes").value = estado.mes;
  document.getElementById("resumo-filtros").textContent = `${resumoDosFiltros()} (${formatarInteiro(filtradas.length)} OMs)`;
  document.getElementById("vazio").hidden = filtradas.length > 0;
  desenharCartoes(montarCartoes(indicadores(filtradas)));
  // Cada gráfico ignora o próprio filtro: assim ele continua mostrando todas as opções e destaca a escolhida.
  atualizarGraficoMes(filtrar(todasAsOms, { ...estado, mes: "" }));
  atualizarGraficoPolos(filtrar(todasAsOms, { ...estado, polo: "" }));
  atualizarGraficoCidades(filtradas);
  atualizarSimulador();
}

function ligarFiltros() {
  for (const campo of ["uf", "polo", "mes"]) {
    document.getElementById(`filtro-${campo}`).addEventListener("change", (evento) => {
      estado[campo] = evento.target.value;
      atualizar();
    });
  }
  document.getElementById("limpar-filtros").addEventListener("click", () => {
    Object.assign(estado, { uf: "", polo: "", mes: "" });
    atualizar();
  });
}

// ---------- Conferência (?conferir) ----------
function desenharConferencia(resultados) {
  const lista = document.getElementById("lista-conferencia");
  lista.innerHTML = "";
  for (const r of resultados) {
    const item = document.createElement("li");
    item.innerHTML = `<span class="${r.ok ? "ok" : "falhou"}">${r.ok ? "✔" : "✖"}</span> `;
    item.append(`${r.nome}: ${r.obtido} (esperado ${r.esperado})`);
    lista.appendChild(item);
  }
  document.getElementById("conferencia").hidden = false;
}

// ---------- Tema ----------
function aoMudarOTema() {
  carregarPaleta();
  if (todasAsOms.length === 0) return;
  for (const g of Object.values(graficos)) g.destroy();
  criarGraficos();
  atualizar();
}

// ---------- Início ----------
async function iniciar() {
  carregarPaleta();
  iniciarTema(aoMudarOTema);
  try {
    const { oms, meta } = await carregarDados();
    todasAsOms = oms;
    document.getElementById("subtitulo").textContent =
      `Dados 100% sintéticos · ${formatarInteiro(meta.total_oms)} OMs · solicitações de ${formatarData(meta.primeira_solicitacao)} a ${formatarData(meta.ultima_solicitacao)}`;
    preencherSelect("filtro-uf", "Todas as UFs", valoresUnicos(oms, "uf"));
    preencherSelect("filtro-polo", "Todos os polos", valoresUnicos(oms, "polo"));
    preencherSelect("filtro-mes", "Todos os meses", valoresUnicos(oms, "ano_mes"), formatarMes);
    ligarFiltros();
    ligarSimulador();
    criarGraficos();
    atualizar();
    if (new URLSearchParams(window.location.search).has("conferir")) desenharConferencia(conferir(oms));
  } catch (erro) {
    const caixa = document.getElementById("erro");
    caixa.textContent = `${erro.message} Se você abriu o arquivo direto do disco, use um servidor local (veja o README).`;
    caixa.hidden = false;
    document.getElementById("subtitulo").textContent = "Não foi possível carregar os dados.";
  }
}

iniciar();
