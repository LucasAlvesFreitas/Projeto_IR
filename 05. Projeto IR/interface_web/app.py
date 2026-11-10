from __future__ import annotations

import hashlib
import io
from datetime import datetime
from decimal import Decimal
from typing import Any

import pandas as pd
import streamlit as st

from ir.parser_declaracao import processar_declaracao
from ir.exportadores_ppt import gerar_pptx
from ir.relatorios import gerar_relatorio_markdown


st.set_page_config(
    page_title="Leitor de Declarações de IR",
    page_icon="📄",
    layout="wide",
)


def formatar_numero(valor: Any) -> str:
    numero = Decimal(str(valor or 0))
    texto = f"{numero:,.2f}"
    return texto.replace(",", "#").replace(".", ",").replace("#", ".")


def formatar_moeda(valor: Any) -> str:
    return f"R$ {formatar_numero(valor)}"


def formatar_percentual(valor: Any) -> str:
    if valor is None:
        return "Não calculável"
    return f"{formatar_numero(valor)}%"


def hash_arquivo(conteudo: bytes) -> str:
    return hashlib.sha256(conteudo).hexdigest()


def normalizar_para_excel(valor: Any) -> Any:
    if isinstance(valor, Decimal):
        return float(valor)
    return valor


def criar_excel(
    resultados: list[dict[str, Any]],
    incluir_discriminacao: bool = False,
) -> bytes:
    resumo_geral: list[dict[str, Any]] = []
    bens: list[dict[str, Any]] = []
    dividas: list[dict[str, Any]] = []
    bens_detalhados: list[dict[str, Any]] = []
    dividas_detalhadas: list[dict[str, Any]] = []
    alertas: list[dict[str, Any]] = []
    agro_participacoes: list[dict[str, Any]] = []
    agro_receitas: list[dict[str, Any]] = []
    agro_apuracao: list[dict[str, Any]] = []
    agro_rebanho: list[dict[str, Any]] = []
    agro_bens_codigo: list[dict[str, Any]] = []
    agro_dividas_codigo: list[dict[str, Any]] = []
    agro_dividas_credor: list[dict[str, Any]] = []
    agro_bens_detalhados: list[dict[str, Any]] = []
    agro_dividas_detalhadas: list[dict[str, Any]] = []
    dashboard_indicadores: list[dict[str, Any]] = []
    pf_dividas_credor: list[dict[str, Any]] = []

    for resultado in resultados:
        identificacao = resultado.get("identificacao", {})
        resumo = resultado.get("resumo", {})
        patrimonio = resultado.get("patrimonio", {})
        agro = resultado.get("agro", {})
        dashboard = resultado.get("dashboard", {})
        arquivo = resultado.get("arquivo")
        base = {
            "arquivo": arquivo,
            "declarante": identificacao.get("nome_exibicao"),
        }

        resumo_geral.append({
            **base,
            "cpf": identificacao.get("cpf_mascarado"),
            "exercicio": identificacao.get("exercicio"),
            "ano_calendario": identificacao.get("ano_calendario"),
            "rendimentos_tributaveis": normalizar_para_excel(resumo.get("rendimentos_tributaveis")),
            "rendimentos_isentos": normalizar_para_excel(resumo.get("rendimentos_isentos")),
            "rendimentos_exclusivos": normalizar_para_excel(resumo.get("rendimentos_exclusivos")),
            "total_rendimentos": normalizar_para_excel(resumo.get("total_rendimentos")),
            "renda_media_mensal_ir": normalizar_para_excel(resumo.get("renda_mensal_estimada")),
            "renda_media_mensal_bruta_ir_agro": normalizar_para_excel(
                agro.get("renda_media_mensal_bruta_ir_agro")
            ),
            "agro_bens_ano_atual": normalizar_para_excel(
                agro.get("bens_total", {}).get("valor_atual")
            ),
            "agro_dividas_ano_atual": normalizar_para_excel(
                agro.get("dividas_total", {}).get("valor_atual")
            ),
            "agro_dividas_valor_pago": normalizar_para_excel(
                agro.get("dividas_total", {}).get("valor_pago")
            ),
            "bens_ano_atual": normalizar_para_excel(patrimonio.get("bens_ano_atual")),
            "dividas_ano_atual": normalizar_para_excel(patrimonio.get("dividas_ano_atual")),
            "patrimonio_liquido_atual": normalizar_para_excel(patrimonio.get("patrimonio_liquido_atual")),
            "atividade_rural": bool(agro.get("presente")),
            "status": resultado.get("status"),
        })

        indicadores_dashboard = dashboard.get("indicadores", {})
        dashboard_indicadores.append({
            **base,
            **{
                chave: normalizar_para_excel(valor)
                for chave, valor in indicadores_dashboard.items()
            },
        })

        def adicionar(destino: list[dict[str, Any]], itens: list[dict[str, Any]]) -> None:
            for item in itens:
                destino.append({
                    **base,
                    **{chave: normalizar_para_excel(valor) for chave, valor in item.items()},
                })

        adicionar(bens, resultado.get("bens_por_codigo", []))
        adicionar(dividas, resultado.get("dividas_por_codigo", []))
        adicionar(agro_participacoes, agro.get("participacoes", []))
        adicionar(agro_receitas, agro.get("receitas_despesas", []))
        adicionar(agro_rebanho, agro.get("movimentacao_rebanho", []))
        adicionar(agro_bens_codigo, agro.get("bens_por_codigo", []))
        adicionar(agro_dividas_codigo, agro.get("dividas_por_codigo", []))
        adicionar(agro_dividas_credor, agro.get("dividas_por_credor", []))
        adicionar(pf_dividas_credor, dashboard.get("dividas_pf_por_credor", []))

        if agro.get("apuracao_resultado"):
            agro_apuracao.append({
                **base,
                **{
                    chave: normalizar_para_excel(valor)
                    for chave, valor in agro["apuracao_resultado"].items()
                },
            })

        if incluir_discriminacao:
            adicionar(bens_detalhados, resultado.get("bens_detalhados", []))
            adicionar(dividas_detalhadas, resultado.get("dividas_detalhadas", []))
            adicionar(agro_bens_detalhados, agro.get("bens", []))
            adicionar(agro_dividas_detalhadas, agro.get("dividas", []))

        for alerta in resultado.get("alertas", []):
            alertas.append({**base, "alerta": alerta})

    memoria = io.BytesIO()
    with pd.ExcelWriter(memoria, engine="openpyxl") as writer:
        planilhas = {
            "Resumo": resumo_geral,
            "Dashboard indicadores": dashboard_indicadores,
            "PF Dívidas por credor": pf_dividas_credor,
            "Bens por código": bens,
            "Dívidas": dividas,
            "AGRO Participações": agro_participacoes,
            "AGRO Receitas Despesas": agro_receitas,
            "AGRO Apuração": agro_apuracao,
            "AGRO Rebanho": agro_rebanho,
            "AGRO Bens por código": agro_bens_codigo,
            "AGRO Dívidas por código": agro_dividas_codigo,
            "AGRO Dívidas por credor": agro_dividas_credor,
            "Alertas": alertas,
        }
        if incluir_discriminacao:
            planilhas.update({
                "Bens discriminados": bens_detalhados,
                "Dívidas discriminadas": dividas_detalhadas,
                "AGRO Bens discriminados": agro_bens_detalhados,
                "AGRO Dívidas discriminadas": agro_dividas_detalhadas,
            })
        for nome, registros in planilhas.items():
            pd.DataFrame(registros).to_excel(writer, sheet_name=nome[:31], index=False)

    return memoria.getvalue()


