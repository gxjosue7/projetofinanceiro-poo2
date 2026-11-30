from financeiro.aplicacao.carregar_conta import CarregarConta
from financeiro.aplicacao.listar_lancamentos import ListarLancamentos
from financeiro.dominio.categoria import Categoria
from financeiro.dominio.lancamento import Lancamento


class TestListarLancamentos:

    def test_devolve_o_que_esta_guardado(self, repositorio):
        repositorio.adicionar(Lancamento("Mercado", -50.0, "2026-08-01", Categoria("Alimentacao")))
        assert len(ListarLancamentos(repositorio).executar()) == 1

    def test_sem_lancamentos_devolve_lista_vazia(self, repositorio):
        assert ListarLancamentos(repositorio).executar() == []


class TestCarregarConta:

    def test_conta_nova_tem_o_saldo_inicial(self, repositorio):
        conta = CarregarConta(repositorio).executar("Corrente", 1000.0)
        assert conta.saldo == 1000.0

    def test_reconstroi_o_saldo_a_partir_dos_lancamentos_guardados(self, repositorio):
        repositorio.adicionar(Lancamento("Salario", 3000.0, "2026-08-01", Categoria("Renda")))
        repositorio.adicionar(Lancamento("Mercado", -300.0, "2026-08-05", Categoria("Alimentacao")))
        conta = CarregarConta(repositorio).executar("Corrente", 1000.0)
        assert conta.saldo == 3700.0
