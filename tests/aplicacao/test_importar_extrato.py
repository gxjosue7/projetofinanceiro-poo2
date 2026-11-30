from financeiro.aplicacao.barramento_eventos import BarramentoEventos
from financeiro.aplicacao.importacao import Importador
from financeiro.aplicacao.importar_extrato import ImportarExtrato
from financeiro.aplicacao.registrar_lancamento import RegistrarLancamento
from financeiro.dominio.banco import Banco
from financeiro.dominio.categoria import Categoria
from financeiro.dominio.conta import Conta
from financeiro.dominio.lancamento import Lancamento


class ImportadorFalso(Importador):

    def importar(self, caminho):
        return [
            Lancamento("Salario", 3000.0, "2026-08-01", Categoria("Renda")),
            Lancamento("Mercado", -300.0, "2026-08-05", Categoria("Alimentacao")),
        ]


class BarramentoMudo(BarramentoEventos):

    def inscrever(self, tipo_evento, manipulador):
        pass

    def publicar(self, evento):
        pass


class FabricaImportadorFalsa:

    def __init__(self):
        self.bancos_pedidos = []

    def criar(self, banco):
        self.bancos_pedidos.append(banco)
        return ImportadorFalso()


class TestImportarExtrato:

    def test_importa_registra_na_conta_e_guarda(self, repositorio):
        fabrica = FabricaImportadorFalsa()
        caso_de_uso = ImportarExtrato(fabrica, RegistrarLancamento(repositorio, BarramentoMudo()))
        conta = Conta("Corrente", 1000.0)
        lancamentos = caso_de_uso.executar(Banco.ALFA, "qualquer.csv", conta)
        assert len(lancamentos) == 2
        assert conta.saldo == 3700.0
        assert len(repositorio.listar()) == 2
        assert fabrica.bancos_pedidos == [Banco.ALFA]