def dataframe_exibicao(
    itens: list[dict[str, Any]],
    prefixo_moeda: bool = True,
) -> pd.DataFrame:
    registros = []

    for item in itens:
        registros.append({
            chave: (
                (formatar_moeda(valor) if prefixo_moeda else formatar_numero(valor))
                if isinstance(valor, Decimal)
                else valor
            )
            for chave, valor in item.items()
        })

    return pd.DataFrame(registros)


def exibir_resultado(resultado: dict[str, Any], numero: int) -> None:
    identificacao = resultado.get("identificacao", {})
    resumo = resultado.get("resumo", {})
    patrimonio = resultado.get("patrimonio", {})
    agro = resultado.get("agro", {})
    dashboard = resultado.get("dashboard", {})

    nome = identificacao.get("nome_exibicao") or f"Declaração {numero}"
    exercicio = identificacao.get("exercicio") or "não identificado"

    with st.expander(
        f"{numero}. {nome} — Exercício {exercicio}",
        expanded=numero == 1,
    ):
        st.caption(
            f"Arquivo: {resultado.get('arquivo')} | "
            f"CPF: {identificacao.get('cpf_mascarado') or '-'}"
        )

        if resultado.get("status") == "conferido":
            st.success("Extração concluída e totais conferidos.")
        elif resultado.get("status") == "atencao":
            st.warning("Extração concluída com itens para conferência.")
        else:
            st.error("Falha no processamento.")

        col1, col2, col3, col4, col5, col6 = st.columns(6)
        col1.metric(
            "Rendimentos totais",
            formatar_moeda(resumo.get("total_rendimentos")),
        )
        col2.metric(
            "Bens",
            formatar_moeda(patrimonio.get("bens_ano_atual")),
        )
        col3.metric(
            "Dívidas",
            formatar_moeda(patrimonio.get("dividas_ano_atual")),
        )
        col4.metric(
            "Patrimônio líquido",
            formatar_moeda(
                patrimonio.get("patrimonio_liquido_atual")
            ),
        )
        col5.metric(
            "Renda Média Mensal (IR)",
            formatar_moeda(
                resumo.get("renda_mensal_estimada")
            ),
        )
        col6.metric(
            "Renda Média Mensal Bruta IR - AGRO",
            formatar_moeda(
                agro.get("renda_media_mensal_bruta_ir_agro")
            ),
        )

        if agro.get("presente"):
            agro_bens_total = agro.get("bens_total", {})
            agro_dividas_total = agro.get("dividas_total", {})
            a1, a2, a3, a4 = st.columns(4)
            a1.metric(
                "AGRO Receita bruta total",
                formatar_moeda(
                    agro.get("apuracao_resultado", {}).get("receita_bruta_total")
                ),
            )
            a2.metric(
                "AGRO Bens rurais",
                formatar_moeda(agro_bens_total.get("valor_atual")),
            )
            a3.metric(
                "AGRO Dívidas rurais",
                formatar_moeda(agro_dividas_total.get("valor_atual")),
            )
            a4.metric(
                "AGRO Dívidas pagas no ano",
                formatar_moeda(agro_dividas_total.get("valor_pago")),
            )

        aba0, aba1, aba2, aba3, aba4, aba5 = st.tabs([
            "Dashboard",
            "Resumo",
            "Bens por grupo",
            "Bens por código",
            "Dívidas",
            "AGRO",
        ])

        with aba0:
            indicadores = dashboard.get("indicadores", {})
            st.subheader("Visão consolidada")
            d1, d2, d3, d4 = st.columns(4)
            d1.metric("Patrimônio líquido PF", formatar_moeda(indicadores.get("patrimonio_liquido_pf")))
            d2.metric("Endividamento PF", formatar_percentual(indicadores.get("endividamento_pf_percentual")))
            d3.metric("Dívidas totais PF + AGRO", formatar_moeda(indicadores.get("dividas_totais_pf_agro")))
            d4.metric("Patrimônio líquido ampliado", formatar_moeda(indicadores.get("patrimonio_liquido_ampliado")))

            d5, d6, d7, d8 = st.columns(4)
            d5.metric("Renda média mensal IR", formatar_moeda(indicadores.get("renda_media_mensal_ir")))
            d6.metric("Renda bruta mensal AGRO", formatar_moeda(indicadores.get("renda_media_mensal_bruta_agro")))
            d7.metric("Resultado operacional AGRO", formatar_moeda(indicadores.get("resultado_operacional_agro")))
            d8.metric("Margem operacional AGRO", formatar_percentual(indicadores.get("margem_operacional_agro_percentual")))

            st.caption(
                "Os indicadores ampliados somam os valores patrimoniais comuns e rurais. "
                "Confira o documento original para evitar dupla contagem em casos específicos."
            )

            st.subheader("Dívidas PF por banco, consórcio ou credor")
            credores_pf = dashboard.get("dividas_pf_por_credor", [])
            if credores_pf:
                st.dataframe(
                    dataframe_exibicao(credores_pf, prefixo_moeda=False),
                    hide_index=True,
                    use_container_width=True,
                )
            else:
                st.info("Nenhuma dívida PF por credor foi identificada.")

            st.subheader("Dívidas AGRO por banco, consórcio ou credor")
            credores_agro = dashboard.get("dividas_agro_por_credor", [])
            if credores_agro:
                st.dataframe(
                    dataframe_exibicao(credores_agro, prefixo_moeda=False),
                    hide_index=True,
                    use_container_width=True,
                )
            else:
                st.info("Nenhuma dívida AGRO por credor foi identificada.")

        with aba1:
            st.write({
                "Rendimentos tributáveis": formatar_moeda(
                    resumo.get("rendimentos_tributaveis")
                ),
                "Rendimentos isentos": formatar_moeda(
                    resumo.get("rendimentos_isentos")
                ),
                "Tributação exclusiva": formatar_moeda(
                    resumo.get("rendimentos_exclusivos")
                ),
                "Imposto devido": formatar_moeda(
                    resumo.get("imposto_devido")
                ),
                "Restituição": formatar_moeda(
                    resumo.get("imposto_restituir")
                ),
                "Saldo a pagar": formatar_moeda(
                    resumo.get("imposto_pagar")
                ),
            })

            for alerta in resultado.get("alertas", []):
                st.warning(alerta)

            nao_mapeados = resultado.get("nao_mapeados", {})
            quantidade_nao_mapeada = sum(
                len(itens)
                for itens in nao_mapeados.values()
                if isinstance(itens, list)
            )

            if quantidade_nao_mapeada:
                st.warning(
                    f"{quantidade_nao_mapeada} terminologia(s) "
                    "ainda não mapeada(s)."
                )
                with st.expander("Ver itens não mapeados"):
                    st.json(nao_mapeados)

        with aba2:
            itens = resultado.get("bens_por_grupo", [])
            if itens:
                st.dataframe(
                    dataframe_exibicao(itens),
                    hide_index=True,
                    use_container_width=True,
                )
            else:
                st.info("Nenhum bem extraído.")

        with aba3:
            itens = resultado.get("bens_por_codigo", [])
            if itens:
                st.dataframe(
                    dataframe_exibicao(itens),
                    hide_index=True,
                    use_container_width=True,
                )
            else:
                st.info("Nenhum bem extraído.")

        with aba4:
            itens = resultado.get("dividas_por_codigo", [])
            if itens:
                st.dataframe(
                    dataframe_exibicao(itens),
                    hide_index=True,
                    use_container_width=True,
                )
            else:
                st.info("Nenhuma dívida extraída.")

        with aba5:
            if not agro.get("presente"):
                st.info("Nenhum demonstrativo de atividade rural foi identificado.")
            else:
                total_bens_agro = agro.get("bens_total", {})
                total_dividas_agro = agro.get("dividas_total", {})
                r1, r2, r3, r4 = st.columns(4)
                r1.metric("Receita bruta total", formatar_moeda(agro.get("apuracao_resultado", {}).get("receita_bruta_total")))
                r2.metric("Bens rurais", formatar_moeda(total_bens_agro.get("valor_atual")))
                r3.metric("Dívidas rurais", formatar_moeda(total_dividas_agro.get("valor_atual")))
                r4.metric("Valor pago em dívidas rurais", formatar_moeda(total_dividas_agro.get("valor_pago")))
                sub1, sub2, sub3, sub4, sub5, sub6 = st.tabs([
                    "Participações",
                    "Receitas e despesas",
                    "Apuração",
                    "Rebanho",
                    "Bens rurais",
                    "Dívidas rurais",
                ])
                with sub1:
                    itens = agro.get("participacoes", [])
                    if itens:
                        exibicao = []
                        for item in itens:
                            exibicao.append({
                                "Código": item.get("codigo_atividade"),
                                "Atividade": item.get("atividade"),
                                "Participação (%)": item.get("participacao_percentual"),
                                "Condição": item.get("condicao_exploracao"),
                                "Condição descrição": item.get("condicao_exploracao_descricao"),
                                "Nome e localização": item.get("nome_localizacao"),
                                "Área (ha)": item.get("area_ha"),
                                "CIB": item.get("cib"),
                                "Participantes": item.get("participantes_resumo"),
                            })
                        st.dataframe(dataframe_exibicao(exibicao, prefixo_moeda=False), hide_index=True, use_container_width=True)
                    else:
                        st.info("Nenhuma participação rural extraída.")
                with sub2:
                    itens = agro.get("receitas_despesas", [])
                    if itens:
                        st.dataframe(dataframe_exibicao(itens, prefixo_moeda=False), hide_index=True, use_container_width=True)
                        receita = sum((i.get("receita_bruta", Decimal("0")) for i in itens), Decimal("0"))
                        despesa = sum((i.get("despesas_custeio_investimento", Decimal("0")) for i in itens), Decimal("0"))
                        c1, c2, c3 = st.columns(3)
                        c1.metric("Receita bruta", formatar_moeda(receita))
                        c2.metric("Despesas", formatar_moeda(despesa))
                        c3.metric("Resultado operacional", formatar_moeda(receita - despesa))
                    else:
                        st.info("Tabela de receitas e despesas não encontrada.")
                with sub3:
                    apuracao = agro.get("apuracao_resultado", {})
                    if apuracao:
                        c1, c2, c3 = st.columns(3)
                        c1.metric("Prejuízo anterior", formatar_moeda(apuracao.get("saldo_prejuizo_anterior")))
                        c2.metric("Resultado", formatar_moeda(apuracao.get("resultado")))
                        c3.metric("Saldo de prejuízo calculado", formatar_moeda(apuracao.get("saldo_prejuizo_calculado")))
                        st.dataframe(dataframe_exibicao([apuracao], prefixo_moeda=False), hide_index=True, use_container_width=True)
                with sub4:
                    itens = agro.get("movimentacao_rebanho", [])
                    if itens:
                        st.dataframe(dataframe_exibicao(itens, prefixo_moeda=False), hide_index=True, use_container_width=True)
                    else:
                        st.info("Movimentação de rebanho não encontrada.")
                with sub5:
                    total = agro.get("bens_total", {})
                    c1, c2 = st.columns(2)
                    c1.metric("Bens rurais — ano anterior", formatar_moeda(total.get("valor_anterior")))
                    c2.metric("Bens rurais — ano atual", formatar_moeda(total.get("valor_atual")))
                    itens = agro.get("bens_por_codigo", [])
                    if itens:
                        st.dataframe(dataframe_exibicao(itens, prefixo_moeda=False), hide_index=True, use_container_width=True)
                    else:
                        st.info("Nenhum bem rural extraído.")
                with sub6:
                    total = agro.get("dividas_total", {})
                    c1, c2, c3 = st.columns(3)
                    c1.metric("Dívidas rurais — ano anterior", formatar_moeda(total.get("valor_anterior")))
                    c2.metric("Dívidas rurais — ano atual", formatar_moeda(total.get("valor_atual")))
                    c3.metric("Valor pago no ano", formatar_moeda(total.get("valor_pago")))
                    itens = agro.get("dividas_por_codigo", [])
                    if itens:
                        st.subheader("Resumo por código")
                        st.dataframe(dataframe_exibicao(itens, prefixo_moeda=False), hide_index=True, use_container_width=True)
                    else:
                        st.info("Nenhuma dívida rural extraída.")

                    credores = agro.get("dividas_por_credor", [])
                    if credores:
                        st.subheader("Totalizador por banco, consórcio ou credor")
                        st.dataframe(dataframe_exibicao(credores, prefixo_moeda=False), hide_index=True, use_container_width=True)

        relatorio = gerar_relatorio_markdown(resultado)

        st.download_button(
            "Baixar resumo individual",
            data=relatorio.encode("utf-8"),
            file_name=f"resumo_ir_{numero}.md",
            mime="text/markdown",
            key=f"relatorio_{numero}",
        )


