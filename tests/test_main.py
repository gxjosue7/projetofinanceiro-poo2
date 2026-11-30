from main import main


class Roteiro:

    def __init__(self, *respostas):
        self._respostas = iter([*respostas, "0"])

    def __call__(self, pergunta):
        return next(self._respostas)


def _rodar(*argv, entrada=None):
    linhas = []
    main(list(argv), entrada=entrada or Roteiro(), saida=linhas.append)
    return linhas


class TestMain:

    def test_sem_argumentos_roda_todos_os_cenarios(self):
        linhas = _rodar()
        assert "== Cenario 1: um mes de lancamentos ==" in linhas
        assert "== Cenario 2: uma reacao que falha ==" in linhas

    def test_roda_so_um_cenario(self):
        linhas = _rodar("--cenario", "mes")
        assert "== Cenario 1: um mes de lancamentos ==" in linhas
        assert "== Cenario 2: uma reacao que falha ==" not in linhas

    def test_cenario_funciona_com_repositorio_em_memoria(self):
        linhas = _rodar("--armazenamento", "memoria", "--cenario", "mes")
        assert "Registrado: Cinema R$ -80.00. Saldo: R$ 2420.00" in linhas

    def test_menu_com_arquivo_guarda_os_dados_entre_duas_execucoes(self, tmp_path):
        banco = str(tmp_path / "financeiro.db")
        _rodar("menu", "--banco", banco,
               entrada=Roteiro("3", "Mercado", "-200", "2026-08-01", "Alimentacao"))
        linhas = _rodar("menu", "--banco", banco, entrada=Roteiro("2", "1"))
        assert "1. 2026-08-01 Mercado R$ -200.00 (Alimentacao)" in linhas
        assert "Saldo: R$ 800.00" in linhas
