from typing import Protocol


class ExportadorExtrato(Protocol):

    def exportar(self, extrato, caminho):
        ...
