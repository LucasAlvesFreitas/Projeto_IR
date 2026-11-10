from __future__ import annotations

import re
from collections import defaultdict
from decimal import Decimal
from typing import Any

from .modelos import DividaOnus

ZERO = Decimal("0.00")
CNPJ = r"\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}"


def _limpar(texto: str | None) -> str:
    return re.sub(r"\s+", " ", (texto or "").replace("\u00a0", " ")).strip()


def identificar_credor_pf(divida: DividaOnus) -> dict[str, str | None]:
    discriminacao = _limpar(divida.descricao)
    texto = discriminacao.upper()
    cnpj_match = re.search(CNPJ, discriminacao)
    cnpj = cnpj_match.group(0) if cnpj_match else None

    tipo = {
        "11": "Banco",
        "12": "Financeira",
        "13": "Pessoa jurídica",
        "14": "Pessoa física",
        "15": "Exterior",
        "16": "Outros",
    }.get(divida.codigo, "Outros")
    nome: str | None = None

    if "CONSORC" in texto:
        tipo = "Consórcio"
        padroes = [
            r"CONS[ÓO]RCIO\s+JUNTO\s+(?:AO|A)\s+(.+?)(?:,?\s*CNPJ|\s+GRUPO|\s+COTA|\s+CONTRATO|$)",
            r"((?:[A-ZÁÉÍÓÚÂÊÔÃÕÇ0-9.-]+\s+){0,8}CONS[ÓO]RCIO\s+(?:S\.A\.|SA|LTDA))",
        ]
        for padrao in padroes:
            achado = re.search(padrao, discriminacao, flags=re.I)
            if achado:
                nome = _limpar(achado.group(1))
                break
    elif "BANCO" in texto:
        tipo = "Banco"
        padroes = [
            r"JUNTO\s+AO\s+(BANCO\s+.+?)(?:\s+VALOR|\s+CONTRATAD[OA]|\s+LIBERADO|,|\.|$)",
            r"(BANCO\s+[A-ZÁÉÍÓÚÂÊÔÃÕÇ0-9 .&-]+?)(?:,|\.|\s+CNPJ|\s+AG[ÊE]NCIA|$)",
        ]
        for padrao in padroes:
            achado = re.search(padrao, discriminacao, flags=re.I)
            if achado:
                nome = _limpar(achado.group(1))
                break
    elif divida.codigo == "12":
        tipo = "Financeira"
        achado = re.search(
            r"^(.+?)(?:,?\s*CNPJ|\s+-\s+|\s+FINANCIAMENTO|$)",
            discriminacao,
            flags=re.I,
        )
        if achado:
            nome = _limpar(achado.group(1))
    elif divida.codigo == "13":
        achado = re.search(r"^(.+?)(?:,?\s*CNPJ|$)", discriminacao, flags=re.I)
        if achado:
            nome = _limpar(achado.group(1))
    elif divida.codigo == "14":
        achado = re.search(
            r"(?:DE|DA|DO)\s+([A-ZÁÉÍÓÚÂÊÔÃÕÇ][A-ZÁÉÍÓÚÂÊÔÃÕÇ .'-]+?)(?:,\s*(?:INSCRIT|CPF)|\s+CPF|$)",
            discriminacao,
            flags=re.I,
        )
        if achado:
            nome = _limpar(achado.group(1))

    if not nome:
        if tipo in {"Pessoa física", "Pessoa jurídica", "Financeira", "Exterior"}:
            nome = _limpar(discriminacao[:90]) or "Não identificado"
        else:
            nome = "Não identificado"

    return {
        "credor_tipo": tipo,
        "credor_nome": nome,
        "credor_cnpj": cnpj,
    }


def agrupar_dividas_pf_por_credor(dividas: list[DividaOnus]) -> list[dict[str, Any]]:
    grupos: dict[tuple[str, str, str | None], dict[str, Any]] = defaultdict(
        lambda: {
            "quantidade": 0,
            "valor_anterior": ZERO,
            "valor_atual": ZERO,
            "valor_pago": ZERO,
        }
    )

    for divida in dividas:
        credor = identificar_credor_pf(divida)
        chave = (
            credor["credor_tipo"] or "Outros",
            credor["credor_nome"] or "Não identificado",
            credor["credor_cnpj"],
        )
        item = grupos[chave]
        item["quantidade"] += 1
        item["valor_anterior"] += divida.valor_anterior
        item["valor_atual"] += divida.valor_atual
        item["valor_pago"] += divida.valor_pago

    retorno: list[dict[str, Any]] = []
    for (tipo, nome, cnpj), valores in sorted(
        grupos.items(),
        key=lambda item: tuple(str(parte or "") for parte in item[0]),
    ):
        retorno.append({
            "credor_tipo": tipo,
            "credor_nome": nome,
            "credor_cnpj": cnpj,
            "quantidade": valores["quantidade"],
            "valor_anterior": valores["valor_anterior"],
            "valor_atual": valores["valor_atual"],
            "valor_pago": valores["valor_pago"],
        })
    return retorno


def _percentual(numerador: Decimal, denominador: Decimal) -> Decimal | None:
    if not denominador:
        return None
    return (numerador / denominador) * Decimal("100")


def montar_dashboard(
    resumo: dict[str, Any],
    patrimonio: dict[str, Any],
    agro: dict[str, Any],
    dividas_pf_por_credor: list[dict[str, Any]],
) -> dict[str, Any]:
    bens_pf = patrimonio.get("bens_ano_atual", ZERO) or ZERO
    dividas_pf = patrimonio.get("dividas_ano_atual", ZERO) or ZERO
    bens_agro = agro.get("bens_total", {}).get("valor_atual", ZERO) or ZERO
    dividas_agro = agro.get("dividas_total", {}).get("valor_atual", ZERO) or ZERO
    receita_agro = agro.get("apuracao_resultado", {}).get("receita_bruta_total", ZERO) or ZERO
    despesas_agro = agro.get("apuracao_resultado", {}).get("despesas_total", ZERO) or ZERO

    dividas_totais = dividas_pf + dividas_agro
    bens_totais = bens_pf + bens_agro
    resultado_operacional_agro = receita_agro - despesas_agro

    return {
        "indicadores": {
            "renda_media_mensal_ir": resumo.get("renda_mensal_estimada", ZERO),
            "renda_media_mensal_bruta_agro": agro.get("renda_media_mensal_bruta_ir_agro", ZERO),
            "bens_pf": bens_pf,
            "dividas_pf": dividas_pf,
            "patrimonio_liquido_pf": patrimonio.get("patrimonio_liquido_atual", ZERO),
            "endividamento_pf_percentual": _percentual(dividas_pf, bens_pf),
            "bens_agro": bens_agro,
            "dividas_agro": dividas_agro,
            "receita_bruta_agro": receita_agro,
            "despesas_agro": despesas_agro,
            "resultado_operacional_agro": resultado_operacional_agro,
            "margem_operacional_agro_percentual": _percentual(resultado_operacional_agro, receita_agro),
            "bens_totais_pf_agro": bens_totais,
            "dividas_totais_pf_agro": dividas_totais,
            "patrimonio_liquido_ampliado": bens_totais - dividas_totais,
            "endividamento_ampliado_percentual": _percentual(dividas_totais, bens_totais),
        },
        "dividas_pf_por_credor": dividas_pf_por_credor,
        "dividas_agro_por_credor": agro.get("dividas_por_credor", []),
    }
