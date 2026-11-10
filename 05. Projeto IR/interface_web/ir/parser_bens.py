from __future__ import annotations

import re
from decimal import Decimal

from .catalogos import CODIGOS_BENS, GRUPOS_BENS
from .modelos import BemDireito


PADRAO_INICIO_BEM = re.compile(
    r"^(?P<grupo>\d{2})\s+"
    r"(?P<codigo>\d{2})\s+"
    r"(?P<descricao>.*?)\s+"
    r"(?P<anterior>[\d.]+,\d{2})\s+"
    r"(?P<atual>[\d.]+,\d{2})\s*$"
)


def moeda_para_decimal(valor: str | None) -> Decimal:
    if not valor:
        return Decimal("0.00")

    limpo = re.sub(r"[^\d,.-]", "", valor)
    limpo = limpo.replace(".", "").replace(",", ".")

    return Decimal(limpo)


def limpar_descricao(texto: str) -> str:
    texto = re.sub(r"\s+", " ", texto)
    return texto.strip()


def extrair_secao(
    texto: str,
    inicio: str,
    finais: list[str],
) -> str:
    posicao_inicio = texto.find(inicio)

    if posicao_inicio < 0:
        return ""

    conteudo = texto[posicao_inicio + len(inicio):]
    posicoes = [
        conteudo.find(final)
        for final in finais
        if conteudo.find(final) >= 0
    ]

    if posicoes:
        conteudo = conteudo[:min(posicoes)]

    return conteudo


def _linha_ignorada(linha: str) -> bool:
    prefixos = (
        "GRUPO CÓDIGO",
        "31/12/",
        "Possui perdas",
        "DECLARAÇÃO DE AJUSTE",
        "Controle:",
        "SITUAÇÃO EM",
    )
    return linha.startswith(prefixos)


def extrair_bens(texto: str) -> list[BemDireito]:
    secao = extrair_secao(
        texto=texto,
        inicio="DECLARAÇÃO DE BENS E DIREITOS (Valores em Reais)",
        finais=[
            "DÍVIDAS E ÔNUS REAIS",
            "DEMONSTRATIVO DE ATIVIDADE RURAL",
        ],
    )

    bens: list[BemDireito] = []
    atual: BemDireito | None = None
    complemento: list[str] = []

    for linha_original in secao.splitlines():
        linha = linha_original.strip()

        if not linha or _linha_ignorada(linha):
            continue

        if re.match(r"^TOTAL\s+[\d.]+,\d{2}", linha):
            continue

        encontrado = PADRAO_INICIO_BEM.match(linha)

        if encontrado:
            if atual is not None:
                atual.descricao = limpar_descricao(
                    " ".join([atual.descricao, *complemento])
                )
                bens.append(atual)

            grupo = encontrado.group("grupo")
            codigo = encontrado.group("codigo")

            atual = BemDireito(
                grupo=grupo,
                codigo=codigo,
                categoria_grupo=GRUPOS_BENS.get(
                    grupo,
                    f"Grupo não mapeado {grupo}",
                ),
                categoria_codigo=CODIGOS_BENS.get(
                    (grupo, codigo),
                    f"Código não mapeado {grupo}/{codigo}",
                ),
                descricao=encontrado.group("descricao"),
                valor_anterior=moeda_para_decimal(
                    encontrado.group("anterior")
                ),
                valor_atual=moeda_para_decimal(
                    encontrado.group("atual")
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
        bens.append(atual)

    return bens
