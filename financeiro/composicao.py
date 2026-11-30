import logging
import sqlite3
import time
from dataclasses import dataclass

from financeiro.aplicacao.carregar_conta import CarregarConta
from financeiro.aplicacao.decoradores import ComLog, ComTempo
from financeiro.aplicacao.gerar_relatorio_mensal import GerarRelatorioMensal
from financeiro.aplicacao.importar_extrato import ImportarExtrato
from financeiro.aplicacao.listar_lancamentos import ListarLancamentos
from financeiro.aplicacao.manipuladores.alertar_gasto_alto import AlertarGastoAlto
from financeiro.aplicacao.manipuladores.registrar_auditoria import RegistrarAuditoria
from financeiro.aplicacao.registrar_lancamento import RegistrarLancamento
from financeiro.dominio.eventos import LancamentoRegistrado
from financeiro.infraestrutura.barramento_em_memoria import BarramentoEmMemoria
from financeiro.infraestrutura.criador_importador import CriadorImportador
from financeiro.infraestrutura.criador_leitor import CriadorLeitor
from financeiro.infraestrutura.esquema_sqlite import criar_esquema
from financeiro.infraestrutura.exportador_relatorio import ExportadorCsv, ExportadorHtml
from financeiro.infraestrutura.registro_auditoria_em_memoria import RegistroAuditoriaEmMemoria
from financeiro.infraestrutura.repositorio_lancamento_memoria import RepositorioLancamentoMemoria
from financeiro.infraestrutura.repositorio_lancamento_sqlite import RepositorioLancamentoSQLite

LIMITE_GASTO_ALTO = 1000.0


@dataclass
class Sistema:
    registrar_lancamento: object
    importar_extrato: object
    gerar_relatorio_mensal: object
    listar_lancamentos: object
    carregar_conta: object
    barramento: object
    auditoria: object


def _nome_de(manipulador):
    return getattr(manipulador, "__name__", type(manipulador).__name__)


def montar_sistema(
    armazenamento="sqlite",
    caminho_banco=":memory:",
    formato_relatorio="csv",
    registrar=None,
):
    if registrar is None:
        registrar = logging.getLogger("financeiro").warning

    if armazenamento == "memoria":
        repositorio_lancamento = RepositorioLancamentoMemoria()
    elif armazenamento == "sqlite":
        conexao = sqlite3.connect(caminho_banco)
        criar_esquema(conexao)
        repositorio_lancamento = RepositorioLancamentoSQLite(conexao)
    else:
        raise ValueError(f"Armazenamento desconhecido: {armazenamento}")

    if formato_relatorio == "csv":
        exportador = ExportadorCsv()
    elif formato_relatorio == "html":
        exportador = ExportadorHtml()
    else:
        raise ValueError(f"Formato de relatorio desconhecido: {formato_relatorio}")

    auditoria = RegistroAuditoriaEmMemoria()

    def avisar(mensagem):
        auditoria.registrar(mensagem)
        registrar(mensagem)

    def registrar_falha(evento, manipulador, erro):
        avisar(
            f"FALHA: {_nome_de(manipulador)} nao tratou {type(evento).__name__} "
            f"({type(erro).__name__}: {erro})"
        )

    barramento = BarramentoEmMemoria(ao_falhar=registrar_falha)
    barramento.inscrever(LancamentoRegistrado, RegistrarAuditoria(auditoria))
    barramento.inscrever(LancamentoRegistrado, AlertarGastoAlto(LIMITE_GASTO_ALTO, avisar))

    registrar_lancamento = RegistrarLancamento(repositorio_lancamento, barramento)
    registrar_execucao = logging.getLogger("financeiro.execucao").info
    importar_extrato = ComTempo(
        ComLog(
            ImportarExtrato(CriadorImportador(CriadorLeitor()), registrar_lancamento),
            registrar_execucao,
            "ImportarExtrato",
        ),
        registrar_execucao,
        "ImportarExtrato",
        time.perf_counter,
    )

    return Sistema(
        registrar_lancamento=registrar_lancamento,
        importar_extrato=importar_extrato,
        gerar_relatorio_mensal=GerarRelatorioMensal(repositorio_lancamento, exportador),
        listar_lancamentos=ListarLancamentos(repositorio_lancamento),
        carregar_conta=CarregarConta(repositorio_lancamento),
        barramento=barramento,
        auditoria=auditoria,
    )
