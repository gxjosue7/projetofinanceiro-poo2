from financeiro.aplicacao.exportacao import ExportadorExtrato
from financeiro.dominio.extrato import Extrato
from financeiro.dominio.fechamento import Fechamento


class GerarRelatorioMensal:

    def __init__(self, repositorio_lancamento, exportador: ExportadorExtrato):
        self._repositorio_lancamento = repositorio_lancamento
        self._exportador = exportador

    def executar(self, periodo, caminho):
        lancamentos = self._repositorio_lancamento.listar()
        extrato = Extrato(periodo, [Fechamento(lancamentos)])
        self._exportador.exportar(extrato, caminho)
        return extrato
