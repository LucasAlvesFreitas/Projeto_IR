"""Variações conhecidas de títulos de seções em PDFs do IRPF."""

SECOES_IR = {
    "identificacao": (
        "IDENTIFICAÇÃO DO CONTRIBUINTE",
        "IDENTIFICAÇÃO DO DECLARANTE",
    ),
    "rendimentos_tributaveis_pj": (
        "RENDIMENTOS TRIBUTÁVEIS RECEBIDOS DE PESSOA JURÍDICA",
        "RENDIMENTOS TRIBUTÁVEIS RECEBIDOS DE PESSOAS JURÍDICAS",
    ),
    "rendimentos_tributaveis_pf_exterior": (
        "RENDIMENTOS TRIBUTÁVEIS RECEBIDOS DE PF/EXTERIOR",
        "RENDIMENTOS TRIBUTÁVEIS RECEBIDOS DE PESSOAS FÍSICAS E DO EXTERIOR",
    ),
    "rendimentos_isentos": (
        "RENDIMENTOS ISENTOS E NÃO TRIBUTÁVEIS",
    ),
    "rendimentos_exclusivos": (
        "RENDIMENTOS SUJEITOS À TRIBUTAÇÃO EXCLUSIVA",
        "RENDIMENTOS SUJEITOS À TRIBUTAÇÃO EXCLUSIVA/DEFINITIVA",
    ),
    "bens": (
        "DECLARAÇÃO DE BENS E DIREITOS",
        "BENS E DIREITOS",
    ),
    "dividas": (
        "DÍVIDAS E ÔNUS REAIS",
    ),
    "resumo": (
        "RESUMO",
        "CÁLCULO DO IMPOSTO",
    ),
}
