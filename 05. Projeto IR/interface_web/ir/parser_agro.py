from __future__ import annotations

import re
from collections import defaultdict
from decimal import Decimal
from typing import Any

from .catalogos.agro import (
    ATIVIDADES_RURAIS,
    BENS_ATIVIDADE_RURAL,
    CONDICOES_EXPLORACAO,
)
from .parser_bens import moeda_para_decimal

ZERO = Decimal("0.00")
MESES = (
    "Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho",
    "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro",
)
VALOR = r"-?[\d.]+,\d{2}"
CNPJ = r"\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}"


def _limpar(texto: str) -> str:
    texto = texto.replace("\u00a0", " ").replace("\ufeff", "")
    return re.sub(r"[ \t]+", " ", texto).strip()


def _secao(texto: str, inicio: str, finais: list[str]) -> str:
    padrao_inicio = re.search(inicio, texto, flags=re.I)
    if not padrao_inicio:
        return ""
    pos = padrao_inicio.end()
    fim = len(texto)
    for final in finais:
        encontrado = re.search(final, texto[pos:], flags=re.I)
        if encontrado:
            fim = min(fim, pos + encontrado.start())
    return texto[pos:fim]


def _valor_rotulo(texto: str, rotulo: str) -> Decimal:
    achado = re.search(
        rf"{rotulo}\s+({VALOR})",
        texto,
        flags=re.I,
    )
    return moeda_para_decimal(achado.group(1)) if achado else ZERO


def _descricao_codigo_atividade(codigo: str) -> str:
    return ATIVIDADES_RURAIS.get(codigo, f"Atividade rural não mapeada {codigo}")


def _descricao_condicao(codigo: str) -> str:
    return CONDICOES_EXPLORACAO.get(codigo, f"Condição não mapeada {codigo}")


def _descricao_bem_rural(codigo: str) -> str:
    return BENS_ATIVIDADE_RURAL.get(codigo, f"Bem rural não mapeado {codigo}")


def extrair_participacoes_agro(texto: str) -> list[dict[str, Any]]:
    bloco = _secao(
        texto,
        r"DADOS E IDENTIFICAÇÃO DO IMÓVEL EXPLORADO\s*-?\s*BRASIL",
        [r"RECEITAS E DESPESAS\s*-?\s*BRASIL"],
    )
    if not bloco:
        return []

    linhas = [_limpar(l) for l in bloco.splitlines() if _limpar(l)]
    participacoes: list[dict[str, Any]] = []
    atual: dict[str, Any] | None = None
    em_participantes = False

    linha_imovel = re.compile(
        rf"^(\d{{1,3}})\s+([\d.,]+)\s+(\d{{1,2}})\s+(.+?)\s+([\d.]+,\d+)\s+([\d-]+)$"
    )

    for linha in linhas:
        if linha.upper().startswith(("CÓDIGO ", "PARTICIPAÇÃO", "CONDIÇÃO", "NOME E LOCALIZAÇÃO", "ÁREA", "CIB")):
            continue
        m = linha_imovel.match(linha)
        if m:
            codigo_atividade = m.group(1)
            condicao = m.group(3)
            atual = {
                "codigo_atividade": codigo_atividade,
                "atividade": _descricao_codigo_atividade(codigo_atividade),
                "participacao_percentual": moeda_para_decimal(m.group(2)),
                "condicao_exploracao": condicao,
                "condicao_exploracao_descricao": _descricao_condicao(condicao),
                "nome_localizacao": m.group(4).strip(),
                "area_ha": moeda_para_decimal(m.group(5)),
                "cib": m.group(6),
                "participantes": [],
            }
            participacoes.append(atual)
            em_participantes = False
            continue
        if linha.upper().startswith("PARTICIPANTE(S)"):
            em_participantes = True
            continue
        if atual and em_participantes:
            estrangeiro = None
            m_ext = re.search(r"Estrangeiro:\s*(Sim|Não)", linha, flags=re.I)
            if m_ext:
                estrangeiro = m_ext.group(1).lower() == "sim"
                linha = _limpar(re.sub(r"Estrangeiro:\s*(Sim|Não)", "", linha, flags=re.I))
            if linha:
                atual["participantes"].append({
                    "identificacao": linha,
                    "estrangeiro": estrangeiro,
                })

    for item in participacoes:
        item["participantes_resumo"] = "; ".join(
            p["identificacao"] for p in item["participantes"]
        )
        item["quantidade_participantes"] = len(item["participantes"])
    return participacoes


