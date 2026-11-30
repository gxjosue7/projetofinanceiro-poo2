from financeiro.composicao import montar_sistema
from financeiro.entrada.cenario import cenario_falha, cenario_mes


def _rodar(cenario, armazenamento):
    linhas = []
    sistema = montar_sistema(armazenamento, registrar=lambda mensagem: None)
    cenario(sistema, linhas.append)
    return linhas


class TestCenarios:

    def test_cenario_mes_mostra_o_saldo_final_e_o_alerta(self):
        linhas = _rodar(cenario_mes, "memoria")
        assert "Saldo inicial: R$ 1000.00" in linhas
        assert "Registrado: Cinema R$ -80.00. Saldo: R$ 2420.00" in linhas
        assert any(l.strip().startswith("ALERTA: gasto de R$ 1200.00") for l in linhas)

    def test_cenario_falha_registra_o_lancamento_e_a_falha(self):
        linhas = _rodar(cenario_falha, "sqlite")
        assert "O lancamento foi registrado mesmo com a reacao falhando." in linhas
        assert any("FALHA: _manipulador_que_falha" in l for l in linhas)
        assert any("1. 2026-08-08 Mercado" in l for l in linhas)
