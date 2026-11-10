from __future__ import annotations

import io
from decimal import Decimal
from typing import Any

from pptx import Presentation
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt


def _formatar_numero(valor: Any) -> str:
    if isinstance(valor, Decimal):
        texto = f"{valor:,.2f}"
        return texto.replace(",", "#").replace(".", ",").replace("#", ".")
    if isinstance(valor, float):
        texto = f"{valor:,.2f}"
        return texto.replace(",", "#").replace(".", ",").replace("#", ".")
    if valor is None:
        return ""
    return str(valor)


def _titulo(slide, texto: str) -> None:
    box = slide.shapes.add_textbox(Inches(0.45), Inches(0.22), Inches(12.4), Inches(0.45))
    p = box.text_frame.paragraphs[0]
    p.text = texto[:95]
    p.font.bold = True
    p.font.size = Pt(22)


def _subtitulo(slide, texto: str) -> None:
    box = slide.shapes.add_textbox(Inches(0.45), Inches(0.72), Inches(12.4), Inches(0.3))
    p = box.text_frame.paragraphs[0]
    p.text = texto[:130]
    p.font.size = Pt(10)


def _adicionar_tabela(slide, titulo: str, linhas: list[dict[str, Any]], colunas: list[tuple[str, str]], y: float = 1.15) -> None:
    _titulo(slide, titulo)
    if not linhas:
        box = slide.shapes.add_textbox(Inches(0.6), Inches(1.45), Inches(12.0), Inches(0.5))
        box.text_frame.text = "Sem informações extraídas."
        return
    max_linhas = min(len(linhas), 14)
    table_shape = slide.shapes.add_table(max_linhas + 1, len(colunas), Inches(0.35), Inches(y), Inches(12.6), Inches(6.0))
    table = table_shape.table
    for col_idx, (campo, label) in enumerate(colunas):
        cell = table.cell(0, col_idx)
        cell.text = label
        cell.text_frame.paragraphs[0].font.bold = True
        cell.text_frame.paragraphs[0].font.size = Pt(8)
    for row_idx, item in enumerate(linhas[:max_linhas], start=1):
        for col_idx, (campo, _label) in enumerate(colunas):
            cell = table.cell(row_idx, col_idx)
            cell.text = _formatar_numero(item.get(campo))
            cell.text_frame.paragraphs[0].font.size = Pt(7)
            if isinstance(item.get(campo), (Decimal, float, int)):
                cell.text_frame.paragraphs[0].alignment = PP_ALIGN.RIGHT
    if len(linhas) > max_linhas:
        box = slide.shapes.add_textbox(Inches(0.45), Inches(7.1), Inches(12), Inches(0.25))
        box.text_frame.text = f"Mostrando {max_linhas} de {len(linhas)} linhas. Veja o Excel para a tabela completa."
        box.text_frame.paragraphs[0].font.size = Pt(8)


def _adicionar_resumo_agro(slide, resultado: dict[str, Any]) -> None:
    agro = resultado.get("agro", {})
    ap = agro.get("apuracao_resultado", {})
    bt = agro.get("bens_total", {})
    dt = agro.get("dividas_total", {})
    _titulo(slide, "Resumo AGRO")
    _subtitulo(slide, resultado.get("arquivo", ""))
    linhas = [
        ("Receita bruta total", ap.get("receita_bruta_total")),
        ("Renda mensal bruta IR - AGRO", agro.get("renda_media_mensal_bruta_ir_agro")),
        ("Resultado", ap.get("resultado")),
        ("Resultado tributável", ap.get("resultado_tributavel")),
        ("Resultado não tributável", ap.get("resultado_nao_tributavel")),
        ("Bens rurais - ano atual", bt.get("valor_atual")),
        ("Dívidas rurais - ano atual", dt.get("valor_atual")),
        ("Dívidas rurais - valor pago", dt.get("valor_pago")),
    ]
    table_shape = slide.shapes.add_table(len(linhas) + 1, 2, Inches(1.0), Inches(1.4), Inches(11.0), Inches(3.8))
    table = table_shape.table
    table.cell(0, 0).text = "Indicador"
    table.cell(0, 1).text = "Valor"
    for c in range(2):
        table.cell(0, c).text_frame.paragraphs[0].font.bold = True
    for i, (nome, valor) in enumerate(linhas, start=1):
        table.cell(i, 0).text = nome
        table.cell(i, 1).text = _formatar_numero(valor)