def extrair_receitas_despesas_agro(texto: str) -> list[dict[str, Any]]:
    bloco = _secao(
        texto,
        r"RECEITAS E DESPESAS\s*-?\s*BRASIL",
        [r"APURAÇÃO DO RESULTADO\s*-?\s*BRASIL"],
    )
    if not bloco:
        return []
    resultado: list[dict[str, Any]] = []
    meses = "|".join(MESES)
    for mes, receita, despesa in re.findall(
        rf"^\s*({meses})\s+({VALOR})\s+({VALOR})\s*$",
        bloco,
        flags=re.I | re.M,
    ):
        resultado.append({
            "mes": mes.capitalize(),
            "receita_bruta": moeda_para_decimal(receita),
            "despesas_custeio_investimento": moeda_para_decimal(despesa),
            "resultado_mes": moeda_para_decimal(receita) - moeda_para_decimal(despesa),
        })
    return resultado


def extrair_apuracao_agro(texto: str) -> dict[str, Any]:
    bloco = _secao(
        texto,
        r"APURAÇÃO DO RESULTADO\s*-?\s*BRASIL",
        [r"MOVIMENTAÇÃO DO REBANHO\s*-?\s*BRASIL"],
    )
    saldo_anterior = _valor_rotulo(
        bloco,
        r"Saldo de prejuízo\(s\) a compensar de exercício\(s\) anterior\(es\)",
    )
    resultado = _valor_rotulo(bloco, r"(?m)^Resultado")
    compensacao = _valor_rotulo(
        bloco,
        r"Compensação de prejuízo\(s\) de exercício\(s\) anterior\(es\)",
    )
    saldo_seguinte = _valor_rotulo(
        bloco,
        r"Saldo de prejuízo\(s\) a compensar(?! de exercício)",
    )
    saldo_calculado = max(saldo_anterior - resultado, ZERO)
    return {
        "saldo_prejuizo_anterior": saldo_anterior,
        "receita_bruta_total": _valor_rotulo(bloco, r"Receita bruta total"),
        "despesas_total": _valor_rotulo(bloco, r"Despesa de custeio e investimento total"),
        "resultado": resultado,
        "limite_20_porcento": _valor_rotulo(bloco, r"Limite de 20% sobre a receita bruta total"),
        "compensacao_prejuizo": compensacao,
        "resultado_tributavel": _valor_rotulo(bloco, r"RESULTADO TRIBUTÁVEL"),
        "saldo_prejuizo_calculado": saldo_calculado,
        "saldo_prejuizo_exercicio_seguinte_informado": saldo_seguinte,
        "resultado_nao_tributavel": _valor_rotulo(bloco, r"RESULTADO NÃO TRIBUTÁVEL"),
    }


def extrair_rebanho_agro(texto: str) -> list[dict[str, Any]]:
    bloco = _secao(
        texto,
        r"MOVIMENTAÇÃO DO REBANHO\s*-?\s*BRASIL",
        [r"BENS DA ATIVIDADE RURAL\s*-?\s*BRASIL"],
    )
    especies = [
        "Bovinos e bufalinos", "Suínos", "Caprinos e ovinos",
        "Asininos, equinos e muares", "Outros",
    ]
    itens: list[dict[str, Any]] = []
    for especie in especies:
        m = re.search(
            rf"^{re.escape(especie)}\s+({VALOR})\s+({VALOR})\s+({VALOR})\s+({VALOR})\s+({VALOR})\s+({VALOR})\s*$",
            bloco,
            flags=re.I | re.M,
        )
        if m:
            itens.append({
                "especie": especie,
                "estoque_inicial": moeda_para_decimal(m.group(1)),
                "aquisicoes": moeda_para_decimal(m.group(2)),
                "nascimentos": moeda_para_decimal(m.group(3)),
                "consumo_perdas": moeda_para_decimal(m.group(4)),
                "vendas": moeda_para_decimal(m.group(5)),
                "estoque_final": moeda_para_decimal(m.group(6)),
            })
    if not itens:
        for linha in bloco.splitlines():
            limpo = _limpar(linha)
            for especie in especies:
                if limpo.lower().startswith(especie.lower()):
                    valores = re.findall(VALOR, limpo[len(especie):])
                    if len(valores) >= 6:
                        nums = [moeda_para_decimal(v) for v in valores[:6]]
                        itens.append(dict(zip(
                            ["especie", "estoque_inicial", "aquisicoes", "nascimentos", "consumo_perdas", "vendas", "estoque_final"],
                            [especie, *nums],
                        )))
    return itens


