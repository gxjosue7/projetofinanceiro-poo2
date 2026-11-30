from abc import ABC, abstractmethod


class RegistroAuditoria(ABC):

    @abstractmethod
    def registrar(self, entrada):
        ...

    @abstractmethod
    def entradas(self):
        ...
