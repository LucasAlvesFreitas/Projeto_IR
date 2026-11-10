from __future__ import annotations

import re

from .catalogos import MAPA_DIVIDAS
from .modelos import DividaOnus
from .parser_bens import extrair_secao, limpar_descricao, moeda_para_decimal


PADRAO_INICIO_DIVIDA = re.compile(
    r"^(?P<codigo>\d{2})\s+"
    r"(?P<descricao>.*?)\s+"
    r"(?P<anterior>[\d.]+,\d{2})\s+"
    r"(?P<atual>[\d.]+,\d{2})\s+"
    r"(?P<pago>[\d.]+,\d{2})\s*$"
)


def extrair_dividas(texto: str) -> list[DividaOnus]:
    secao = extrair_secao(
        texto=texto,
        inicio="DÍVIDAS E ÔNUS REAIS (Valores em Reais)",
        finais=[
            "DOAÇÕES A PARTIDOS POLÍTICOS",
            "DEMONSTRATIVO DE ATIVIDADE RURAL",
        ],
    )

    dividas: list[DividaOnus] = []
    atual: DividaOnus | None = None
    complemento: list[str] = []

    for linha_original in secao.splitlines():
        linha = linha_original.strip()

        if not linha:
            continue

        if linha.startswith((
            "CÓDIGO DISCRIMINAÇÃO",
            "31/12/",
            "DECLARAÇÃO DE AJUSTE",
            "Controle:",
            "SITUAÇÃO EM",
        )):
            continue

        if re.match(r"^TOTAL\s+[\d.]+,\d{2}", linha):
            continue

        encontrado = PADRAO_INICIO_DIVIDA.match(linha)

        if encontrado:
            if atual is not None:
                atual.descricao = limpar_descricao(
                    " ".join([atual.descricao, *complemento])
                )
                dividas.append(atual)

            codigo = encontrado.group("codigo")

            atual = DividaOnus(
                codigo=codigo,
                categoria=MAPA_DIVIDAS.get(
                    codigo,
                    f"Código de dívida não mapeado {codigo}",
                ),
                descricao=encontrado.group("descricao"),
                valor_anterior=moeda_para_decimal(
                    encontrado.group("anterior")
                ),
                valor_atual=moeda_para_decimal(
                    encontrado.group("atual")
                ),
                valor_pago=moeda_para_decimal(
                    encontrado.group("pago")
                ),
            )
            complemento = []
            continue

        if atual is not None:
            complemento.append(linha)

    if atual is not None:
        atual.descricao = limpar_descricao(
            " ".join([atual.descricao, *complemento])
        )
        dividas.append(atual)

    return dividas
