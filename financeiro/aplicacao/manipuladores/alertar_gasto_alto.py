class AlertarGastoAlto:

    def __init__(self, limite, avisar):
        self._limite = limite
        self._avisar = avisar

    def __call__(self, evento):
        lancamento = evento.lancamento
        if lancamento.valor < 0 and -lancamento.valor >= self._limite:
            self._avisar(
                f"ALERTA: gasto de R$ {-lancamento.valor:.2f} em "
                f"{lancamento.descricao} (limite R$ {self._limite:.2f})"
            )
