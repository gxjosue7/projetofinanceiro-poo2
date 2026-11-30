from financeiro.aplicacao.registro_auditoria import RegistroAuditoria


class RegistroAuditoriaEmMemoria(RegistroAuditoria):

    def __init__(self):
        self._entradas = []

    def registrar(self, entrada):
        self._entradas.append(entrada)

    def entradas(self):
        return list(self._entradas)
