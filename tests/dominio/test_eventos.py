import dataclasses

import pytest
from financeiro.dominio.categoria import Categoria
from financeiro.dominio.eventos import LancamentoRegistrado
from financeiro.dominio.lancamento import Lancamento


class TestLancamentoRegistrado:

    def setup_method(self):
        self.lancamento = Lancamento("Mercado", -150.0, "2026-08-01", Categoria("Alimentacao"))

    def test_carrega_o_lancamento(self):
        evento = LancamentoRegistrado(self.lancamento)
        assert evento.lancamento is self.lancamento

    def test_evento_e_imutavel(self):
        evento = LancamentoRegistrado(self.lancamento)
        with pytest.raises(dataclasses.FrozenInstanceError):
            evento.lancamento = None

    def test_eventos_com_o_mesmo_lancamento_sao_iguais(self):
        assert LancamentoRegistrado(self.lancamento) == LancamentoRegistrado(self.lancamento)
