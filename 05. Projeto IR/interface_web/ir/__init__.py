"""Pacote de leitura e resumo de declarações de Imposto de Renda."""

from .parser_declaracao import processar_declaracao
from .relatorios import gerar_relatorio_markdown

__all__ = [
    "processar_declaracao",
    "gerar_relatorio_markdown",
]
