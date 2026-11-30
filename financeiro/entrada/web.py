import json
from http.server import BaseHTTPRequestHandler, HTTPServer

from financeiro.dominio.categoria import Categoria
from financeiro.dominio.lancamento import Lancamento
from financeiro.dominio.repositorio_lancamento import LancamentoNaoEncontradoError
from financeiro.entrada.menu import SALDO_INICIAL

PAGINA = """<!doctype html>
<html lang="pt-br">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Controle financeiro</title>
<style>
body { font-family: sans-serif; max-width: 760px; margin: 24px auto; padding: 0 16px; }
h1 { margin-bottom: 4px; }
#saldo { font-size: 1.6rem; font-weight: bold; margin: 8px 0 20px; }
form { display: grid; gap: 8px; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); margin-bottom: 8px; }
input, button { padding: 8px; font-size: 1rem; }
#erro { color: #b00020; min-height: 1.4em; }
table { border-collapse: collapse; width: 100%; margin: 8px 0 20px; }
th, td { text-align: left; border-bottom: 1px solid #ddd; padding: 6px; }
.negativo { color: #b00020; }
.positivo { color: #1b7a3a; }
</style>
</head>
<body>
<h1>Controle financeiro</h1>
<div id="saldo">Saldo: ...</div>

<h2>Registrar lancamento</h2>
<form id="formulario">
<input id="descricao" placeholder="Descricao" required>
<input id="valor" type="number" step="0.01" placeholder="Valor (negativo = gasto)" required>
<input id="data" type="date" required>
<input id="categoria" placeholder="Categoria" required>
<button type="submit">Registrar</button>
</form>
<div id="erro"></div>

<h2>Lancamentos</h2>
<table>
<thead><tr><th>#</th><th>Data</th><th>Descricao</th><th>Categoria</th><th>Valor</th></tr></thead>
<tbody id="lancamentos"></tbody>
</table>

<h2>Auditoria</h2>
<ul id="auditoria"></ul>

<script>
function celula(texto, classe) {
  var td = document.createElement("td");
  td.textContent = texto;
  if (classe) { td.className = classe; }
  return td;
}

function carregar() {
  fetch("/api/saldo").then(function (r) { return r.json(); }).then(function (d) {
    document.getElementById("saldo").textContent = "Saldo: R$ " + d.saldo.toFixed(2);
  });
  fetch("/api/lancamentos").then(function (r) { return r.json(); }).then(function (lista) {
    var corpo = document.getElementById("lancamentos");
    corpo.textContent = "";
    lista.forEach(function (l) {
      var tr = document.createElement("tr");
      tr.appendChild(celula(l.id));
      tr.appendChild(celula(l.data));
      tr.appendChild(celula(l.descricao));
      tr.appendChild(celula(l.categoria));
      tr.appendChild(celula("R$ " + l.valor.toFixed(2), l.valor < 0 ? "negativo" : "positivo"));
      corpo.appendChild(tr);
    });
  });
  fetch("/api/auditoria").then(function (r) { return r.json(); }).then(function (d) {
    var ul = document.getElementById("auditoria");
    ul.textContent = "";
    d.entradas.forEach(function (e) {
      var li = document.createElement("li");
      li.textContent = e;
      ul.appendChild(li);
    });
  });
}

document.getElementById("data").value = new Date().toISOString().slice(0, 10);

document.getElementById("formulario").addEventListener("submit", function (evento) {
  evento.preventDefault();
  var corpo = JSON.stringify({
    descricao: document.getElementById("descricao").value,
    valor: document.getElementById("valor").value,
    data: document.getElementById("data").value,
    categoria: document.getElementById("categoria").value
  });
  fetch("/api/lancamentos", { method: "POST", body: corpo }).then(function (r) {
    return r.json().then(function (d) { return { ok: r.ok, dados: d }; });
  }).then(function (resposta) {
    document.getElementById("erro").textContent = resposta.ok ? "" : "Erro: " + resposta.dados.erro;
    if (resposta.ok) { document.getElementById("formulario").reset(); document.getElementById("data").value = new Date().toISOString().slice(0, 10); }
    carregar();
  });
});

carregar();
</script>
</body>
</html>
"""


def _como_dicionario(lancamento):
    return {
        "id": lancamento.id,
        "descricao": lancamento.descricao,
        "valor": lancamento.valor,
        "data": lancamento.data,
        "categoria": lancamento.categoria.nome,
    }


def criar_servidor(sistema, host="127.0.0.1", porta=8000):
    conta = sistema.carregar_conta.executar("Corrente", SALDO_INICIAL)

    class Manipulador(BaseHTTPRequestHandler):

        def log_message(self, formato, *args):
            pass

        def _responder(self, status, conteudo, tipo):
            dados = conteudo.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", tipo)
            self.send_header("Content-Length", str(len(dados)))
            self.end_headers()
            self.wfile.write(dados)

        def _json(self, status, objeto):
            self._responder(status, json.dumps(objeto), "application/json; charset=utf-8")

        def do_GET(self):
            if self.path == "/":
                self._responder(200, PAGINA, "text/html; charset=utf-8")
            elif self.path == "/api/saldo":
                self._json(200, {"saldo": conta.saldo})
            elif self.path == "/api/lancamentos":
                lancamentos = sistema.listar_lancamentos.executar()
                self._json(200, [_como_dicionario(l) for l in lancamentos])
            elif self.path == "/api/auditoria":
                self._json(200, {"entradas": sistema.auditoria.entradas()})
            else:
                self._json(404, {"erro": "nao encontrado"})

        def do_POST(self):
            if self.path != "/api/lancamentos":
                self._json(404, {"erro": "nao encontrado"})
                return
            try:
                tamanho = int(self.headers.get("Content-Length", 0))
                dados = json.loads(self.rfile.read(tamanho) or b"{}")
                try:
                    valor = float(dados["valor"])
                except (TypeError, ValueError):
                    raise ValueError("digite um numero no valor") from None
                lancamento = Lancamento(
                    dados["descricao"], valor, dados["data"], Categoria(dados["categoria"])
                )
                sistema.registrar_lancamento.executar(conta, lancamento)
            except json.JSONDecodeError:
                self._json(400, {"erro": "corpo da requisicao invalido"})
            except KeyError as erro:
                self._json(400, {"erro": f"campo ausente: {erro}"})
            except TypeError:
                self._json(400, {"erro": "dados invalidos"})
            except (ValueError, LancamentoNaoEncontradoError) as erro:
                self._json(400, {"erro": str(erro)})
            else:
                self._json(201, {"lancamento": _como_dicionario(lancamento), "saldo": conta.saldo})

    return HTTPServer((host, porta), Manipulador)


def servir(sistema, host="127.0.0.1", porta=8000, saida=print):
    servidor = criar_servidor(sistema, host, porta)
    saida(f"Servidor em http://{host}:{porta} (Ctrl+C para parar)")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        saida("Servidor encerrado.")
    finally:
        servidor.server_close()
