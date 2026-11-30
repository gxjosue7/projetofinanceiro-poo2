import pytest
from financeiro.composicao import montar_sistema
from financeiro.entrada.menu import Menu


class Roteiro:

    def __init__(self, *respostas):
        self._respostas = iter([*respostas, "0"])

    def __call__(self, pergunta):
        return next(self._respostas)


def _rodar(sistema, *respostas):
    linhas = []
    Menu(sistema, entrada=Roteiro(*respostas), saida=linhas.append).executar()
    return linhas


@pytest.fixture
def sistema():
    return montar_sistema("memoria", registrar=lambda mensagem: None)


def _extrato(tmp_path):
    arquivo = tmp_path / "extrato.csv"
    arquivo.write_text(
        "descricao,valor,data,categoria\n"
        "Salario,3000.0,2026-08-01,Renda\n"
        "Mercado,-300.0,2026-08-05,Alimentacao\n",
        encoding="utf-8",
    )
    return str(arquivo)


class TestMenu:

    def test_ver_saldo(self, sistema):
        assert "Saldo: R$ 1000.00" in _rodar(sistema, "1")

    def test_registrar_e_listar_lancamento(self, sistema):
        linhas = _rodar(sistema, "3", "Mercado", "-200", "2026-08-01", "Alimentacao", "2")
        assert "Lancamento 1 registrado. Saldo: R$ 800.00" in linhas
        assert "1. 2026-08-01 Mercado R$ -200.00 (Alimentacao)" in linhas

    def test_importar_extrato(self, sistema, tmp_path):
        linhas = _rodar(sistema, "4", "alfa", _extrato(tmp_path), "1")
        assert "2 lancamento(s) importado(s). Saldo: R$ 3700.00" in linhas
        assert "Saldo: R$ 3700.00" in linhas

    def test_gerar_relatorio(self, sistema, tmp_path):
        relatorio = str(tmp_path / "relatorio.csv")
        _rodar(sistema, "4", "alfa", _extrato(tmp_path))
        linhas = _rodar(sistema, "5", "2026-08", relatorio)
        assert f"Relatorio gerado em {relatorio}. Saldo final: R$ 2700.00" in linhas

    def test_ver_auditoria_depois_de_registrar(self, sistema):
        linhas = _rodar(sistema, "3", "Mercado", "-200", "2026-08-01", "Alimentacao", "6")
        assert "LancamentoRegistrado: lancamento 1, Mercado, R$ -200.00" in linhas

    def test_auditoria_vazia(self, sistema):
        assert "Nenhuma entrada de auditoria." in _rodar(sistema, "6")

    def test_opcao_invalida_nao_derruba_o_menu(self, sistema):
        assert "Opcao invalida." in _rodar(sistema, "9")

    def test_valor_nao_numerico_vira_mensagem(self, sistema):
        linhas = _rodar(sistema, "3", "Mercado", "abc")
        assert "Erro: digite um numero" in linhas

    def test_saldo_insuficiente_vira_mensagem(self, sistema):
        linhas = _rodar(sistema, "3", "Carro", "-5000", "2026-08-01", "Transporte")
        assert "Erro: Saldo insuficiente" in linhas

    def test_banco_desconhecido_vira_mensagem(self, sistema):
        linhas = _rodar(sistema, "4", "gama", "x.csv")
        assert "Erro: banco desconhecido (use alfa ou beta)" in linhas

    def test_arquivo_inexistente_vira_mensagem(self, sistema, tmp_path):
        linhas = _rodar(sistema, "4", "alfa", str(tmp_path / "nao_existe.csv"))
        assert any(l.startswith("Erro:") for l in linhas)
