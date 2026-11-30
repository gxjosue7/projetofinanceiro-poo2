from financeiro.aplicacao.manipuladores.alertar_gasto_alto import AlertarGastoAlto
from financeiro.aplicacao.manipuladores.registrar_auditoria import RegistrarAuditoria
from financeiro.dominio.categoria import Categoria
from financeiro.dominio.eventos import LancamentoRegistrado
from financeiro.dominio.lancamento import Lancamento
from financeiro.infraestrutura.registro_auditoria_em_memoria import RegistroAuditoriaEmMemoria


def _evento(valor, descricao="Aluguel"):
    lancamento = Lancamento(descricao, valor, "2026-08-05", Categoria("Moradia"))
    lancamento.atribuir_id(7)
    return LancamentoRegistrado(lancamento)


class TestRegistrarAuditoria:

    def test_deixa_uma_linha_com_o_fato(self):
        registro = RegistroAuditoriaEmMemoria()
        RegistrarAuditoria(registro)(_evento(-1200.0))
        assert registro.entradas() == [
            "LancamentoRegistrado: lancamento 7, Aluguel, R$ -1200.00"
        ]


class TestAlertarGastoAlto:

    def test_avisa_quando_o_gasto_atinge_o_limite(self):
        avisos = []
        AlertarGastoAlto(1000.0, avisos.append)(_evento(-1000.0))
        assert len(avisos) == 1
        assert "ALERTA" in avisos[0]
        assert "Aluguel" in avisos[0]

    def test_nao_avisa_gasto_abaixo_do_limite(self):
        avisos = []
        AlertarGastoAlto(1000.0, avisos.append)(_evento(-999.0))
        assert avisos == []

    def test_nao_avisa_entrada_de_dinheiro(self):
        avisos = []
        AlertarGastoAlto(1000.0, avisos.append)(_evento(5000.0, "Salario"))
        assert avisos == []
