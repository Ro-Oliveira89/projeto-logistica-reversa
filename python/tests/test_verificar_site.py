import json

import pytest

from gerador.config import RAIZ
from verificar_site import verificar


@pytest.fixture
def site(tmp_path):
    """Um site mínimo e correto, para os testes estragarem de propósito."""
    (tmp_path / "css").mkdir()
    (tmp_path / "js").mkdir()
    (tmp_path / "dados").mkdir()
    (tmp_path / "css" / "estilo.css").write_text("body {}", encoding="utf-8")
    (tmp_path / "js" / "app.js").write_text('import { a } from "./dados.js";\nfetch("dados/oms.json");', encoding="utf-8")
    (tmp_path / "js" / "dados.js").write_text("export const a = 1;", encoding="utf-8")
    (tmp_path / "index.html").write_text(
        '<html><head><link rel="stylesheet" href="css/estilo.css"></head><body>'
        '<script type="module" src="js/app.js"></script><a href="https://github.com/alguem/repo">repo</a><a href="#topo">topo</a></body></html>',
        encoding="utf-8")
    oma = {"om": 1, "polo": "POLO_01", "uf": "AL", "cidade": "X", "ano_mes": "2026-01", "status_coleta": "a", "status_entrega": "b"}
    (tmp_path / "dados" / "oms.json").write_text(json.dumps([oma]), encoding="utf-8")
    (tmp_path / "dados" / "meta.json").write_text("{}", encoding="utf-8")
    (tmp_path / "dados" / "qualidade.json").write_text("[]", encoding="utf-8")
    return tmp_path


def test_site_correto_nao_tem_problemas(site):
    assert verificar(site) == []


def test_arquivo_de_estilo_que_sumiu(site):
    (site / "css" / "estilo.css").unlink()
    assert any("css/estilo.css" in p for p in verificar(site))


def test_modulo_js_que_sumiu(site):
    (site / "js" / "dados.js").unlink()
    assert any("./dados.js" in p for p in verificar(site))


def test_json_de_dados_ausente_ou_invalido(site):
    (site / "dados" / "meta.json").write_text("{quebrado", encoding="utf-8")
    (site / "dados" / "qualidade.json").unlink()
    problemas = verificar(site)
    assert any("meta.json" in p and "JSON válido" in p for p in problemas)
    assert any("qualidade.json" in p for p in problemas)


def test_texto_de_exemplo_esquecido(site):
    html = site / "index.html"
    html.write_text(html.read_text(encoding="utf-8") + "<p>github.com/SEU-USUARIO/projeto</p>", encoding="utf-8")
    assert any("SEU-USUARIO" in p for p in verificar(site))


def test_pasta_sem_index(tmp_path):
    assert verificar(tmp_path) == [f"Falta o arquivo index.html na pasta {tmp_path.name}"]


def test_o_site_real_esta_pronto_para_publicar():
    assert verificar(RAIZ / "docs") == []
