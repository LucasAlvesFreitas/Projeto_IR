"""Catálogo conceitual inicial de rendimentos.

Os códigos abaixo são uma base histórica/conceitual e devem ser versionados
por exercício antes de serem usados como catálogo fiscal definitivo.
"""

TIPOS_RENDIMENTOS_TRIBUTAVEIS = {
    "pj_titular": "Pessoa jurídica — titular",
    "pj_dependentes": "Pessoa jurídica — dependentes",
    "pf_titular": "Pessoa física — titular",
    "pf_dependentes": "Pessoa física — dependentes",
    "exterior_titular": "Exterior — titular",
    "exterior_dependentes": "Exterior — dependentes",
    "rra_ajuste_titular": "RRA por ajuste anual — titular",
    "rra_ajuste_dependentes": "RRA por ajuste anual — dependentes",
    "atividade_rural": "Resultado tributável da atividade rural",
}

RENDIMENTOS_ISENTOS = {
    "01": "Bolsa de estudo e pesquisa",
    "02": "Pecúlio de previdência privada",
    "03": "Indenizações, aviso prévio e FGTS",
    "04": "Ganho de capital isento",
    "05": "Lucros e dividendos",
    "06": "Parcela isenta para maiores de 65 anos",
    "07": "Aposentadoria ou pensão por doença grave",
    "08": "Poupança e aplicações isentas",
    "09": "Rendimentos de sócio ou titular de empresa",
    "10": "Transferências patrimoniais, doações e heranças",
    "11": "Atividade rural não tributável",
    "12": "Imposto de anos anteriores compensado",
    "13": "Rendimentos do trabalho em moeda estrangeira",
    "14": "Incorporação de reservas e bonificações em ações",
    "15": "Médicos residentes",
    "17": "Meação e dissolução da sociedade conjugal",
    "18": "Ganhos isentos com ações",
    "19": "Ganhos isentos com ouro, ativo financeiro",
    "20": "Recuperação de prejuízos em bolsa",
    "21": "Transportador de cargas",
    "22": "Transportador de passageiros",
    "23": "Restituição de imposto de anos anteriores",
    "24": "Outros rendimentos isentos",
    "99": "Outros rendimentos isentos",
}

RENDIMENTOS_EXCLUSIVOS = {
    "01": "Décimo terceiro salário",
    "02": "Ganho de capital",
    "03": "Ganho de capital em moeda estrangeira — bens e direitos",
    "04": "Ganho de capital na alienação de moeda estrangeira",
    "05": "Ganhos líquidos em renda variável",
    "06": "Rendimentos de aplicações financeiras",
    "07": "Rendimentos recebidos acumuladamente — titular",
    "08": "Décimo terceiro salário — dependentes",
    "09": "Rendimentos recebidos acumuladamente — dependentes",
    "10": "Juros sobre capital próprio",
    "11": "Participação nos lucros e resultados",
    "12": "Outros rendimentos exclusivos",
    "99": "Outros rendimentos exclusivos",
}

CATEGORIAS_RENDA = {
    "trabalho_previdencia": "Trabalho e previdência",
    "societaria": "Societária",
    "financeira": "Financeira",
    "patrimonial": "Patrimonial",
    "indenizatoria": "Indenizatória",
    "atividade_rural": "Atividade rural",
    "tributaria": "Tributária",
    "outras": "Outras",
}
