from financeiro.aplicacao.gerar_relatorio_mensal import GerarRelatorioMensal
from financeiro.dominio.categoria import Categoria
from financeiro.dominio.lancamento import Lancamento


class ExportadorEspiao:

    def __init__(self):
        self.extratos = []

    def exportar(self, extrato, caminho):
        self.extratos.append(extrato)


class TestGerarRelatorioMensal:

    def test_monta_o_extrato_com_os_lancamentos_guardados(self, repositorio):
        repositorio.adicionar(Lancamento("Salario", 3000.0, "2026-08-01", Categoria("Renda")))
        repositorio.adicionar(Lancamento("Mercado", -300.0, "2026-08-05", Categoria("Alimentacao")))
        exportador = ExportadorEspiao()
        extrato = GerarRelatorioMensal(repositorio, exportador).executar("2026-08", "saida.csv")
        assert extrato.saldo_final() == 2700.0
        assert extrato.periodo == "2026-08"
        assert exportador.extratos == [extrato]

    def test_sem_lancamentos_gera_extrato_zerado(self, repositorio):
        exportador = ExportadorEspiao()
        extrato = GerarRelatorioMensal(repositorio, exportador).executar("2026-08", "saida.csv")
        assert extrato.total_lancamentos() == 0
        assert extrato.saldo_final() == 0.0
