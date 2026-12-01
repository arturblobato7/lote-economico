import math
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modelo import ErroDeEntrada, calcular_lote_economico  # noqa: E402


def test_lote_otimo_igual_formula_de_harris():
    resultado = calcular_lote_economico(374, 80, 170, 0.20)
    esperado = math.sqrt(2 * 374 * 80 / (0.20 * 170))
    assert abs(resultado["lote_otimo_continuo"] - esperado) < 0.01


def test_ponto_critico_e_minimo():
    resultado = calcular_lote_economico(374, 80, 170, 0.20)
    assert resultado["valor_segunda_derivada"] > 0
    assert resultado["eh_minimo"] is True


def test_restricao_do_deposito_limita_o_lote():
    resultado = calcular_lote_economico(374, 80, 170, 0.20, capacidade_estoque=30)
    assert resultado["restricao_ativa"] is True
    assert resultado["lote_recomendado"] == 30


def test_economia_em_relacao_ao_lote_atual():
    resultado = calcular_lote_economico(374, 80, 170, 0.20, capacidade_estoque=30, lote_atual=8)
    assert resultado["economia_anual"] > 0


def test_entrada_invalida_gera_erro():
    with pytest.raises(ErroDeEntrada):
        calcular_lote_economico(-10, 80, 170, 0.20)
