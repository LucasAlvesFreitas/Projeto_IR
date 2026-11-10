from __future__ import annotations

from decimal import Decimal

from .modelos import BemDireito, DividaOnus


ZERO = Decimal("0.00")


def validar_total(
    nome: str,
    calculado: Decimal,
    declarado: Decimal,
    tolerancia: Decimal = Decimal("0.01"),
) -> str | None:
    diferenca = abs(calculado - declarado)

    if diferenca <= tolerancia:
        return None

    return (
        f"Divergência em {nome}: itens somam {calculado:.2f}, "
        f"mas o resumo do PDF informa {declarado:.2f}."
    )


def validar_declaracao(
    resumo: dict,
    bens: list[BemDireito],
    dividas: list[DividaOnus],
) -> list[str]:
    alertas: list[str] = []

    identificacao = resumo.get("identificacao", {})
    patrimonio = resumo.get("patrimonio", {})

    if not identificacao.get("exercicio"):
        alertas.append("Exercício não identificado.")

    if not identificacao.get("ano_calendario"):
        alertas.append("Ano-calendário não identificado.")

    total_bens = sum(
        (item.valor_atual for item in bens),
        ZERO,
    )
    total_dividas = sum(
        (item.valor_atual for item in dividas),
        ZERO,
    )

    declarado_bens = patrimonio.get("bens_ano_atual", ZERO)
    declarado_dividas = patrimonio.get("dividas_ano_atual", ZERO)

    if bens and declarado_bens is not None:
        erro = validar_total(
            "bens e direitos",
            total_bens,
            declarado_bens,
        )
        if erro:
            alertas.append(erro)

    if dividas and declarado_dividas is not None:
        erro = validar_total(
            "dívidas e ônus reais",
            total_dividas,
            declarado_dividas,
        )
        if erro:
            alertas.append(erro)

    for bem in bens:
        if "não mapeado" in bem.categoria_codigo.lower():
            alertas.append(
                f"Código de bem sem mapeamento: {bem.grupo}/{bem.codigo}."
            )

    for divida in dividas:
        if "não mapeado" in divida.categoria.lower():
            alertas.append(
                f"Código de dívida sem mapeamento: {divida.codigo}."
            )

    return list(dict.fromkeys(alertas))
