from financeiro.dominio.banco import Banco
from financeiro.dominio.categoria import Categoria
from financeiro.dominio.lancamento import Lancamento
from financeiro.dominio.repositorio_lancamento import LancamentoNaoEncontradoError

SALDO_INICIAL = 1000.0

OPCOES = """
1. Ver saldo
2. Listar lancamentos
3. Registrar lancamento
4. Importar extrato
5. Gerar relatorio
6. Ver auditoria
0. Sair"""


class Menu:

    def __init__(self, sistema, entrada=input, saida=print):
        self._sistema = sistema
        self._entrada = entrada
        self._saida = saida
        self._conta = sistema.carregar_conta.executar("Corrente", SALDO_INICIAL)
        self._acoes = {
            "1": self._ver_saldo,
            "2": self._listar_lancamentos,
            "3": self._registrar_lancamento,
            "4": self._importar_extrato,
            "5": self._gerar_relatorio,
            "6": self._ver_auditoria,
        }

    def executar(self):
        while True:
            self._saida(OPCOES)
            opcao = self._entrada("Opcao: ").strip()
            if opcao == "0":
                self._saida("Ate logo.")
                return
            acao = self._acoes.get(opcao)
            if acao is None:
                self._saida("Opcao invalida.")
                continue
            self._executar_com_seguranca(acao)

    def _executar_com_seguranca(self, acao):
        try:
            acao()
        except (ValueError, LancamentoNaoEncontradoError, FileNotFoundError) as erro:
            self._saida(f"Erro: {erro}")
        except KeyError as erro:
            self._saida(f"Erro: coluna ausente no arquivo: {erro}")

    def _ler_numero(self, pergunta):
        texto = self._entrada(pergunta).strip()
        try:
            return float(texto)
        except ValueError:
            raise ValueError("digite um numero") from None

    def _ver_saldo(self):
        self._saida(f"Saldo: R$ {self._conta.saldo:.2f}")

    def _listar_lancamentos(self):
        lancamentos = self._sistema.listar_lancamentos.executar()
        if not lancamentos:
            self._saida("Nenhum lancamento guardado.")
        for lancamento in lancamentos:
            self._saida(
                f"{lancamento.id}. {lancamento.data} {lancamento.descricao} "
                f"R$ {lancamento.valor:.2f} ({lancamento.categoria.nome})"
            )

    def _registrar_lancamento(self):
        descricao = self._entrada("Descricao: ").strip()
        valor = self._ler_numero("Valor (negativo para gasto): ")
        data = self._entrada("Data (AAAA-MM-DD): ").strip()
        categoria = self._entrada("Categoria: ").strip()
        lancamento = Lancamento(descricao, valor, data, Categoria(categoria))
        self._sistema.registrar_lancamento.executar(self._conta, lancamento)
        self._saida(f"Lancamento {lancamento.id} registrado. Saldo: R$ {self._conta.saldo:.2f}")

    def _importar_extrato(self):
        texto = self._entrada("Banco (alfa ou beta): ").strip().lower()
        try:
            banco = Banco(texto)
        except ValueError:
            raise ValueError("banco desconhecido (use alfa ou beta)") from None
        arquivo = self._entrada("Arquivo: ").strip()
        lancamentos = self._sistema.importar_extrato.executar(banco, arquivo, self._conta)
        self._saida(f"{len(lancamentos)} lancamento(s) importado(s). Saldo: R$ {self._conta.saldo:.2f}")

    def _gerar_relatorio(self):
        periodo = self._entrada("Periodo (AAAA-MM): ").strip()
        arquivo = self._entrada("Arquivo de saida: ").strip()
        extrato = self._sistema.gerar_relatorio_mensal.executar(periodo, arquivo)
        self._saida(f"Relatorio gerado em {arquivo}. Saldo final: R$ {extrato.saldo_final():.2f}")

    def _ver_auditoria(self):
        entradas = self._sistema.auditoria.entradas()
        if not entradas:
            self._saida("Nenhuma entrada de auditoria.")
        for entrada in entradas:
            self._saida(entrada)
