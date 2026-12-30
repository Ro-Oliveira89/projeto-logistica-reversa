// Tema claro e escuro. A escolha da pessoa fica guardada no navegador; sem escolha, vale a preferência do sistema.
const CHAVE = "tema-do-painel";

// Cores dos gráficos em cada tema. As de texto passam de 4,5:1 de contraste; as de barras e linhas, de 3:1.
const PALETAS = {
  claro: { azul: "#1F3864", laranja: "#D9650F", laranjaTexto: "#B34A00", cinza: "#8C8C8C", vermelho: "#C00000",
           texto: "#1F3864", textoSuave: "#595959", grade: "#E5E8EE" },
  escuro: { azul: "#8FB4F0", laranja: "#F29A5B", laranjaTexto: "#F5A15F", cinza: "#7C8799", vermelho: "#FF7B7B",
            texto: "#E6ECF7", textoSuave: "#B4BED0", grade: "#2A3550" },
};

export function temaAtual() {
  return document.documentElement.dataset.tema === "escuro" ? "escuro" : "claro";
}

export function paleta() {
  return PALETAS[temaAtual()];
}

function guardar(tema) {
  try {
    localStorage.setItem(CHAVE, tema);
  } catch (_erro) {
    // navegação privativa pode bloquear o armazenamento; a escolha só não será lembrada
  }
}

export function iniciarTema(aoMudar) {
  const botao = document.getElementById("botao-tema");
  const mostrarEstado = () => botao.setAttribute("aria-pressed", String(temaAtual() === "escuro"));
  mostrarEstado();
  botao.addEventListener("click", () => {
    const novo = temaAtual() === "escuro" ? "claro" : "escuro";
    document.documentElement.dataset.tema = novo;
    guardar(novo);
    mostrarEstado();
    aoMudar();
  });
}
