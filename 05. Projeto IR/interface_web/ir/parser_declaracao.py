from __future__ import annotations

import re
from decimal import Decimal
from typing import Any

from .agrupadores import (
    agrupar_bens_por_codigo,
    agrupar_bens_por_grupo,
    agrupar_dividas,
)
from .extrator_pdf import extrair_texto_pdf_bytes
from .parser_bens import extrair_bens, moeda_para_decimal
from .parser_dividas import extrair_dividas
from .parser_agro import extrair_agro
from .validadores import validar_declaracao
from .dashboard import agrupar_dividas_pf_por_credor, montar_dashboard


ZERO = Decimal("0.00")


def _buscar_inteiro(texto: str, padrao: str) -> int | None:
    encontrado = re.search(padrao, texto, flags=re.IGNORECASE)

    if not encontrado:
        return None

    return int(encontrado.group(1))


def _buscar_texto(
    texto: str,
    padrao: str,
    grupo: int = 1,
) -> str | None:
    encontrado = re.search(
        padrao,
        texto,
        flags=re.IGNORECASE | re.MULTILINE,
    )

    if not encontrado:
        return None

    return encontrado.group(grupo).strip()


def _buscar_valor(
    texto: str,
    rotulo: str,
    ocorrencia: int = 0,
) -> Decimal:
    padrao = rf"{re.escape(rotulo)}\s+([\d.]+,\d{{2}})"
    encontrados = re.findall(padrao, texto, flags=re.IGNORECASE)

    if len(encontrados) <= ocorrencia:
        return ZERO

    return moeda_para_decimal(encontrados[ocorrencia])


def _mascarar_cpf(cpf: str | None) -> str | None:
    if not cpf:
        return None

    digitos = re.sub(r"\D", "", cpf)

    if len(digitos) != 11:
        return "***.***.***-**"

    return f"***.***.{digitos[6:9]}-**"


def _mascarar_nome(nome: str | None) -> str | None:
    if not nome:
        return None

    partes = nome.split()

    if len(partes) == 1:
        return partes[0]

    return f"{partes[0]} {partes[-1][0]}."


def extrair_resumo_declaracao(texto: str) -> dict[str, Any]:
    exercicio = _buscar_inteiro(
        texto,
        r"EXERC[IÍ]CIO\s+(\d{4})",
    )
    ano_calendario = _buscar_inteiro(
        texto,
        r"ANO-CALEND[AÁ]RIO\s+(\d{4})",
    )

    nome = _buscar_texto(
        texto,
        r"^Nome:\s*(.*?)\s+CPF:",
    )
    cpf = _buscar_texto(
        texto,
        r"CPF:\s*([\d.\-]+)",
    )

    tributaveis = _buscar_valor(
        texto,
        "TOTAL DE RENDIMENTOS TRIBUTÁVEIS",
    )
    isentos = _buscar_valor(
        texto,
        "Rendimentos isentos e não tributáveis",
    )
    exclusivos = _buscar_valor(
        texto,
        "Rendimentos sujeitos à tributação exclusiva/definitiva",
    )

    base_calculo = _buscar_valor(
        texto,
        "Base de cálculo do Imposto",
    )
    imposto_devido = _buscar_valor(
        texto,
        "Total do imposto devido",
    )
    imposto_pago = _buscar_valor(
        texto,
        "Total do imposto pago",
    )
    imposto_restituir = _buscar_valor(
        texto,
        "IMPOSTO A RESTITUIR",
    )
    imposto_pagar = _buscar_valor(
        texto,
        "SALDO IMPOSTO A PAGAR",
    )

    ano_atual = ano_calendario
    ano_anterior = ano_atual - 1 if ano_atual else None

    if ano_atual and ano_anterior:
        bens_anterior = _buscar_valor(
            texto,
            f"Bens e direitos em 31/12/{ano_anterior}",
        )
        bens_atual = _buscar_valor(
            texto,
            f"Bens e direitos em 31/12/{ano_atual}",
        )
        dividas_anterior = _buscar_valor(
            texto,
            f"Dívidas e ônus reais em 31/12/{ano_anterior}",
        )
        dividas_atual = _buscar_valor(
            texto,
            f"Dívidas e ônus reais em 31/12/{ano_atual}",
        )
    else:
        bens_anterior = ZERO
        bens_atual = ZERO
        dividas_anterior = ZERO
        dividas_atual = ZERO

    patrimonio_liquido_anterior = bens_anterior - dividas_anterior
    patrimonio_liquido_atual = bens_atual - dividas_atual

    total_rendimentos = tributaveis + isentos + exclusivos
    renda_mensal_estimada = total_rendimentos / Decimal("12")


    return {
        "identificacao": {
            "nome": nome,
            "cpf": cpf,
            "cpf_mascarado": _mascarar_cpf(cpf),
            "exercicio": exercicio,
            "ano_calendario": ano_calendario,
        },
        "tributacao": {
            "rendimentos_tributaveis": tributaveis,
            "rendimentos_isentos": isentos,
            "rendimentos_exclusivos": exclusivos,
            "total_rendimentos": total_rendimentos,
            "renda_mensal_estimada": renda_mensal_estimada,
            "base_calculo": base_calculo,
            "imposto_devido": imposto_devido,
            "imposto_pago": imposto_pago,
            "imposto_restituir": imposto_restituir,
            "imposto_pagar": imposto_pagar,
        },
        "patrimonio": {
            "bens_ano_anterior": bens_anterior,
            "bens_ano_atual": bens_atual,
            "variacao_bens": bens_atual - bens_anterior,
            "dividas_ano_anterior": dividas_anterior,
            "dividas_ano_atual": dividas_atual,
            "variacao_dividas": dividas_atual - dividas_anterior,
            "patrimonio_liquido_anterior": patrimonio_liquido_anterior,
            "patrimonio_liquido_atual": patrimonio_liquido_atual,
            "variacao_patrimonio_liquido": (
                patrimonio_liquido_atual
                - patrimonio_liquido_anterior
            ),
        },
    }

