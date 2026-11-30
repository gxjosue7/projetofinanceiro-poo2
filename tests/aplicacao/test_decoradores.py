import pytest
from financeiro.aplicacao.decoradores import ComLog, ComTempo


class CasoDeUsoFalso:

    def __init__(self, erro=None):
        self.chamadas = []
        self._erro = erro

    def executar(self, *args, **kwargs):
        self.chamadas.append((args, kwargs))
        if self._erro:
            raise self._erro
        return "resultado"


class TestComLog:

    def test_registra_inicio_e_fim_e_devolve_o_resultado(self):
        linhas = []
        caso = CasoDeUsoFalso()
        resultado = ComLog(caso, linhas.append, "Importar").executar(1, banco="alfa")
        assert resultado == "resultado"
        assert caso.chamadas == [((1,), {"banco": "alfa"})]
        assert linhas == ["Importar: inicio", "Importar: fim"]

    def test_registra_a_falha_e_deixa_o_erro_subir(self):
        linhas = []
        caso = CasoDeUsoFalso(erro=ValueError("saldo insuficiente"))
        with pytest.raises(ValueError):
            ComLog(caso, linhas.append, "Importar").executar()
        assert linhas == [
            "Importar: inicio",
            "Importar: falhou (ValueError: saldo insuficiente)",
        ]


class TestComTempo:

    def test_registra_a_duracao_com_o_relogio_injetado(self):
        linhas = []
        tempos = iter([10.0, 10.5])
        caso = CasoDeUsoFalso()
        resultado = ComTempo(caso, linhas.append, "Importar", lambda: next(tempos)).executar()
        assert resultado == "resultado"
        assert linhas == ["Importar: 0.500s"]

    def test_registra_a_duracao_mesmo_quando_falha(self):
        linhas = []
        tempos = iter([1.0, 1.25])
        caso = CasoDeUsoFalso(erro=RuntimeError("falhou"))
        with pytest.raises(RuntimeError):
            ComTempo(caso, linhas.append, "Importar", lambda: next(tempos)).executar()
        assert linhas == ["Importar: 0.250s"]


class TestEmpilhamento:

    def test_as_capas_se_empilham(self):
        linhas = []
        tempos = iter([0.0, 2.0])
        caso = CasoDeUsoFalso()
        empilhado = ComTempo(ComLog(caso, linhas.append, "X"), linhas.append, "X", lambda: next(tempos))
        assert empilhado.executar() == "resultado"
        assert linhas == ["X: inicio", "X: fim", "X: 2.000s"]
