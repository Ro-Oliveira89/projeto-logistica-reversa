// Leitura dos arquivos JSON gerados pelo Python (pasta dados/).
async function lerJson(caminho) {
  const resposta = await fetch(caminho);
  if (!resposta.ok) {
    throw new Error(`Não foi possível ler ${caminho} (erro ${resposta.status}).`);
  }
  return resposta.json();
}

export async function carregarDados() {
  const [oms, meta, qualidade] = await Promise.all([
    lerJson("dados/oms.json"),
    lerJson("dados/meta.json"),
    lerJson("dados/qualidade.json"),
  ]);
  return { oms, meta, qualidade };
}
