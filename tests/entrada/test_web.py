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
