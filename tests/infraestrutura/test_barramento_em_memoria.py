import pytest
from financeiro.infraestrutura.barramento_em_memoria import BarramentoEmMemoria


class EventoA:
    pass


class EventoB:
    pass


class TestBarramentoEmMemoria:

    def test_entrega_o_evento_a_quem_se_inscreveu_no_tipo(self):
        recebidos = []
        barramento = BarramentoEmMemoria()
        barramento.inscrever(EventoA, recebidos.append)
        evento = EventoA()
        barramento.publicar(evento)
        assert recebidos == [evento]

    def test_nao_entrega_eventos_de_outro_tipo(self):
        recebidos = []
        barramento = BarramentoEmMemoria()
        barramento.inscrever(EventoA, recebidos.append)
        barramento.publicar(EventoB())
        assert recebidos == []

    def test_entrega_na_ordem_de_inscricao(self):
        ordem = []
        barramento = BarramentoEmMemoria()
        barramento.inscrever(EventoA, lambda e: ordem.append("primeiro"))
        barramento.inscrever(EventoA, lambda e: ordem.append("segundo"))
        barramento.publicar(EventoA())
        assert ordem == ["primeiro", "segundo"]

    def test_publicar_sem_inscritos_nao_faz_nada(self):
        BarramentoEmMemoria().publicar(EventoA())

    def test_sem_ao_falhar_o_erro_sobe_e_os_seguintes_nao_rodam(self):
        chamados = []

        def falha(evento):
            raise RuntimeError("falhei")

        barramento = BarramentoEmMemoria()
        barramento.inscrever(EventoA, falha)
        barramento.inscrever(EventoA, chamados.append)
        with pytest.raises(RuntimeError):
            barramento.publicar(EventoA())
        assert chamados == []

    def test_com_ao_falhar_os_seguintes_continuam(self):
        chamados = []

        def falha(evento):
            raise RuntimeError("falhei")

        barramento = BarramentoEmMemoria(ao_falhar=lambda e, m, erro: None)
        barramento.inscrever(EventoA, falha)
        barramento.inscrever(EventoA, chamados.append)
        evento = EventoA()
        barramento.publicar(evento)
        assert chamados == [evento]

    def test_ao_falhar_recebe_o_evento_o_manipulador_e_o_erro(self):
        falhas = []

        def falha(evento):
            raise RuntimeError("falhei")

        barramento = BarramentoEmMemoria(ao_falhar=lambda e, m, erro: falhas.append((e, m, erro)))
        barramento.inscrever(EventoA, falha)
        evento = EventoA()
        barramento.publicar(evento)
        assert falhas[0][0] is evento
        assert falhas[0][1] is falha
        assert str(falhas[0][2]) == "falhei"