def extrair_credor_divida_rural(discriminacao: str) -> dict[str, str | None]:
    texto = _limpar(discriminacao).upper()
    cnpj = None
    m_cnpj = re.search(CNPJ, discriminacao)
    if m_cnpj:
        cnpj = m_cnpj.group(0)

    tipo = "Outros"
    nome = None

    if "CONSORC" in texto:
        tipo = "Consórcio"
        m = re.search(
            r"CONS[ÓO]RCIO\s+JUNTO\s+(?:AO|A)\s+(.+?)(?:,?\s*CNPJ|\s+GRUPO|\s+COTA|\s+CONTRATO|$)",
            discriminacao,
            flags=re.I,
        )
        if m:
            nome = _limpar(m.group(1))
        else:
            m = re.search(r"(\S.*?CONS[ÓO]RCIO\s+LTDA)", discriminacao, flags=re.I)
            if m:
                nome = _limpar(m.group(1))
    elif re.search(r"JUNTO\s+AO\s+BANCO", texto):
        tipo = "Banco"
        m = re.search(
            r"JUNTO\s+AO\s+(BANCO\s+.+?)(?:\s+VALOR|\s+CONTRATAD[OA]|\s+LIBERADO|,|\.|$)",
            discriminacao,
            flags=re.I,
        )
        if m:
            nome = _limpar(m.group(1))
    elif re.search(r"\bBANCO\b", texto):
        tipo = "Banco"
        m = re.search(r"(BANCO\s+[A-ZÁÉÍÓÚÂÊÔÃÕÇ0-9 .-]+)", discriminacao, flags=re.I)
        if m:
            nome = _limpar(m.group(1))

    if not nome:
        nome = "Não identificado"

    return {
        "credor_tipo": tipo,
        "credor_nome": nome,
        "credor_cnpj": cnpj,
    }


def _extrair_itens_patrimoniais(bloco: str, tem_valor_pago: bool) -> list[dict[str, Any]]:
    linhas = [_limpar(l) for l in bloco.splitlines() if _limpar(l)]
    itens: list[dict[str, Any]] = []
    atual: dict[str, Any] | None = None
    cabecalho = re.compile(
        rf"^(\d{{1,3}})\s+(.+?)\s+({VALOR})\s+({VALOR})" + (rf"\s+({VALOR})$" if tem_valor_pago else r"$")
    )
    for linha in linhas:
        if linha.upper().startswith(("CÓDIGO", "ITEM ", "DISCRIMINAÇÃO", "SITUAÇÃO", "VALOR PAGO", "PÁGINA")):
            continue
        if linha.upper().startswith("TOTAL"):
            continue
        m = cabecalho.match(linha)
        if m:
            atual = {
                "codigo": m.group(1),
                "discriminacao": m.group(2).strip(),
                "valor_anterior": moeda_para_decimal(m.group(3)),
                "valor_atual": moeda_para_decimal(m.group(4)),
                "valor_pago": moeda_para_decimal(m.group(5)) if tem_valor_pago else ZERO,
            }
            itens.append(atual)
        elif atual and not re.match(r"^\d+\s", linha):
            atual["discriminacao"] = _limpar(atual["discriminacao"] + " " + linha)

    if not tem_valor_pago:
        for item in itens:
            item["descricao_codigo"] = _descricao_bem_rural(item["codigo"])
    else:
        for item in itens:
            item.update(extrair_credor_divida_rural(item["discriminacao"]))
    return itens


def extrair_bens_agro(texto: str) -> tuple[list[dict[str, Any]], dict[str, Decimal]]:
    bloco = _secao(
        texto,
        r"BENS DA ATIVIDADE RURAL\s*-?\s*BRASIL",
        [r"DÍVIDAS VINCULADAS À ATIVIDADE RURAL\s*-?\s*BRASIL"],
    )
    itens = _extrair_itens_patrimoniais(bloco, tem_valor_pago=False)
    return itens, {
        "valor_anterior": sum((i["valor_anterior"] for i in itens), ZERO),
        "valor_atual": sum((i["valor_atual"] for i in itens), ZERO),
    }


