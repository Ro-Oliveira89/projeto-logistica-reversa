"""Confere se a pasta docs/ está pronta para o GitHub Pages: arquivos existem, JSON válido e nenhum texto de exemplo esquecido."""
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

from gerador.config import RAIZ

CAMPOS_OBRIGATORIOS_DAS_OMS = {"om", "polo", "uf", "cidade", "ano_mes", "status_coleta", "status_entrega"}
TEXTO_DE_EXEMPLO = "SEU-USUARIO"


class ColetorDeReferencias(HTMLParser):
    """Junta os endereços de arquivos que o HTML usa (script, css, imagens e links)."""

    def __init__(self) -> None:
        super().__init__()
        self.referencias: list[str] = []

    def handle_starttag(self, tag, atributos):
        valores = dict(atributos)
        if tag in ("script", "img", "source") and valores.get("src"):
            self.referencias.append(valores["src"])
        if tag in ("link", "a") and valores.get("href"):
            self.referencias.append(valores["href"])


def _e_local(referencia: str) -> bool:
    return not referencia.startswith(("http://", "https://", "//", "#", "data:", "mailto:"))


def verificar(pasta: Path) -> list[str]:
    """Devolve a lista de problemas encontrados (lista vazia = pronto para publicar)."""
    problemas: list[str] = []
    index = pasta / "index.html"
    if not index.exists():
        return [f"Falta o arquivo {index.name} na pasta {pasta.name}"]
    texto = index.read_text(encoding="utf-8")

    coletor = ColetorDeReferencias()
    coletor.feed(texto)
    for referencia in coletor.referencias:
        if _e_local(referencia) and not (pasta / referencia.split("#")[0].split("?")[0]).exists():
            problemas.append(f"index.html usa '{referencia}', mas o arquivo não existe")

    for arquivo_js in sorted((pasta / "js").glob("*.js")):
        codigo = arquivo_js.read_text(encoding="utf-8")
        for importado in re.findall(r"""from\s+["'](\.[^"']+)["']""", codigo):
            if not (arquivo_js.parent / importado).exists():
                problemas.append(f"{arquivo_js.name} importa '{importado}', mas o arquivo não existe")
        for dado in re.findall(r"""["'](dados/[^"']+\.json)["']""", codigo):
            if not (pasta / dado).exists():
                problemas.append(f"{arquivo_js.name} lê '{dado}', mas o arquivo não existe (rode python python\\exportar_web.py)")

    for nome in ("oms.json", "meta.json", "qualidade.json"):
        caminho = pasta / "dados" / nome
        if not caminho.exists():
            problemas.append(f"Falta dados/{nome}")
            continue
        try:
            conteudo = json.loads(caminho.read_text(encoding="utf-8"))
        except json.JSONDecodeError as erro:
            problemas.append(f"dados/{nome} não é um JSON válido ({erro})")
            continue
        if nome == "oms.json":
            if not conteudo:
                problemas.append("dados/oms.json está vazio")
            elif not CAMPOS_OBRIGATORIOS_DAS_OMS <= set(conteudo[0]):
                problemas.append("dados/oms.json não tem todos os campos que a página usa")

    if TEXTO_DE_EXEMPLO in texto:
        problemas.append(f"index.html ainda tem o texto de exemplo {TEXTO_DE_EXEMPLO} ({texto.count(TEXTO_DE_EXEMPLO)} vezes): troque pelo seu usuário do GitHub")
    return problemas


def main() -> int:
    pasta = RAIZ / "docs"
    problemas = verificar(pasta)
    if problemas:
        print(f"{len(problemas)} problema(s) em {pasta.name}/:")
        for problema in problemas:
            print(f"  ✖ {problema}")
        return 1
    print(f"✔ {pasta.name}/ está pronta para publicar no GitHub Pages.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
