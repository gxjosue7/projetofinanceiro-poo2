from financeiro.aplicacao.barramento_eventos import BarramentoEventos


class BarramentoEmMemoria(BarramentoEventos):

    def __init__(self, ao_falhar=None):
        self._manipuladores = {}
        self._ao_falhar = ao_falhar

    def inscrever(self, tipo_evento, manipulador):
        self._manipuladores.setdefault(tipo_evento, []).append(manipulador)

    def publicar(self, evento):
        for manipulador in list(self._manipuladores.get(type(evento), [])):
            try:
                manipulador(evento)
            except Exception as erro:
                if self._ao_falhar is None:
                    raise
                self._ao_falhar(evento, manipulador, erro)
