from financeiro.dominio.conta import Conta


class CarregarConta:

    def __init__(self, repositorio_lancamento):
        self._repositorio_lancamento = repositorio_lancamento

    def executar(self, nome, saldo_inicial):
        conta = Conta(nome, saldo_inicial)
        for lancamento in self._repositorio_lancamento.listar():
            conta.registrar_lancamento(lancamento)
        return conta