def gerar_pptx(resultados: list[dict[str, Any]]) -> bytes:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    capa = prs.slides.add_slide(blank)
    _titulo(capa, "Resumo de Declarações de IR")
    _subtitulo(capa, f"{len(resultados)} declaração(ões) processada(s)")

    for resultado in resultados:
        ident = resultado.get("identificacao", {})
        nome = ident.get("nome_exibicao") or resultado.get("arquivo") or "Declaração"
        subt = f"CPF: {ident.get('cpf_mascarado') or '-'} | Exercício: {ident.get('exercicio') or '-'}"

        slide = prs.slides.add_slide(blank)
        _titulo(slide, nome)
        _subtitulo(slide, subt)

        _adicionar_tabela(
            prs.slides.add_slide(blank),
            f"{nome} — Bens por grupo",
            resultado.get("bens_por_grupo", []),
            [
                ("grupo", "Grupo"), ("descricao", "Descrição"), ("quantidade", "Qtd."),
                ("valor_anterior", "Ano ant."), ("valor_atual", "Ano atual"), ("variacao", "Variação"),
            ],
        )
        _adicionar_tabela(
            prs.slides.add_slide(blank),
            f"{nome} — Bens por código",
            resultado.get("bens_por_codigo", []),
            [
                ("grupo_codigo", "Grupo/cód."), ("descricao", "Tipo"), ("quantidade", "Qtd."),
                ("valor_anterior", "Ano ant."), ("valor_atual", "Ano atual"), ("variacao", "Variação"),
            ],
        )
        _adicionar_tabela(
            prs.slides.add_slide(blank),
            f"{nome} — Dívidas",
            resultado.get("dividas_por_codigo", []),
            [
                ("codigo", "Código"), ("categoria", "Categoria"), ("quantidade", "Qtd."),
                ("valor_anterior", "Ano ant."), ("valor_atual", "Ano atual"), ("valor_pago", "Pago"),
            ],
        )
        agro = resultado.get("agro", {})
        if agro.get("presente"):
            _adicionar_resumo_agro(prs.slides.add_slide(blank), resultado)
            _adicionar_tabela(
                prs.slides.add_slide(blank),
                f"{nome} — AGRO Participações",
                agro.get("participacoes", []),
                [
                    ("codigo_atividade", "Cód."), ("atividade", "Atividade"),
                    ("participacao_percentual", "%"), ("nome_localizacao", "Imóvel"),
                    ("area_ha", "Área ha"), ("cib", "CIB"),
                ],
            )
            _adicionar_tabela(
                prs.slides.add_slide(blank),
                f"{nome} — AGRO Receitas e despesas",
                agro.get("receitas_despesas", []),
                [
                    ("mes", "Mês"), ("receita_bruta", "Receita"),
                    ("despesas_custeio_investimento", "Despesas"), ("resultado_mes", "Resultado"),
                ],
            )
            _adicionar_tabela(
                prs.slides.add_slide(blank),
                f"{nome} — AGRO Rebanho",
                agro.get("movimentacao_rebanho", []),
                [
                    ("especie", "Espécie"), ("estoque_inicial", "Inicial"), ("aquisicoes", "Aquisições"),
                    ("nascimentos", "Nascimentos"), ("consumo_perdas", "Consumo/perdas"),
                    ("vendas", "Vendas"), ("estoque_final", "Final"),
                ],
            )
            _adicionar_tabela(
                prs.slides.add_slide(blank),
                f"{nome} — AGRO Bens por código",
                agro.get("bens_por_codigo", []),
                [
                    ("codigo", "Código"), ("descricao_codigo", "Descrição"), ("quantidade", "Qtd."),
                    ("valor_anterior", "Ano ant."), ("valor_atual", "Ano atual"), ("variacao", "Variação"),
                ],
            )
            _adicionar_tabela(
                prs.slides.add_slide(blank),
                f"{nome} — AGRO Dívidas por credor",
                agro.get("dividas_por_credor", []),
                [
                    ("credor_tipo", "Tipo"), ("credor_nome", "Credor"), ("quantidade", "Qtd."),
                    ("valor_anterior", "Ano ant."), ("valor_atual", "Ano atual"), ("valor_pago", "Pago"),
                ],
            )

    memoria = io.BytesIO()
    prs.save(memoria)
    return memoria.getvalue()
