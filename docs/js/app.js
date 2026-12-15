import { carregarDados } from "./dados.js";
import { indicadores } from "./calculos.js";
import { conferir } from "./conferir.js";
import { formatarData, formatarInteiro, formatarPercentual } from "./formatos.js";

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

function desenharCartoes(cartoes) {
  const area = document.getElementById("cartoes");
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

async function iniciar() {
  try {
    const { oms, meta } = await carregarDados();
    const ind = indicadores(oms);
    document.getElementById("subtitulo").textContent =
      `Dados 100% sintéticos · ${formatarInteiro(meta.total_oms)} OMs · solicitações de ${formatarData(meta.primeira_solicitacao)} a ${formatarData(meta.ultima_solicitacao)}`;
    desenharCartoes(montarCartoes(ind));
    if (new URLSearchParams(window.location.search).has("conferir")) {
      desenharConferencia(conferir(ind));
    }
  } catch (erro) {
    const caixa = document.getElementById("erro");
    caixa.textContent = `${erro.message} Se você abriu o arquivo direto do disco, use um servidor local (veja o README).`;
    caixa.hidden = false;
    document.getElementById("subtitulo").textContent = "Não foi possível carregar os dados.";
  }
}

iniciar();
