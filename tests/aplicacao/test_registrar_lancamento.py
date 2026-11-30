import pytest
from financeiro.aplicacao.barramento_eventos import BarramentoEventos
from financeiro.aplicacao.registrar_lancamento import RegistrarLancamento
from financeiro.dominio.categoria import Categoria
from financeiro.dominio.conta import Conta
from financeiro.dominio.eventos import LancamentoRegistrado
from financeiro.dominio.lancamento import Lancamento


class BarramentoEspiao(BarramentoEventos):

    def __init__(self):
        self.publicados = []

    def inscrever(self, tipo_evento, manipulador):
        raise NotImplementedError

    def publicar(self, evento):
        self.publicados.append(evento)


class TestRegistrarLancamento:

    def test_registra_na_conta_e_guarda_no_repositorio(self, repositorio):
        conta = Conta("Corrente", 1000.0)
        lancamento = Lancamento("Mercado", -300.0, "2026-08-05", Categoria("Alimentacao"))
        RegistrarLancamento(repositorio, BarramentoEspiao()).executar(conta, lancamento)
        assert conta.saldo == 700.0
        assert repositorio.obter(lancamento.id).descricao == "Mercado"

    def test_publica_o_fato_depois_de_guardar(self, repositorio):
        barramento = BarramentoEspiao()
        conta = Conta("Corrente", 1000.0)
        lancamento = Lancamento("Mercado", -300.0, "2026-08-05", Categoria("Alimentacao"))
        RegistrarLancamento(repositorio, barramento).executar(conta, lancamento)
        assert barramento.publicados == [LancamentoRegistrado(lancamento)]
        assert barramento.publicados[0].lancamento.id is not None

    def test_saldo_insuficiente_nao_guarda_nem_publica(self, repositorio):
        barramento = BarramentoEspiao()
        conta = Conta("Corrente", 100.0)
        lancamento = Lancamento("Carro", -5000.0, "2026-08-05", Categoria("Transporte"))
        with pytest.raises(ValueError):
            RegistrarLancamento(repositorio, barramento).executar(conta, lancamento)
        assert repositorio.listar() == []
        assert barramento.publicados == []
