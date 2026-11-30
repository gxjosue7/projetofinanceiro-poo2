import logging

import pytest
from financeiro.composicao import montar_sistema
from financeiro.dominio.banco import Banco
from financeiro.dominio.categoria import Categoria
from financeiro.dominio.eventos import LancamentoRegistrado
from financeiro.dominio.lancamento import Lancamento


def _arquivo(tmp_path):
    arquivo = tmp_path / "extrato.csv"
    arquivo.write_text(
        "descricao,valor,data,categoria\n"
        "Salario,3000.0,2026-08-01,Renda\n"
        "Mercado,-300.0,2026-08-05,Alimentacao\n",
        encoding="utf-8",
    )
    return arquivo


def _sistema(armazenamento="memoria", **opcoes):
    avisos = []
    sistema = montar_sistema(armazenamento, registrar=avisos.append, **opcoes)
    return sistema, avisos


@pytest.mark.parametrize("armazenamento", ["memoria", "sqlite"])
def test_sistema_montado_executa_o_fluxo_completo(tmp_path, armazenamento):
    banco = str(tmp_path / "financeiro.db")
    sistema, _ = _sistema(armazenamento, caminho_banco=banco)
    conta = sistema.carregar_conta.executar("Corrente", 1000.0)
    relatorio = tmp_path / "relatorio.csv"

    sistema.importar_extrato.executar(Banco.ALFA, _arquivo(tmp_path), conta)
    sistema.gerar_relatorio_mensal.executar("2026-08", relatorio)

    assert conta.saldo == 3700.0
    assert "Saldo final,2700.0" in relatorio.read_text(encoding="utf-8")


def test_relatorio_em_html(tmp_path):
    sistema, _ = _sistema(formato_relatorio="html")
    conta = sistema.carregar_conta.executar("Corrente", 1000.0)
    relatorio = tmp_path / "relatorio.html"

    sistema.importar_extrato.executar(Banco.ALFA, _arquivo(tmp_path), conta)
    sistema.gerar_relatorio_mensal.executar("2026-08", relatorio)

    assert "<li>Saldo final: 2700.0</li>" in relatorio.read_text(encoding="utf-8")


def test_dados_e_saldo_sobrevivem_a_um_novo_sistema_com_o_mesmo_banco(tmp_path):
    banco = str(tmp_path / "financeiro.db")
    primeiro, _ = _sistema("sqlite", caminho_banco=banco)
    conta = primeiro.carregar_conta.executar("Corrente", 1000.0)
    primeiro.importar_extrato.executar(Banco.ALFA, _arquivo(tmp_path), conta)

    segundo, _ = _sistema("sqlite", caminho_banco=banco)
    conta_nova = segundo.carregar_conta.executar("Corrente", 1000.0)

    assert len(segundo.listar_lancamentos.executar()) == 2
    assert conta_nova.saldo == 3700.0


def test_registrar_lancamento_deixa_trilha_de_auditoria():
    sistema, _ = _sistema()
    conta = sistema.carregar_conta.executar("Corrente", 1000.0)
    lancamento = Lancamento("Mercado", -200.0, "2026-08-01", Categoria("Alimentacao"))
    sistema.registrar_lancamento.executar(conta, lancamento)
    assert sistema.auditoria.entradas() == [
        f"LancamentoRegistrado: lancamento {lancamento.id}, Mercado, R$ -200.00"
    ]


def test_gasto_alto_dispara_alerta_sem_o_caso_de_uso_conhecer_o_alerta():
    sistema, avisos = _sistema()
    conta = sistema.carregar_conta.executar("Corrente", 5000.0)
    sistema.registrar_lancamento.executar(
        conta, Lancamento("Aluguel", -1500.0, "2026-08-01", Categoria("Moradia"))
    )
    assert len(avisos) == 1
    assert "ALERTA" in avisos[0]


def test_nova_reacao_entra_sem_tocar_nos_casos_de_uso():
    sistema, _ = _sistema()
    reacoes = []
    sistema.barramento.inscrever(LancamentoRegistrado, lambda evento: reacoes.append("meta verificada"))
    conta = sistema.carregar_conta.executar("Corrente", 1000.0)
    sistema.registrar_lancamento.executar(
        conta, Lancamento("Mercado", -50.0, "2026-08-01", Categoria("Alimentacao"))
    )
    assert reacoes == ["meta verificada"]


@pytest.mark.parametrize("armazenamento", ["memoria", "sqlite"])
def test_reacao_que_falha_nao_desfaz_o_lancamento_e_fica_registrada(armazenamento):
    sistema, avisos = _sistema(armazenamento)

    def reacao_que_falha(evento):
        raise RuntimeError("falhei")

    sistema.barramento.inscrever(LancamentoRegistrado, reacao_que_falha)
    conta = sistema.carregar_conta.executar("Corrente", 1000.0)
    sistema.registrar_lancamento.executar(
        conta, Lancamento("Mercado", -50.0, "2026-08-01", Categoria("Alimentacao"))
    )

    assert conta.saldo == 950.0
    assert len(sistema.listar_lancamentos.executar()) == 1
    falhas = [e for e in sistema.auditoria.entradas() if e.startswith("FALHA")]
    assert len(falhas) == 1
    assert "reacao_que_falha" in falhas[0]
    assert any(a.startswith("FALHA") for a in avisos)


def test_importacao_passa_pelos_decoradores_do_bonus(caplog, tmp_path):
    sistema, _ = _sistema()
    conta = sistema.carregar_conta.executar("Corrente", 1000.0)
    with caplog.at_level(logging.INFO, logger="financeiro.execucao"):
        sistema.importar_extrato.executar(Banco.ALFA, _arquivo(tmp_path), conta)
    mensagens = [r.getMessage() for r in caplog.records]
    assert "ImportarExtrato: inicio" in mensagens
    assert "ImportarExtrato: fim" in mensagens
    assert any(m.startswith("ImportarExtrato: ") and m.endswith("s") for m in mensagens)


def test_armazenamento_desconhecido_lanca_erro():
    with pytest.raises(ValueError):
        montar_sistema(armazenamento="nuvem")


def test_formato_de_relatorio_desconhecido_lanca_erro():
    with pytest.raises(ValueError):
        montar_sistema(formato_relatorio="pdf")
