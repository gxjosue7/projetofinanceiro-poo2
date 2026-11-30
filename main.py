import argparse

from financeiro.composicao import montar_sistema
from financeiro.entrada.cenario import CENARIOS
from financeiro.entrada.menu import Menu
from financeiro.entrada.web import servir


def main(argv=None, entrada=input, saida=print):
    parser = argparse.ArgumentParser(description="Controle financeiro pessoal: cenarios fixos, menu de terminal ou interface web.")
    parser.add_argument(
        "modo", nargs="?", choices=["cenario", "menu", "web"], default="cenario",
        help="o que executar (padrao: cenario)",
    )
    parser.add_argument("--armazenamento", choices=["memoria", "sqlite"], default="sqlite")
    parser.add_argument("--banco", default=":memory:", help="arquivo SQLite (padrao: memoria)")
    parser.add_argument("--cenario", choices=[*CENARIOS, "todos"], default="todos")
    parser.add_argument("--porta", type=int, default=8000, help="porta da interface web")
    args = parser.parse_args(argv)

    if args.modo == "menu":
        sistema = montar_sistema(args.armazenamento, args.banco)
        Menu(sistema, entrada, saida).executar()
        return

    if args.modo == "web":
        sistema = montar_sistema(args.armazenamento, args.banco)
        servir(sistema, porta=args.porta, saida=saida)
        return

    nomes = list(CENARIOS) if args.cenario == "todos" else [args.cenario]
    for nome in nomes:
        sistema = montar_sistema(args.armazenamento, args.banco)
        CENARIOS[nome](sistema, saida)
        saida("")


if __name__ == "__main__":
    main()
