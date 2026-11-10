from decimal import Decimal

from ir.parser_dividas import extrair_dividas


TEXTO = """
DÍVIDAS E ÔNUS REAIS (Valores em Reais)
CÓDIGO DISCRIMINAÇÃO SITUAÇÃO EM SITUAÇÃO EM 31/12/2025 VALOR PAGO
31/12/2024 EM 2025
13 CONSÓRCIO TESTE 100.000,00 80.000,00 20.000,00
14 EMPRÉSTIMO PESSOA FÍSICA 50.000,00 40.000,00 10.000,00
TOTAL 150.000,00 120.000,00 30.000,00
DOAÇÕES A PARTIDOS POLÍTICOS
"""


def test_extrair_dividas():
    dividas = extrair_dividas(TEXTO)

    assert len(dividas) == 2
    assert dividas[0].codigo == "13"
    assert dividas[0].valor_atual == Decimal("80000.00")
    assert dividas[1].categoria == "Pessoas físicas"
