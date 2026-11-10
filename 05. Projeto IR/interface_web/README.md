# Leitor de IR — V4 AGRO

Aplicação Streamlit para leitura de PDFs autorizados de declaração de IRPF, com resumo individual, consolidado Excel e exportação PowerPoint.

## Novidades da V4

- Seção **AGRO** expandida.
- Mapeamento dos códigos de atividade rural:
  - 10 agricultura;
  - 11 pecuária;
  - 12 extração/exploração vegetal e animal;
  - 13 apicultura, avicultura, piscicultura etc.;
  - 14 pequenos animais;
  - 15 pesca in natura;
  - 16 transformação de produtos agrícolas/pecuários;
  - 17 cultivo de florestas;
  - 99 outras.
- Mapeamento dos códigos de bens da atividade rural.
- Totalizadores AGRO fora da aba AGRO e dentro da aba AGRO.
- Totalizador de dívidas rurais por credor, identificando **Banco**, **Consórcio** ou **Outros** a partir da discriminação.
- Exportação de PowerPoint com as tabelas principais:
  - Bens por grupo;
  - Bens por código;
  - Dívidas;
  - AGRO Participações;
  - AGRO Receitas e Despesas;
  - AGRO Rebanho;
  - AGRO Bens por código;
  - AGRO Dívidas por credor.
- Exportação Excel mantém a opção de incluir ou não as discriminações detalhadas.

## Instalação

```bash
python -m venv .venv
```

Windows:

```bash
.venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

Ou execute:

```text
iniciar.bat
```

## Testes

```bash
set PYTHONPATH=.
pytest
```

Linux/macOS:

```bash
PYTHONPATH=. pytest
```

## Segurança

Os PDFs são processados em memória. Evite salvar ou registrar em logs CPF completo, endereço, telefone, contas bancárias, número de recibo ou texto integral do PDF.

## Dashboard V5

A aba principal **Dashboard** reúne indicadores financeiros e mantém dois
agrupamentos separados de credores:

- dívidas da pessoa física por banco, consórcio ou credor;
- dívidas vinculadas à atividade rural por banco, consórcio ou credor.

Também exibe patrimônio líquido, endividamento, renda mensal, receita e margem
operacional rural e uma visão ampliada PF + AGRO. A visão ampliada deve ser
conferida para evitar dupla contagem quando o mesmo item aparecer em fichas
patrimoniais distintas.
