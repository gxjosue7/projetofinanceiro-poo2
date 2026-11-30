from financeiro.dominio.categoria import Categoria
from financeiro.dominio.eventos import LancamentoRegistrado
from financeiro.dominio.lancamento import Lancamento


def _registrar(sistema, conta, descricao, valor, data, categoria, saida):
    lancamento = Lancamento(descricao, valor, data, Categoria(categoria))
    sistema.registrar_lancamento.executar(conta, lancamento)
    saida(f"Registrado: {descricao} R$ {valor:.2f}. Saldo: R$ {conta.saldo:.2f}")


def _mostrar_lancamentos(sistema, saida):
    saida("Lancamentos guardados:")
    for lancamento in sistema.listar_lancamentos.executar():
        saida(
            f"  {lancamento.id}. {lancamento.data} {lancamento.descricao} "
            f"R$ {lancamento.valor:.2f} ({lancamento.categoria.nome})"
        )


def _mostrar_auditoria(sistema, saida):
    saida("Auditoria:")
    for entrada in sistema.auditoria.entradas():
        saida(f"  {entrada}")


def cenario_mes(sistema, saida=print):
    saida("== Cenario 1: um mes de lancamentos ==")
    conta = sistema.carregar_conta.executar("Corrente", 1000.0)
    saida(f"Saldo inicial: R$ {conta.saldo:.2f}")
    _registrar(sistema, conta, "Salario", 3000.0, "2026-08-01", "Renda", saida)
    _registrar(sistema, conta, "Aluguel", -1200.0, "2026-08-05", "Moradia", saida)
    _registrar(sistema, conta, "Mercado", -300.0, "2026-08-08", "Alimentacao", saida)
    _registrar(sistema, conta, "Cinema", -80.0, "2026-08-15", "Lazer", saida)
    _mostrar_lancamentos(sistema, saida)
    _mostrar_auditoria(sistema, saida)


def _manipulador_que_falha(evento):
    raise RuntimeError("falhei de proposito")


def cenario_falha(sistema, saida=print):
    saida("== Cenario 2: uma reacao que falha ==")
    sistema.barramento.inscrever(LancamentoRegistrado, _manipulador_que_falha)
    conta = sistema.carregar_conta.executar("Corrente", 1000.0)
    _registrar(sistema, conta, "Mercado", -300.0, "2026-08-08", "Alimentacao", saida)
    saida("O lancamento foi registrado mesmo com a reacao falhando.")
    _mostrar_lancamentos(sistema, saida)
    _mostrar_auditoria(sistema, saida)


CENARIOS = {"mes": cenario_mes, "falha": cenario_falha}
