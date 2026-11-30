import argparse

from financeiro.composicao import montar_sistema
from financeiro.entrada.cenario import CENARIOS
from financeiro.entrada.menu import Menu


def main(argv=None, entrada=input, saida=print):
    parser = argparse.ArgumentParser(description="Controle financeiro pessoal: cenarios fixos ou menu de terminal.")
    parser.add_argument(
        "modo", nargs="?", choices=["cenario", "menu"], default="cenario",
        help="o que executar (padrao: cenario)",
    )
    parser.add_argument("--armazenamento", choices=["memoria", "sqlite"], default="sqlite")
    parser.add_argument("--banco", default=":memory:", help="arquivo SQLite (padrao: memoria)")
    parser.add_argument("--cenario", choices=[*CENARIOS, "todos"], default="todos")
    args = parser.parse_args(argv)

    if args.modo == "menu":
        sistema = montar_sistema(args.armazenamento, args.banco)
        Menu(sistema, entrada, saida).executar()
        return

    nomes = list(CENARIOS) if args.cenario == "todos" else [args.cenario]
    for nome in nomes:
        sistema = montar_sistema(args.armazenamento, args.banco)
        CENARIOS[nome](sistema, saida)
        saida("")


if __name__ == "__main__":
    main()
