import ast
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent / "financeiro"


def _modulos_importados(camada):
    importados = set()
    for arquivo in (RAIZ / camada).rglob("*.py"):
        arvore = ast.parse(arquivo.read_text(encoding="utf-8"))
        for no in ast.walk(arvore):
            if isinstance(no, ast.ImportFrom) and no.module:
                importados.add(no.module)
            elif isinstance(no, ast.Import):
                for alias in no.names:
                    importados.add(alias.name)
    return importados


def _camadas_importadas(camada):
    camadas = set()
    for modulo in _modulos_importados(camada):
        partes = modulo.split(".")
        if partes[0] == "financeiro" and len(partes) > 1:
            camadas.add(partes[1])
    return camadas


def test_as_quatro_camadas_existem_e_tem_arquivos():
    for camada in ("dominio", "aplicacao", "infraestrutura", "entrada"):
        arquivos = [a for a in (RAIZ / camada).glob("*.py") if a.name != "__init__.py"]
        assert arquivos, f"camada {camada} esta vazia"


def test_dominio_nao_conhece_as_outras_camadas():
    assert _camadas_importadas("dominio") <= {"dominio"}


def test_aplicacao_so_depende_de_dominio_e_dela_mesma():
    assert _camadas_importadas("aplicacao") <= {"dominio", "aplicacao"}


def test_infraestrutura_so_depende_de_dominio_e_aplicacao():
    assert _camadas_importadas("infraestrutura") <= {"dominio", "aplicacao", "infraestrutura"}


def test_entrada_nao_conhece_a_infraestrutura():
    assert "infraestrutura" not in _camadas_importadas("entrada")


def test_nenhuma_camada_interna_importa_a_entrada():
    for camada in ("dominio", "aplicacao", "infraestrutura"):
        assert "entrada" not in _camadas_importadas(camada), camada


def test_dominio_nao_usa_sqlite_nem_leitura_de_arquivos():
    bibliotecas = {modulo.split(".")[0] for modulo in _modulos_importados("dominio")}
    assert not bibliotecas & {"sqlite3", "csv", "json"}


def test_nao_ha_modulos_soltos_alem_da_raiz_de_composicao():
    soltos = {a.name for a in RAIZ.glob("*.py")} - {"__init__.py", "composicao.py"}
    assert soltos == set()
