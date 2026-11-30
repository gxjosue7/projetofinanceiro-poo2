from financeiro.dominio.banco import Banco
from financeiro.infraestrutura.importador import ImportadorBancoAlfa, ImportadorBancoBeta


class CriadorImportador:

    def __init__(self, criador_leitor):
        self._criador_leitor = criador_leitor

    def criar(self, banco):
        if banco == Banco.ALFA:
            return ImportadorBancoAlfa(self._criador_leitor)
        if banco == Banco.BETA:
            return ImportadorBancoBeta(self._criador_leitor)
        raise ValueError(f"Banco desconhecido: {banco}")
