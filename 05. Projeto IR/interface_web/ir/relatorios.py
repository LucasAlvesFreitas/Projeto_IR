from __future__ import annotations

from decimal import Decimal
from typing import Any


def formatar_moeda(valor: Any) -> str:
    if valor is None:
        valor = Decimal("0.00")

    numero = Decimal(str(valor))
    texto = f"{numero:,.2f}"
    texto = texto.replace(",", "#").replace(".", ",").replace("#", ".")

    return f"R$ {texto}"


def _linha_variacao(valor: Any) -> str:
    numero = Decimal(str(valor or 0))
    sinal = "+" if numero > 0 else ""
    return f"{sinal}{formatar_moeda(numero)}"


def gerar_relatorio_markdown(resultado: dict[str, Any]) -> str:
    identificacao = resultado.get("identificacao", {})
    resumo = resultado.get("resumo", {})
    patrimonio = resultado.get("patrimonio", {})
    grupos = resultado.get("bens_por_grupo", [])
    codigos = resultado.get("bens_por_codigo", [])
    dividas = resultado.get("dividas_por_codigo", [])
    alertas = resultado.get("alertas", [])

    linhas: list[str] = [
        "# Resumo da Declaração de Imposto de Renda",
        "",
        f"**Arquivo:** {resultado.get('arquivo', '-')}",
        f"**Declarante:** {identificacao.get('nome_exibicao') or 'Não identificado'}",
        f"**CPF:** {identificacao.get('cpf_mascarado') or 'Não identificado'}",
        f"**Exercício:** {identificacao.get('exercicio') or 'Não identificado'}",
        f"**Ano-calendário:** {identificacao.get('ano_calendario') or 'Não identificado'}",
        f"**Status:** {resultado.get('status', 'não informado')}",
        "",
        "## Rendimentos",
        "",
        "| Categoria | Valor |",
        "|---|---:|",
        f"| Rendimentos tributáveis | {formatar_moeda(resumo.get('rendimentos_tributaveis'))} |",
        f"| Rendimentos isentos | {formatar_moeda(resumo.get('rendimentos_isentos'))} |",
        f"| Tributação exclusiva | {formatar_moeda(resumo.get('rendimentos_exclusivos'))} |",
        f"| **Total** | **{formatar_moeda(resumo.get('total_rendimentos'))}** |",
        "",
        "## Imposto",
        "",
        "| Item | Valor |",
        "|---|---:|",
        f"| Base de cálculo | {formatar_moeda(resumo.get('base_calculo'))} |",
        f"| Imposto devido | {formatar_moeda(resumo.get('imposto_devido'))} |",
        f"| Imposto pago | {formatar_moeda(resumo.get('imposto_pago'))} |",
        f"| Restituição | {formatar_moeda(resumo.get('imposto_restituir'))} |",
        f"| Saldo a pagar | {formatar_moeda(resumo.get('imposto_pagar'))} |",
        "",
        "## Evolução patrimonial",
        "",
        "| Item | Ano anterior | Ano atual | Variação |",
        "|---|---:|---:|---:|",
        (
            f"| Bens e direitos | "
            f"{formatar_moeda(patrimonio.get('bens_ano_anterior'))} | "
            f"{formatar_moeda(patrimonio.get('bens_ano_atual'))} | "
            f"{_linha_variacao(patrimonio.get('variacao_bens'))} |"
        ),
        (
            f"| Dívidas | "
            f"{formatar_moeda(patrimonio.get('dividas_ano_anterior'))} | "
            f"{formatar_moeda(patrimonio.get('dividas_ano_atual'))} | "
            f"{_linha_variacao(patrimonio.get('variacao_dividas'))} |"
        ),
        (
            f"| **Patrimônio líquido estimado** | "
            f"**{formatar_moeda(patrimonio.get('patrimonio_liquido_anterior'))}** | "
            f"**{formatar_moeda(patrimonio.get('patrimonio_liquido_atual'))}** | "
            f"**{_linha_variacao(patrimonio.get('variacao_patrimonio_liquido'))}** |"
        ),
        "",
        "## Bens por grupo",
        "",
        "| Grupo | Categoria | Quantidade | Ano anterior | Ano atual | Variação |",
        "|---:|---|---:|---:|---:|---:|",
    ]

    if grupos:
        for item in grupos:
            linhas.append(
                f"| {item['grupo']} | {item['descricao']} | "
                f"{item['quantidade']} | "
                f"{formatar_moeda(item['valor_anterior'])} | "
                f"{formatar_moeda(item['valor_atual'])} | "
                f"{_linha_variacao(item['variacao'])} |"
            )
    else:
        linhas.append("| - | Nenhum bem extraído | 0 | R$ 0,00 | R$ 0,00 | R$ 0,00 |")

    linhas.extend([
        "",
        "## Bens por código",
        "",
        "| Grupo/código | Tipo | Quantidade | Ano anterior | Ano atual | Variação |",
        "|---|---|---:|---:|---:|---:|",
    ])

    if codigos:
        for item in codigos:
            linhas.append(
                f"| {item['grupo_codigo']} | {item['descricao']} | "
                f"{item['quantidade']} | "
                f"{formatar_moeda(item['valor_anterior'])} | "
                f"{formatar_moeda(item['valor_atual'])} | "
                f"{_linha_variacao(item['variacao'])} |"
            )
    else:
        linhas.append("| - | Nenhum bem extraído | 0 | R$ 0,00 | R$ 0,00 | R$ 0,00 |")

    linhas.extend([
        "",
        "## Dívidas por código",
        "",
        "| Código | Categoria | Quantidade | Ano anterior | Ano atual | Pago no ano | Variação |",
        "|---:|---|---:|---:|---:|---:|---:|",
    ])

    if dividas:
        for item in dividas:
            linhas.append(
                f"| {item['codigo']} | {item['categoria']} | "
                f"{item['quantidade']} | "
                f"{formatar_moeda(item['valor_anterior'])} | "
                f"{formatar_moeda(item['valor_atual'])} | "
                f"{formatar_moeda(item['valor_pago'])} | "
                f"{_linha_variacao(item['variacao'])} |"
            )
    else:
        linhas.append("| - | Nenhuma dívida extraída | 0 | R$ 0,00 | R$ 0,00 | R$ 0,00 | R$ 0,00 |")

    linhas.extend(["", "## Alertas", ""])

    if alertas:
        linhas.extend(f"- {alerta}" for alerta in alertas)
    else:
        linhas.append("- Nenhum alerta encontrado.")

    linhas.extend([
        "",
        "> Este relatório foi gerado automaticamente e deve ser conferido "
        "com a declaração original. Não constitui parecer contábil, fiscal "
        "ou jurídico.",
    ])

    return "\n".join(linhas)