def processar_declaracao(
    conteudo_pdf: bytes,
    nome_arquivo: str,
    mascarar_nome: bool = False,
) -> dict[str, Any]:
    texto = extrair_texto_pdf_bytes(conteudo_pdf)
    resumo = extrair_resumo_declaracao(texto)

    bens = extrair_bens(texto)
    dividas = extrair_dividas(texto)
    agro = extrair_agro(texto)
    dividas_pf_por_credor = agrupar_dividas_pf_por_credor(dividas)
    dashboard = montar_dashboard(
        resumo=resumo["tributacao"],
        patrimonio=resumo["patrimonio"],
        agro=agro,
        dividas_pf_por_credor=dividas_pf_por_credor,
    )

    alertas = validar_declaracao(
        resumo=resumo,
        bens=bens,
        dividas=dividas,
    )

    nao_mapeados = {
        "bens": [
            {
                "grupo": item.grupo,
                "codigo": item.codigo,
                "texto_extraido": item.descricao,
            }
            for item in bens
            if item.categoria_grupo.startswith("Grupo não mapeado")
            or item.categoria_codigo.startswith("Código não mapeado")
        ],
        "dividas": [
            {
                "codigo": item.codigo,
                "texto_extraido": item.descricao,
            }
            for item in dividas
            if item.categoria.startswith("Código de dívida não mapeado")
        ],
        "rendimentos_isentos": [],
        "rendimentos_exclusivos": [],
        "pagamentos": [],
    }

    identificacao = resumo["identificacao"]
    nome_exibicao = identificacao.get("nome")

    if mascarar_nome:
        nome_exibicao = _mascarar_nome(nome_exibicao)

    status = "conferido" if not alertas else "atencao"

    return {
        "arquivo": nome_arquivo,
        "status": status,
        "identificacao": {
            "nome_exibicao": nome_exibicao,
            "cpf_mascarado": identificacao.get("cpf_mascarado"),
            "exercicio": identificacao.get("exercicio"),
            "ano_calendario": identificacao.get("ano_calendario"),
        },
        "resumo": resumo["tributacao"],
        "patrimonio": resumo["patrimonio"],
        "bens_por_grupo": agrupar_bens_por_grupo(bens),
        "bens_por_codigo": agrupar_bens_por_codigo(bens),
        "dividas_por_codigo": agrupar_dividas(dividas),
        "bens_detalhados": [item.to_dict() for item in bens],
        "dividas_detalhadas": [item.to_dict() for item in dividas],
        "agro": agro,
        "dashboard": dashboard,
        "alertas": alertas,
        "nao_mapeados": nao_mapeados,
    }
