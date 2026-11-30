class ListarLancamentos:

    def __init__(self, repositorio_lancamento):
        self._repositorio_lancamento = repositorio_lancamento

    def executar(self):
        return self._repositorio_lancamento.listar()
