class RegistrarAuditoria:

    def __init__(self, registro):
        self._registro = registro

    def __call__(self, evento):
        lancamento = evento.lancamento
        self._registro.registrar(
            f"{type(evento).__name__}: lancamento {lancamento.id}, "
            f"{lancamento.descricao}, R$ {lancamento.valor:.2f}"
        )
