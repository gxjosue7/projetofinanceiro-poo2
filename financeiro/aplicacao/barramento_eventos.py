from abc import ABC, abstractmethod


class BarramentoEventos(ABC):

    @abstractmethod
    def inscrever(self, tipo_evento, manipulador):
        ...

    @abstractmethod
    def publicar(self, evento):
        ...
