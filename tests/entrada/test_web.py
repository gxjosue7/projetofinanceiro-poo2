import json
import threading
import urllib.error
import urllib.request

import pytest
from financeiro.composicao import montar_sistema
from financeiro.entrada.web import criar_servidor


@pytest.fixture
def url():
    sistema = montar_sistema("memoria", registrar=lambda mensagem: None)
    servidor = criar_servidor(sistema, "127.0.0.1", 0)
    thread = threading.Thread(target=servidor.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{servidor.server_address[1]}"
    servidor.shutdown()
    servidor.server_close()


def _get(url):
    with urllib.request.urlopen(url) as resposta:
        return resposta.status, resposta.read().decode("utf-8")


def _post(url, corpo):
    dados = corpo if isinstance(corpo, bytes) else json.dumps(corpo).encode("utf-8")
    pedido = urllib.request.Request(url, data=dados, method="POST")
    try:
        with urllib.request.urlopen(pedido) as resposta:
            return resposta.status, json.loads(resposta.read())
    except urllib.error.HTTPError as erro:
        return erro.code, json.loads(erro.read())


def _lancamento(**mudancas):
    base = {"descricao": "Mercado", "valor": "-200", "data": "2026-08-01", "categoria": "Alimentacao"}
    base.update(mudancas)
    return base


class TestWeb:

    def test_pagina_inicial(self, url):
        status, corpo = _get(url + "/")
        assert status == 200
        assert "Controle financeiro" in corpo

    def test_saldo_inicial(self, url):
        _, corpo = _get(url + "/api/saldo")
        assert json.loads(corpo) == {"saldo": 1000.0}

    def test_registrar_lancamento_altera_o_saldo_e_aparece_na_lista(self, url):
        status, resposta = _post(url + "/api/lancamentos", _lancamento())
        assert status == 201
        assert resposta["saldo"] == 800.0
        _, corpo = _get(url + "/api/lancamentos")
        lista = json.loads(corpo)
        assert len(lista) == 1
        assert lista[0]["descricao"] == "Mercado"
        assert lista[0]["valor"] == -200.0

    def test_registrar_deixa_trilha_de_auditoria(self, url):
        _post(url + "/api/lancamentos", _lancamento())
        _, corpo = _get(url + "/api/auditoria")
        assert any("LancamentoRegistrado" in e for e in json.loads(corpo)["entradas"])

    def test_valor_zero_vira_erro_400(self, url):
        status, resposta = _post(url + "/api/lancamentos", _lancamento(valor="0"))
        assert status == 400
        assert "zero" in resposta["erro"]

    def test_valor_nao_numerico_vira_erro_400(self, url):
        status, resposta = _post(url + "/api/lancamentos", _lancamento(valor="abc"))
        assert status == 400
        assert resposta["erro"] == "digite um numero no valor"

    def test_saldo_insuficiente_vira_erro_400(self, url):
        status, resposta = _post(url + "/api/lancamentos", _lancamento(valor="-5000"))
        assert status == 400
        assert resposta["erro"] == "Saldo insuficiente"

    def test_campo_ausente_vira_erro_400(self, url):
        status, resposta = _post(url + "/api/lancamentos", {"descricao": "Mercado"})
        assert status == 400
        assert "campo ausente" in resposta["erro"]

    def test_corpo_invalido_vira_erro_400(self, url):
        status, resposta = _post(url + "/api/lancamentos", b"isto nao e json")
        assert status == 400
        assert resposta["erro"] == "corpo da requisicao invalido"

    def test_caminho_desconhecido_devolve_404(self, url):
        with pytest.raises(urllib.error.HTTPError) as erro:
            _get(url + "/nao-existe")
        assert erro.value.code == 404


class TestWebImportacaoERelatorio:

    def _extrato(self):
        return (
            "descricao,valor,data,categoria\n"
            "Salario,3000.0,2026-08-01,Renda\n"
            "Mercado,-300.0,2026-08-05,Alimentacao\n"
        )

    def test_pagina_tem_os_blocos_principais(self, url):
        _, corpo = _get(url + "/")
        assert "Importar extrato" in corpo
        assert "Gastos por categoria" in corpo
        assert "Auditoria" in corpo

    def test_importar_extrato_csv(self, url):
        status, resposta = _post(
            url + "/api/importar",
            {"banco": "alfa", "arquivo": "extrato.csv", "conteudo": self._extrato()},
        )
        assert status == 201
        assert resposta["importados"] == 2
        assert resposta["saldo"] == 3700.0
        _, corpo = _get(url + "/api/lancamentos")
        assert len(json.loads(corpo)) == 2

    def test_importar_com_banco_beta_inverte_o_sinal(self, url):
        conteudo = "descricao,valor,data,categoria\nMercado,300.0,2026-08-05,Alimentacao\n"
        status, resposta = _post(
            url + "/api/importar", {"banco": "beta", "arquivo": "fatura.csv", "conteudo": conteudo}
        )
        assert status == 201
        assert resposta["saldo"] == 700.0

    def test_banco_desconhecido_vira_erro_400(self, url):
        status, resposta = _post(
            url + "/api/importar", {"banco": "gama", "arquivo": "x.csv", "conteudo": self._extrato()}
        )
        assert status == 400
        assert resposta["erro"] == "banco desconhecido (use alfa ou beta)"

    def test_formato_de_arquivo_nao_suportado_vira_erro_400(self, url):
        status, resposta = _post(
            url + "/api/importar", {"banco": "alfa", "arquivo": "x.pdf", "conteudo": "abc"}
        )
        assert status == 400
        assert "nao suportado" in resposta["erro"]

    def test_coluna_ausente_no_arquivo_vira_erro_400(self, url):
        status, resposta = _post(
            url + "/api/importar",
            {"banco": "alfa", "arquivo": "x.csv", "conteudo": "descricao,valor\nMercado,-10\n"},
        )
        assert status == 400
        assert "coluna ausente" in resposta["erro"]

    def test_json_invalido_vira_erro_400(self, url):
        status, resposta = _post(
            url + "/api/importar", {"banco": "alfa", "arquivo": "x.json", "conteudo": "{quebrado"}
        )
        assert status == 400
        assert resposta["erro"] == "arquivo JSON invalido"

    def test_importar_sem_campos_vira_erro_400(self, url):
        status, resposta = _post(url + "/api/importar", {"banco": "alfa"})
        assert status == 400
        assert "campo ausente" in resposta["erro"]

    def test_relatorio_do_periodo(self, url):
        _post(url + "/api/importar", {"banco": "alfa", "arquivo": "e.csv", "conteudo": self._extrato()})
        _, corpo = _get(url + "/api/relatorio?periodo=2026-08")
        dados = json.loads(corpo)
        assert dados["periodo"] == "2026-08"
        assert "Saldo final,2700.0" in dados["conteudo"]
        assert dados["saldo_final"] == 2700.0

    def test_relatorio_sem_periodo_vira_erro_400(self, url):
        with pytest.raises(urllib.error.HTTPError) as erro:
            _get(url + "/api/relatorio")
        assert erro.value.code == 400
