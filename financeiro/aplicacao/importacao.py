from abc import ABC, abstractmethod
from typing import Protocol


class Importador(ABC):

    @abstractmethod
    def importar(self, caminho):
        ...


class FabricaImportador(Protocol):

    def criar(self, banco):
        ...
