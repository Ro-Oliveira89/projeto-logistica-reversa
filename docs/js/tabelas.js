// Tabela alternativa de cada gráfico: os mesmos números em texto, para leitores de tela e para quem prefere ler.
export function desenharTabela(idDosDetalhes, legenda, cabecalhos, linhas) {
  const area = document.getElementById(idDosDetalhes).querySelector(".tabela-rolavel");
  area.innerHTML = "";
  // A área pode rolar: precisa ser alcançável pelo teclado e ter um nome para o leitor de tela.
  area.tabIndex = 0;
  area.setAttribute("role", "region");
  area.setAttribute("aria-label", `Tabela: ${legenda}`);
  const tabela = document.createElement("table");
  const caption = document.createElement("caption");
  caption.textContent = legenda;
  tabela.appendChild(caption);

  const cabeca = tabela.createTHead().insertRow();
  for (const texto of cabecalhos) {
    const th = document.createElement("th");
    th.scope = "col";
    th.textContent = texto;
    cabeca.appendChild(th);
  }

  const corpo = tabela.createTBody();
  for (const linha of linhas) {
    const tr = corpo.insertRow();
    linha.forEach((valor, i) => {
      const celula = document.createElement(i === 0 ? "th" : "td");
      if (i === 0) celula.scope = "row";
      celula.textContent = valor;
      tr.appendChild(celula);
    });
  }
  area.appendChild(tabela);
}
