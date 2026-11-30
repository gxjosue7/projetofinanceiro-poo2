import json
import tempfile
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from financeiro.dominio.banco import Banco
from financeiro.dominio.categoria import Categoria
from financeiro.dominio.lancamento import Lancamento
from financeiro.dominio.repositorio_lancamento import LancamentoNaoEncontradoError
from financeiro.entrada.menu import SALDO_INICIAL

PAGINA = r"""<!doctype html>
<html lang="pt-br">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Controle financeiro</title>
<style>
:root {
  --fundo: #f3f5fb; --cartao: #ffffff; --texto: #1e2433; --suave: #6b7488; --linha: #e6e9f2;
  --primaria: #4f46e5; --primaria-escura: #4338ca; --verde: #16a34a; --vermelho: #dc2626; --ambar: #d97706;
  --verde-claro: #e7f7ec; --vermelho-claro: #fdeaea; --ambar-claro: #fff4e0; --primaria-clara: #eceafd;
  --sombra: 0 1px 3px rgba(20, 30, 60, .08), 0 6px 18px rgba(20, 30, 60, .06);
}
@media (prefers-color-scheme: dark) {
  :root {
    --fundo: #0f131c; --cartao: #181e2b; --texto: #e8ebf4; --suave: #98a1b8; --linha: #262e40;
    --primaria: #818cf8; --primaria-escura: #6366f1; --verde: #4ade80; --vermelho: #f87171; --ambar: #fbbf24;
    --verde-claro: #12301f; --vermelho-claro: #3a1a1c; --ambar-claro: #3a2c0e; --primaria-clara: #232a52;
    --sombra: 0 1px 3px rgba(0, 0, 0, .4);
  }
}
* { box-sizing: border-box; }
body { margin: 0; background: var(--fundo); color: var(--texto); font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; line-height: 1.5; }
header { background: linear-gradient(135deg, #4f46e5, #7c3aed); color: #fff; padding: 28px 16px 64px; }
.topo { max-width: 1080px; margin: 0 auto; }
header h1 { margin: 0; font-size: 1.7rem; }
header p { margin: 4px 0 0; opacity: .85; }
main { max-width: 1080px; margin: -44px auto 40px; padding: 0 16px; }
.cartoes { display: grid; gap: 14px; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); margin-bottom: 18px; }
.cartao { background: var(--cartao); border-radius: 14px; box-shadow: var(--sombra); padding: 16px 18px; }
.cartao h2 { margin: 0 0 12px; font-size: 1.02rem; }
.indicador small { display: block; color: var(--suave); font-size: .8rem; text-transform: uppercase; letter-spacing: .05em; }
.indicador strong { display: block; font-size: 1.55rem; margin-top: 4px; }
.indicador.saldo { border-top: 4px solid var(--primaria); }
.indicador.entradas { border-top: 4px solid var(--verde); }
.indicador.saidas { border-top: 4px solid var(--vermelho); }
.indicador.quantidade { border-top: 4px solid var(--ambar); }
.positivo { color: var(--verde); }
.negativo { color: var(--vermelho); }
.grade { display: grid; gap: 18px; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); margin-bottom: 18px; }
label { display: block; font-size: .82rem; color: var(--suave); margin: 10px 0 4px; }
input, select, button { font: inherit; }
input, select { width: 100%; padding: 9px 11px; border: 1px solid var(--linha); border-radius: 9px; background: var(--fundo); color: var(--texto); }
input:focus, select:focus { outline: 2px solid var(--primaria); border-color: transparent; }
.dupla { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
button { margin-top: 14px; padding: 10px 16px; border: 0; border-radius: 9px; background: var(--primaria); color: #fff; font-weight: 600; cursor: pointer; }
button:hover { background: var(--primaria-escura); }
button.secundario { background: var(--primaria-clara); color: var(--primaria); }
.tabela-area { overflow-x: auto; }
table { border-collapse: collapse; width: 100%; font-size: .93rem; }
th { text-align: left; color: var(--suave); font-size: .76rem; text-transform: uppercase; letter-spacing: .05em; padding: 8px 10px; border-bottom: 2px solid var(--linha); }
td { padding: 10px; border-bottom: 1px solid var(--linha); }
td.valor { font-weight: 600; white-space: nowrap; }
.etiqueta { display: inline-block; background: var(--primaria-clara); color: var(--primaria); border-radius: 999px; padding: 2px 10px; font-size: .78rem; }
.vazio { color: var(--suave); padding: 14px 4px; }
.barra-linha { margin: 10px 0; }
.barra-rotulo { display: flex; justify-content: space-between; font-size: .85rem; margin-bottom: 4px; }
.barra-fundo { background: var(--linha); border-radius: 999px; height: 10px; overflow: hidden; }
.barra-preenchida { background: linear-gradient(90deg, #f87171, #dc2626); height: 100%; border-radius: 999px; }
ul.auditoria { list-style: none; margin: 0; padding: 0; max-height: 320px; overflow-y: auto; }
ul.auditoria li { border-left: 4px solid var(--linha); padding: 7px 10px; margin: 6px 0; font-size: .86rem; border-radius: 0 8px 8px 0; background: var(--fundo); word-break: break-word; }
ul.auditoria li.alerta { border-color: var(--ambar); background: var(--ambar-claro); }
ul.auditoria li.falha { border-color: var(--vermelho); background: var(--vermelho-claro); }
pre { background: var(--fundo); border: 1px solid var(--linha); border-radius: 9px; padding: 12px; overflow-x: auto; font-size: .85rem; max-height: 260px; margin: 12px 0 0; }
#aviso { position: fixed; right: 16px; bottom: 16px; max-width: 340px; padding: 12px 16px; border-radius: 10px; color: #fff; box-shadow: var(--sombra); display: none; z-index: 10; }
#aviso.ok { background: var(--verde); }
#aviso.erro { background: var(--vermelho); }
</style>
</head>
<body>
<header><div class="topo">
<h1>Controle financeiro</h1>
<p>Saldo, lancamentos, importacao de extratos e relatorios</p>
</div></header>

<main>
<section class="cartoes">
<div class="cartao indicador saldo"><small>Saldo atual</small><strong id="saldo">-</strong></div>
<div class="cartao indicador entradas"><small>Entradas</small><strong id="entradas" class="positivo">-</strong></div>
<div class="cartao indicador saidas"><small>Saidas</small><strong id="saidas" class="negativo">-</strong></div>
<div class="cartao indicador quantidade"><small>Lancamentos</small><strong id="quantidade">-</strong></div>
</section>

<section class="grade">
<div class="cartao">
<h2>Novo lancamento</h2>
<form id="formulario">
<label for="descricao">Descricao</label>
<input id="descricao" placeholder="Ex.: Mercado" required>
<div class="dupla">
<div><label for="valor">Valor (negativo = gasto)</label><input id="valor" type="number" step="0.01" placeholder="-150.00" required></div>
<div><label for="data">Data</label><input id="data" type="date" required></div>
</div>
<label for="categoria">Categoria</label>
<input id="categoria" placeholder="Ex.: Alimentacao" required>
<button type="submit">Registrar</button>
</form>
</div>

<div class="cartao">
<h2>Importar extrato</h2>
<label for="banco">Banco de origem</label>
<select id="banco">
<option value="alfa">Banco Alfa (valores com sinal)</option>
<option value="beta">Banco Beta (saidas positivas)</option>
</select>
<label for="arquivo">Arquivo (.csv ou .json)</label>
<input id="arquivo" type="file" accept=".csv,.json">
<button id="importar" type="button">Importar</button>
</div>

<div class="cartao">
<h2>Gastos por categoria</h2>
<div id="categorias"></div>
</div>
</section>

<section class="cartao" style="margin-bottom:18px">
<h2>Lancamentos</h2>
<div class="tabela-area">
<table>
<thead><tr><th>#</th><th>Data</th><th>Descricao</th><th>Categoria</th><th>Valor</th></tr></thead>
<tbody id="lancamentos"></tbody>
</table>
</div>
<div id="semlancamentos" class="vazio" style="display:none">Nenhum lancamento ainda. Registre o primeiro acima.</div>
</section>

<section class="grade">
<div class="cartao">
<h2>Auditoria</h2>
<ul id="auditoria" class="auditoria"></ul>
</div>
<div class="cartao">
<h2>Relatorio do periodo</h2>
<label for="periodo">Periodo (AAAA-MM)</label>
<input id="periodo" placeholder="2026-08">
<button id="gerar" type="button" class="secundario">Gerar relatorio</button>
<pre id="relatorio">Escolha um periodo e clique em Gerar relatorio.</pre>
</div>
</section>
</main>
<div id="aviso" role="status"></div>

<script>
var moeda = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });
var temporizador = null;

function avisar(texto, tipo) {
  var caixa = document.getElementById("aviso");
  caixa.textContent = texto;
  caixa.className = tipo;
  caixa.style.display = "block";
  clearTimeout(temporizador);
  temporizador = setTimeout(function () { caixa.style.display = "none"; }, 4500);
}

function chamar(url, opcoes) {
  return fetch(url, opcoes).then(function (r) {
    return r.json().then(function (dados) { return { ok: r.ok, dados: dados }; });
  });
}

function celula(texto, classe) {
  var td = document.createElement("td");
  td.textContent = texto;
  if (classe) { td.className = classe; }
  return td;
}

function desenharCategorias(lista) {
  var area = document.getElementById("categorias");
  area.textContent = "";
  var totais = {};
  lista.forEach(function (l) {
    if (l.valor < 0) { totais[l.categoria] = (totais[l.categoria] || 0) + (-l.valor); }
  });
  var nomes = Object.keys(totais).sort(function (a, b) { return totais[b] - totais[a]; });
  if (nomes.length === 0) {
    var vazio = document.createElement("div");
    vazio.className = "vazio";
    vazio.textContent = "Sem gastos registrados.";
    area.appendChild(vazio);
    return;
  }
  var maior = totais[nomes[0]];
  nomes.forEach(function (nome) {
    var linha = document.createElement("div");
    linha.className = "barra-linha";
    var rotulo = document.createElement("div");
    rotulo.className = "barra-rotulo";
    var esquerda = document.createElement("span");
    esquerda.textContent = nome;
    var direita = document.createElement("strong");
    direita.textContent = moeda.format(totais[nome]);
    rotulo.appendChild(esquerda);
    rotulo.appendChild(direita);
    var fundo = document.createElement("div");
    fundo.className = "barra-fundo";
    var cheio = document.createElement("div");
    cheio.className = "barra-preenchida";
    cheio.style.width = (100 * totais[nome] / maior) + "%";
    fundo.appendChild(cheio);
    linha.appendChild(rotulo);
    linha.appendChild(fundo);
    area.appendChild(linha);
  });
}

function desenharLancamentos(lista) {
  var corpo = document.getElementById("lancamentos");
  corpo.textContent = "";
  document.getElementById("semlancamentos").style.display = lista.length === 0 ? "block" : "none";
  lista.slice().reverse().forEach(function (l) {
    var tr = document.createElement("tr");
    tr.appendChild(celula(l.id));
    tr.appendChild(celula(l.data));
    tr.appendChild(celula(l.descricao));
    var tdCategoria = document.createElement("td");
    var etiqueta = document.createElement("span");
    etiqueta.className = "etiqueta";
    etiqueta.textContent = l.categoria;
    tdCategoria.appendChild(etiqueta);
    tr.appendChild(tdCategoria);
    tr.appendChild(celula(moeda.format(l.valor), "valor " + (l.valor < 0 ? "negativo" : "positivo")));
    corpo.appendChild(tr);
  });
}

function desenharAuditoria(entradas) {
  var ul = document.getElementById("auditoria");
  ul.textContent = "";
  if (entradas.length === 0) {
    var vazio = document.createElement("li");
    vazio.textContent = "Nenhuma entrada ainda.";
    ul.appendChild(vazio);
  }
  entradas.slice().reverse().forEach(function (e) {
    var li = document.createElement("li");
    if (e.indexOf("ALERTA") === 0) { li.className = "alerta"; }
    if (e.indexOf("FALHA") === 0) { li.className = "falha"; }
    li.textContent = e;
    ul.appendChild(li);
  });
}

function carregar() {
  chamar("/api/saldo").then(function (r) {
    var saldo = document.getElementById("saldo");
    saldo.textContent = moeda.format(r.dados.saldo);
    saldo.className = r.dados.saldo < 0 ? "negativo" : "";
  });
  chamar("/api/lancamentos").then(function (r) {
    var lista = r.dados;
    var entradas = 0;
    var saidas = 0;
    lista.forEach(function (l) { if (l.valor >= 0) { entradas += l.valor; } else { saidas += -l.valor; } });
    document.getElementById("entradas").textContent = moeda.format(entradas);
    document.getElementById("saidas").textContent = moeda.format(saidas);
    document.getElementById("quantidade").textContent = lista.length;
    desenharLancamentos(lista);
    desenharCategorias(lista);
  });
  chamar("/api/auditoria").then(function (r) { desenharAuditoria(r.dados.entradas); });
}

function hoje() { return new Date().toISOString().slice(0, 10); }

document.getElementById("data").value = hoje();
document.getElementById("periodo").value = hoje().slice(0, 7);

document.getElementById("formulario").addEventListener("submit", function (evento) {
  evento.preventDefault();
  var corpo = JSON.stringify({
    descricao: document.getElementById("descricao").value,
    valor: document.getElementById("valor").value,
    data: document.getElementById("data").value,
    categoria: document.getElementById("categoria").value
  });
  chamar("/api/lancamentos", { method: "POST", body: corpo }).then(function (r) {
    if (r.ok) {
      avisar("Lancamento registrado.", "ok");
      document.getElementById("formulario").reset();
      document.getElementById("data").value = hoje();
    } else {
      avisar("Erro: " + r.dados.erro, "erro");
    }
    carregar();
  });
});

document.getElementById("importar").addEventListener("click", function () {
  var arquivo = document.getElementById("arquivo").files[0];
  if (!arquivo) { avisar("Escolha um arquivo .csv ou .json.", "erro"); return; }
  var leitor = new FileReader();
  leitor.onload = function () {
    var corpo = JSON.stringify({
      banco: document.getElementById("banco").value,
      arquivo: arquivo.name,
      conteudo: leitor.result
    });
    chamar("/api/importar", { method: "POST", body: corpo }).then(function (r) {
      if (r.ok) {
        avisar(r.dados.importados + " lancamento(s) importado(s).", "ok");
        document.getElementById("arquivo").value = "";
      } else {
        avisar("Erro: " + r.dados.erro, "erro");
      }
      carregar();
    });
  };
  leitor.readAsText(arquivo);
});

document.getElementById("gerar").addEventListener("click", function () {
  var periodo = document.getElementById("periodo").value;
  chamar("/api/relatorio?periodo=" + encodeURIComponent(periodo)).then(function (r) {
    if (r.ok) {
      document.getElementById("relatorio").textContent = r.dados.conteudo;
    } else {
      avisar("Erro: " + r.dados.erro, "erro");
    }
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

        def _ler_json(self):
            tamanho = int(self.headers.get("Content-Length", 0))
            return json.loads(self.rfile.read(tamanho) or b"{}")

        def do_GET(self):
            endereco = urlparse(self.path)
            if endereco.path == "/":
                self._responder(200, PAGINA, "text/html; charset=utf-8")
            elif endereco.path == "/api/saldo":
                self._json(200, {"saldo": conta.saldo})
            elif endereco.path == "/api/lancamentos":
                lancamentos = sistema.listar_lancamentos.executar()
                self._json(200, [_como_dicionario(l) for l in lancamentos])
            elif endereco.path == "/api/auditoria":
                self._json(200, {"entradas": sistema.auditoria.entradas()})
            elif endereco.path == "/api/relatorio":
                self._relatorio(parse_qs(endereco.query))
            else:
                self._json(404, {"erro": "nao encontrado"})

        def _relatorio(self, consulta):
            periodo = consulta.get("periodo", [""])[0].strip()
            if not periodo:
                self._json(400, {"erro": "informe o periodo (AAAA-MM)"})
                return
            with tempfile.TemporaryDirectory() as pasta:
                caminho = Path(pasta) / "relatorio.txt"
                extrato = sistema.gerar_relatorio_mensal.executar(periodo, caminho)
                conteudo = caminho.read_text(encoding="utf-8")
            self._json(200, {"periodo": periodo, "conteudo": conteudo, "saldo_final": extrato.saldo_final()})

        def do_POST(self):
            acoes = {"/api/lancamentos": self._registrar, "/api/importar": self._importar}
            acao = acoes.get(urlparse(self.path).path)
            if acao is None:
                self._json(404, {"erro": "nao encontrado"})
                return
            try:
                resultado = acao(self._ler_json())
            except json.JSONDecodeError:
                self._json(400, {"erro": "corpo da requisicao invalido"})
            except KeyError as erro:
                self._json(400, {"erro": f"campo ausente: {erro}"})
            except TypeError:
                self._json(400, {"erro": "dados invalidos"})
            except (ValueError, LancamentoNaoEncontradoError) as erro:
                self._json(400, {"erro": str(erro)})
            else:
                self._json(201, resultado)

        def _registrar(self, dados):
            try:
                valor = float(dados["valor"])
            except (TypeError, ValueError):
                raise ValueError("digite um numero no valor") from None
            lancamento = Lancamento(
                dados["descricao"], valor, dados["data"], Categoria(dados["categoria"])
            )
            sistema.registrar_lancamento.executar(conta, lancamento)
            return {"lancamento": _como_dicionario(lancamento), "saldo": conta.saldo}

        def _importar(self, dados):
            try:
                banco = Banco(str(dados["banco"]).strip().lower())
            except ValueError:
                raise ValueError("banco desconhecido (use alfa ou beta)") from None
            nome = Path(str(dados["arquivo"])).name
            if not nome:
                raise ValueError("informe o arquivo")
            conteudo = dados["conteudo"]
            if not isinstance(conteudo, str):
                raise TypeError("conteudo invalido")
            with tempfile.TemporaryDirectory() as pasta:
                caminho = Path(pasta) / nome
                caminho.write_text(conteudo, encoding="utf-8")
                try:
                    lancamentos = sistema.importar_extrato.executar(banco, str(caminho), conta)
                except KeyError as erro:
                    raise ValueError(f"coluna ausente no arquivo: {erro}") from None
                except json.JSONDecodeError:
                    raise ValueError("arquivo JSON invalido") from None
            return {"importados": len(lancamentos), "saldo": conta.saldo}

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
