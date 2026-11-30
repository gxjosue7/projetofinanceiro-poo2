from financeiro.dominio.eventos import LancamentoRegistrado


class RegistrarLancamento:

    def __init__(self, repositorio_lancamento, barramento):
        self._repositorio_lancamento = repositorio_lancamento
        self._barramento = barramento

    def executar(self, conta, lancamento):
        conta.registrar_lancamento(lancamento)
        self._repositorio_lancamento.adicionar(lancamento)
        self._barramento.publicar(LancamentoRegistrado(lancamento))
        return lancamento
