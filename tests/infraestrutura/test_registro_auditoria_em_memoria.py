from financeiro.infraestrutura.registro_auditoria_em_memoria import RegistroAuditoriaEmMemoria


class TestRegistroAuditoriaEmMemoria:

    def test_guarda_as_entradas_na_ordem(self):
        registro = RegistroAuditoriaEmMemoria()
        registro.registrar("primeira")
        registro.registrar("segunda")
        assert registro.entradas() == ["primeira", "segunda"]

    def test_alterar_a_lista_devolvida_nao_altera_o_registro(self):
        registro = RegistroAuditoriaEmMemoria()
        registro.registrar("primeira")
        registro.entradas().append("intrusa")
        assert registro.entradas() == ["primeira"]
