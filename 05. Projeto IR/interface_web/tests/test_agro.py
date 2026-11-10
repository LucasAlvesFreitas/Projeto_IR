from decimal import Decimal

from ir.parser_agro import extrair_agro


TEXTO = """
DEMONSTRATIVO DE ATIVIDADE RURAL - BRASIL
DADOS E IDENTIFICAÇÃO DO IMÓVEL EXPLORADO - BRASIL
CÓDIGO PARTICIPAÇÃO (%) CONDIÇÃO EXPLORAÇÃO NOME E LOCALIZAÇÃO ÁREA (ha) CIB
11 33,33 2 FAZENDA GUADALUPE III, COTRIGUAÇU - MT 1.528,5 6147259-0
PARTICIPANTE(S)
PESSOA UM Estrangeiro: Não
PESSOA DOIS Estrangeiro: Não
10 33,33 2 SITIO ALEGRIA I, BARRA DO BUGRES 48,1 1063178-0
PARTICIPANTE(S)
PESSOA TRES Estrangeiro: Não
RECEITAS E DESPESAS - BRASIL
MÊS RECEITA BRUTA DESPESAS DE CUSTEIO/INVESTIMENTO
Janeiro 84.995,64 348.806,88
Fevereiro 74.172,31 689.957,19
TOTAL 159.167,95 1.038.764,07
APURAÇÃO DO RESULTADO - BRASIL
Saldo de prejuízo(s) a compensar de exercício(s) anterior(es) 863.180,91
Receita bruta total 6.911.042,77
Despesa de custeio e investimento total 6.179.570,47
Resultado 731.472,30
Limite de 20% sobre a receita bruta total 1.382.208,55
Compensação de prejuízo(s) de exercício(s) anterior(es) 731.472,30
RESULTADO TRIBUTÁVEL 0,00
Saldo de prejuízo(s) a compensar 131.708,61
RESULTADO NÃO TRIBUTÁVEL 731.472,30
MOVIMENTAÇÃO DO REBANHO - BRASIL
ESPÉCIE ESTOQUE INICIAL AQUISIÇÕES NASCIMENTOS CONSUMO E PERDAS VENDAS ESTOQUE FINAL
Bovinos e bufalinos 3.445,00 0,00 0,00 0,00 0,00 0,00
Suínos 0,00 0,00 0,00 0,00 0,00 0,00
BENS DA ATIVIDADE RURAL - BRASIL
CÓDIGO DISCRIMINAÇÃO SITUAÇÃO EM 31/12/2024 SITUAÇÃO EM 31/12/2025
16 TRATOR AGRICOLA DE RODAS PUMA CASE IH SERIE 178.532,67 0,00
20 CONSORCIO JUNTO AO PRIMO ROSSI ADM CONSORCIO LTDA 4.358,29 11.929,23
DÍVIDAS VINCULADAS À ATIVIDADE RURAL - BRASIL
ITEM DISCRIMINAÇÃO SITUAÇÃO EM 31/12/2024 SITUAÇÃO EM 31/12/2025 VALOR PAGO EM 2025
1 FINANCIAMENTO/CREDITO RURAL BB FCO 0,00 1.803.699,71 154,46
2 CONSORCIO JUNTO AO PRIMO ROSSI 9.836,73 0,00 7.873,96
RESUMO DA DECLARAÇÃO
"""


def test_extracao_agro_completa():
    agro = extrair_agro(TEXTO)
    assert agro["presente"] is True
    assert len(agro["participacoes"]) == 2
    assert agro["participacoes"][0]["area_ha"] == Decimal("1528.5")
    assert len(agro["receitas_despesas"]) == 2
    assert agro["apuracao_resultado"]["saldo_prejuizo_calculado"] == Decimal("131708.61")
    assert agro["apuracao_resultado"]["saldo_prejuizo_exercicio_seguinte_informado"] == Decimal("131708.61")
    assert len(agro["movimentacao_rebanho"]) == 2
    assert agro["bens_total"]["valor_anterior"] == Decimal("182890.96")
    assert agro["dividas_total"]["valor_atual"] == Decimal("1803699.71")
    assert agro["dividas_total"]["valor_pago"] == Decimal("8028.42")


def test_mapeamentos_agro_e_credor():
    agro = extrair_agro(TEXTO)
    primeira = agro["participacoes"][0]
    assert primeira["atividade"].startswith("Pecuária")
    bem_20 = [i for i in agro["bens_por_codigo"] if i["codigo"] == "20"][0]
    assert "consórcio" in bem_20["descricao_codigo"].lower()
    credores = agro["dividas_por_credor"]
    assert any(c["credor_tipo"] == "Consórcio" for c in credores)
