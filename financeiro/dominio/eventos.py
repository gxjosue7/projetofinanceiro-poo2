from dataclasses import dataclass

from financeiro.dominio.lancamento import Lancamento


@dataclass(frozen=True)
class LancamentoRegistrado:
    lancamento: Lancamento
