from __future__ import annotations

from collections import defaultdict
from decimal import Decimal
from typing import Any

from .modelos import BemDireito, DividaOnus


ZERO = Decimal("0.00")


def agrupar_bens_por_grupo(
    bens: list[BemDireito],
) -> list[dict[str, Any]]:
    agrupados = defaultdict(
        lambda: {
            "quantidade": 0,
            "valor_anterior": ZERO,
            "valor_atual": ZERO,
        }
    )

    for bem in bens:
        chave = (bem.grupo, bem.categoria_grupo)
        item = agrupados[chave]
        item["quantidade"] += 1
        item["valor_anterior"] += bem.valor_anterior
        item["valor_atual"] += bem.valor_atual

    resultado: list[dict[str, Any]] = []

    for (grupo, descricao), valores in sorted(
        agrupados.items(),
        key=lambda item: tuple(str(parte or "") for parte in item[0]),
    ):
        anterior = valores["valor_anterior"]
        atual = valores["valor_atual"]

        resultado.append({
            "grupo": grupo,
            "descricao": descricao,
            "quantidade": valores["quantidade"],
            "valor_anterior": anterior,
            "valor_atual": atual,
            "variacao": atual - anterior,
        })

    return resultado


def agrupar_bens_por_codigo(
    bens: list[BemDireito],
) -> list[dict[str, Any]]:
    agrupados = defaultdict(
        lambda: {
            "quantidade": 0,
            "valor_anterior": ZERO,
            "valor_atual": ZERO,
        }
    )

    for bem in bens:
        chave = (bem.grupo, bem.codigo, bem.categoria_codigo)
        item = agrupados[chave]
        item["quantidade"] += 1
        item["valor_anterior"] += bem.valor_anterior
        item["valor_atual"] += bem.valor_atual

    resultado: list[dict[str, Any]] = []

    for (grupo, codigo, descricao), valores in sorted(
        agrupados.items(),
        key=lambda item: tuple(str(parte or "") for parte in item[0]),
    ):
        anterior = valores["valor_anterior"]
        atual = valores["valor_atual"]

        resultado.append({
            "grupo": grupo,
            "codigo": codigo,
            "grupo_codigo": f"{grupo}/{codigo}",
            "descricao": descricao,
            "quantidade": valores["quantidade"],
            "valor_anterior": anterior,
            "valor_atual": atual,
            "variacao": atual - anterior,
        })

    return resultado


def agrupar_dividas(
    dividas: list[DividaOnus],
) -> list[dict[str, Any]]:
    agrupadas = defaultdict(
        lambda: {
            "quantidade": 0,
            "valor_anterior": ZERO,
            "valor_atual": ZERO,
            "valor_pago": ZERO,
        }
    )

    for divida in dividas:
        chave = (divida.codigo, divida.categoria)
        item = agrupadas[chave]
        item["quantidade"] += 1
        item["valor_anterior"] += divida.valor_anterior
        item["valor_atual"] += divida.valor_atual
        item["valor_pago"] += divida.valor_pago

    resultado: list[dict[str, Any]] = []

    for (codigo, categoria), valores in sorted(
        agrupadas.items(),
        key=lambda item: tuple(str(parte or "") for parte in item[0]),
    ):
        anterior = valores["valor_anterior"]
        atual = valores["valor_atual"]

        resultado.append({
            "codigo": codigo,
            "categoria": categoria,
            "quantidade": valores["quantidade"],
            "valor_anterior": anterior,
            "valor_atual": atual,
            "valor_pago": valores["valor_pago"],
            "variacao": atual - anterior,
        })

    return resultado