def extrair_dividas_agro(texto: str) -> tuple[list[dict[str, Any]], dict[str, Decimal]]:
    bloco = _secao(
        texto,
        r"DÍVIDAS VINCULADAS À ATIVIDADE RURAL\s*-?\s*BRASIL",
        [r"INFORMAÇÕES DO CÔNJUGE", r"DOAÇÕES", r"RESUMO DA DECLARAÇÃO", r"DEMONSTRATIVO DE ATIVIDADE RURAL\s*-?\s*EXTERIOR"],
    )
    itens = _extrair_itens_patrimoniais(bloco, tem_valor_pago=True)
    return itens, {
        "valor_anterior": sum((i["valor_anterior"] for i in itens), ZERO),
        "valor_atual": sum((i["valor_atual"] for i in itens), ZERO),
        "valor_pago": sum((i["valor_pago"] for i in itens), ZERO),
    }


def _agrupar_codigo(itens: list[dict[str, Any]], incluir_pago: bool = False, descricoes: dict[str, str] | None = None) -> list[dict[str, Any]]:
    grupos: dict[str, dict[str, Any]] = defaultdict(lambda: {
        "quantidade": 0, "valor_anterior": ZERO, "valor_atual": ZERO, "valor_pago": ZERO,
    })
    for item in itens:
        g = grupos[item["codigo"]]
        g["quantidade"] += 1
        g["valor_anterior"] += item["valor_anterior"]
        g["valor_atual"] += item["valor_atual"]
        g["valor_pago"] += item.get("valor_pago", ZERO)
    retorno = []
    for codigo, g in sorted(
        grupos.items(),
        key=lambda item: str(item[0] or ""),
    ):
        linha = {
            "codigo": codigo,
            "descricao_codigo": (descricoes or {}).get(codigo, ""),
            "quantidade": g["quantidade"],
            "valor_anterior": g["valor_anterior"],
            "valor_atual": g["valor_atual"],
            "variacao": g["valor_atual"] - g["valor_anterior"],
        }
        if incluir_pago:
            linha["valor_pago"] = g["valor_pago"]
        retorno.append(linha)
    return retorno


def agrupar_dividas_agro_por_credor(dividas: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grupos: dict[tuple[str, str, str | None], dict[str, Any]] = defaultdict(lambda: {
        "quantidade": 0,
        "valor_anterior": ZERO,
        "valor_atual": ZERO,
        "valor_pago": ZERO,
    })
    for item in dividas:
        chave = (
            item.get("credor_tipo") or "Outros",
            item.get("credor_nome") or "Não identificado",
            item.get("credor_cnpj"),
        )
        g = grupos[chave]
        g["quantidade"] += 1
        g["valor_anterior"] += item.get("valor_anterior", ZERO)
        g["valor_atual"] += item.get("valor_atual", ZERO)
        g["valor_pago"] += item.get("valor_pago", ZERO)
    retorno = []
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


def extrair_agro(texto: str) -> dict[str, Any]:
    bens, total_bens = extrair_bens_agro(texto)
    dividas, total_dividas = extrair_dividas_agro(texto)
    participacoes = extrair_participacoes_agro(texto)
    receitas = extrair_receitas_despesas_agro(texto)
    apuracao = extrair_apuracao_agro(texto)
    rebanho = extrair_rebanho_agro(texto)
    receita_bruta_total = apuracao.get("receita_bruta_total", ZERO)
    renda_media_mensal_bruta_ir_agro = receita_bruta_total / Decimal("12")

    return {
        "presente": bool(participacoes or receitas or bens or dividas or rebanho),
        "renda_media_mensal_bruta_ir_agro": renda_media_mensal_bruta_ir_agro,
        "participacoes": participacoes,
        "receitas_despesas": receitas,
        "apuracao_resultado": apuracao,
        "movimentacao_rebanho": rebanho,
        "bens": bens,
        "bens_total": total_bens,
        "bens_por_codigo": _agrupar_codigo(bens, descricoes=BENS_ATIVIDADE_RURAL),
        "dividas": dividas,
        "dividas_total": total_dividas,
        "dividas_por_codigo": _agrupar_codigo(dividas, incluir_pago=True),
        "dividas_por_credor": agrupar_dividas_agro_por_credor(dividas),
    }
