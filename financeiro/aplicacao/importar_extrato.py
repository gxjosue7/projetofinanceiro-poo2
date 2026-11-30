from financeiro.aplicacao.importacao import FabricaImportador
from financeiro.aplicacao.registrar_lancamento import RegistrarLancamento


class ImportarExtrato:

    def __init__(
        self,
        fabrica_importador: FabricaImportador,
        registrar_lancamento: RegistrarLancamento,
    ):
        self._fabrica_importador = fabrica_importador
        self._registrar_lancamento = registrar_lancamento

    def executar(self, banco, arquivo, conta):
        importador = self._fabrica_importador.criar(banco)
        lancamentos = importador.importar(arquivo)
        for lancamento in lancamentos:
            self._registrar_lancamento.executar(conta, lancamento)
        return lancamentos
