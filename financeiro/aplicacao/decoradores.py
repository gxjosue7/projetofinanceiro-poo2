class ComLog:

    def __init__(self, caso_de_uso, registrar, nome):
        self._caso_de_uso = caso_de_uso
        self._registrar = registrar
        self._nome = nome

    def executar(self, *args, **kwargs):
        self._registrar(f"{self._nome}: inicio")
        try:
            resultado = self._caso_de_uso.executar(*args, **kwargs)
        except Exception as erro:
            self._registrar(f"{self._nome}: falhou ({type(erro).__name__}: {erro})")
            raise
        self._registrar(f"{self._nome}: fim")
        return resultado


class ComTempo:

    def __init__(self, caso_de_uso, registrar, nome, relogio):
        self._caso_de_uso = caso_de_uso
        self._registrar = registrar
        self._nome = nome
        self._relogio = relogio

    def executar(self, *args, **kwargs):
        inicio = self._relogio()
        try:
            return self._caso_de_uso.executar(*args, **kwargs)
        finally:
            duracao = self._relogio() - inicio
            self._registrar(f"{self._nome}: {duracao:.3f}s")
