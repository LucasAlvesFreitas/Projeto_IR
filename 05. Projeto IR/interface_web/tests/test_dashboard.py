from decimal import Decimal

from ir.dashboard import (
    agrupar_dividas_pf_por_credor,
    identificar_credor_pf,
    montar_dashboard,
)
from ir.modelos import DividaOnus


def test_identificar_consorcio_pf():
    divida = DividaOnus(
        codigo="13",
        categoria="Outras pessoas jurídicas",
        descricao=(
            "CONSORCIO JUNTO AO PRIMO ROSSI ADM CONSORCIO LTDA, "
            "CNPJ 51.597.300/0001-30, COTA: 3675"
        ),
        valor_anterior=Decimal("100.00"),
        valor_atual=Decimal("80.00"),
        valor_pago=Decimal("20.00"),
    )
    credor = identificar_credor_pf(divida)
    assert credor["credor_tipo"] == "Consórcio"
    assert "PRIMO ROSSI" in credor["credor_nome"]


def test_agrupar_dividas_pf_por_credor():
    dividas = [
        DividaOnus(
            codigo="11",
            categoria="Banco",
            descricao="BANCO ITAU",
            valor_anterior=Decimal("100.00"),
            valor_atual=Decimal("80.00"),
            valor_pago=Decimal("20.00"),
        ),
        DividaOnus(
            codigo="11",
            categoria="Banco",
            descricao="BANCO ITAU",
            valor_anterior=Decimal("50.00"),
            valor_atual=Decimal("40.00"),
            valor_pago=Decimal("10.00"),
        ),
    ]
    grupos = agrupar_dividas_pf_por_credor(dividas)
    assert len(grupos) == 1
    assert grupos[0]["valor_atual"] == Decimal("120.00")
    assert grupos[0]["valor_pago"] == Decimal("30.00")


def test_montar_dashboard():
    dashboard = montar_dashboard(
        resumo={"renda_mensal_estimada": Decimal("1000.00")},
        patrimonio={
            "bens_ano_atual": Decimal("100000.00"),
            "dividas_ano_atual": Decimal("20000.00"),
            "patrimonio_liquido_atual": Decimal("80000.00"),
        },
        agro={
            "renda_media_mensal_bruta_ir_agro": Decimal("5000.00"),
            "bens_total": {"valor_atual": Decimal("50000.00")},
            "dividas_total": {"valor_atual": Decimal("10000.00")},
            "apuracao_resultado": {
                "receita_bruta_total": Decimal("60000.00"),
                "despesas_total": Decimal("45000.00"),
            },
            "dividas_por_credor": [],
        },
        dividas_pf_por_credor=[],
    )
    indicadores = dashboard["indicadores"]
    assert indicadores["dividas_totais_pf_agro"] == Decimal("30000.00")
    assert indicadores["patrimonio_liquido_ampliado"] == Decimal("120000.00")
    assert indicadores["margem_operacional_agro_percentual"] == Decimal("25.00")