def main() -> None:
    st.title("Leitor de Declarações de Imposto de Renda")
    st.write(
        "Selecione um ou mais PDFs autorizados. "
        "O processamento ocorre em memória."
    )

    mascarar_nome = st.sidebar.checkbox(
        "Mascarar nome no relatório",
        value=False,
    )
    incluir_discriminacao = st.sidebar.checkbox(
        "Trazer a DISCRIMINAÇÃO dos bens e dívidas no Excel",
        value=False,
        help=(
            "Inclui planilhas detalhadas de bens e dívidas comuns e da "
            "atividade rural. Desmarcado, exporta somente os resumos."
        ),
    )

    arquivos = st.file_uploader(
        "Selecione os PDFs",
        type=["pdf"],
        accept_multiple_files=True,
    )

    if not arquivos:
        st.info("Selecione pelo menos um PDF.")
        return

    if not st.button(
        "Processar declarações",
        type="primary",
        use_container_width=True,
    ):
        return

    resultados: list[dict[str, Any]] = []
    hashes: set[str] = set()

    barra = st.progress(0)
    status = st.empty()

    for indice, arquivo in enumerate(arquivos, start=1):
        status.write(
            f"Processando {indice} de {len(arquivos)}: {arquivo.name}"
        )

        conteudo = arquivo.getvalue()
        identificador = hash_arquivo(conteudo)

        if identificador in hashes:
            resultados.append({
                "arquivo": arquivo.name,
                "status": "erro",
                "identificacao": {
                    "nome_exibicao": "Arquivo duplicado",
                    "cpf_mascarado": None,
                    "exercicio": None,
                    "ano_calendario": None,
                },
                "resumo": {},
                "patrimonio": {},
                "bens_por_grupo": [],
                "bens_por_codigo": [],
                "dividas_por_codigo": [],
                "agro": {"presente": False},
                "alertas": [
                    "Este PDF já havia sido incluído na operação."
                ],
            })
        else:
            hashes.add(identificador)

            try:
                resultado = processar_declaracao(
                    conteudo_pdf=conteudo,
                    nome_arquivo=arquivo.name,
                    mascarar_nome=mascarar_nome,
                )
                resultados.append(resultado)
            except Exception as erro:
                resultados.append({
                    "arquivo": arquivo.name,
                    "status": "erro",
                    "identificacao": {
                        "nome_exibicao": "Não identificado",
                        "cpf_mascarado": None,
                        "exercicio": None,
                        "ano_calendario": None,
                    },
                    "resumo": {},
                    "patrimonio": {},
                    "bens_por_grupo": [],
                    "bens_por_codigo": [],
                    "dividas_por_codigo": [],
                    "agro": {"presente": False},
                    "alertas": [str(erro)],
                })

        barra.progress(indice / len(arquivos))

    status.success("Processamento concluído.")

    conferidos = sum(
        item.get("status") == "conferido"
        for item in resultados
    )
    atencao = sum(
        item.get("status") == "atencao"
        for item in resultados
    )
    erros = sum(
        item.get("status") == "erro"
        for item in resultados
    )

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Processados", len(resultados))
    col2.metric("Conferidos", conferidos)
    col3.metric("Com alertas", atencao)
    col4.metric("Erros", erros)

    for numero, resultado in enumerate(resultados, start=1):
        exibir_resultado(resultado, numero)

    excel = criar_excel(resultados, incluir_discriminacao=incluir_discriminacao)
    agora = datetime.now().strftime("%Y%m%d_%H%M")

    st.download_button(
        "Baixar consolidado em Excel",
        data=excel,
        file_name=f"consolidado_ir_{agora}.xlsx",
        mime=(
            "application/vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        ),
        type="primary",
        use_container_width=True,
    )

    pptx = gerar_pptx(resultados)
    st.download_button(
        "Baixar apresentação em PowerPoint",
        data=pptx,
        file_name=f"resumo_ir_{agora}.pptx",
        mime="application/vnd.openxmlformats-officedocument.presentationml.presentation",
        use_container_width=True,
    )


if __name__ == "__main__":
    main()
