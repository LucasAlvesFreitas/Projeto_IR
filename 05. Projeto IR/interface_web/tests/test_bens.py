from decimal import Decimal

from ir.agrupadores import agrupar_bens_por_codigo
from ir.parser_bens import extrair_bens


TEXTO = """
DECLARAÇÃO DE BENS E DIREITOS (Valores em Reais)
GRUPO CÓDIGO DISCRIMINAÇÃO SITUAÇÃO EM
31/12/2024 31/12/2025
01 11 APARTAMENTO TESTE 100.000,00 120.000,00
105 - Brasil
02 01 VEÍCULO TESTE 50.000,00 45.000,00
TOTAL 150.000,00 165.000,00
DÍVIDAS E ÔNUS REAIS (Valores em Reais)
"""


def test_extrair_bens():
    bens = extrair_bens(TEXTO)

    assert len(bens) == 2
    assert bens[0].grupo == "01"
    assert bens[0].codigo == "11"
    assert bens[0].valor_atual == Decimal("120000.00")


def test_agrupar_bens():
    agrupados = agrupar_bens_por_codigo(extrair_bens(TEXTO))

    assert len(agrupados) == 2
    assert agrupados[0]["grupo_codigo"] == "01/11"
