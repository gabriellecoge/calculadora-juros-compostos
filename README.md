# Calculadora de Juros Compostos / CDI

Simulador financeiro para calcular e comparar investimentos com juros compostos, com suporte a rentabilidade atrelada ao CDI.

## Funcionalidades

- Simulação com **taxa fixa** (mensal ou anual)
- Simulação com **% do CDI** (ex: 110% do CDI)
- **Comparação de dois cenários** lado a lado
- Tabela mês a mês: saldo, rendimento, total investido, juros acumulados
- Gráfico interativo de evolução do saldo
- Gráfico comparativo de rentabilidade

## Interfaces disponíveis

| Interface | Como rodar |
|-----------|-----------|
| Web (Streamlit) | `python -m streamlit run ui/streamlit_app.py` |
| Terminal (CLI) | `python main.py` |

## Instalação

```bash
pip install -r requirements.txt
```

## Interface Web

```bash
python -m streamlit run ui/streamlit_app.py
```

Acesse **http://localhost:8501** no navegador.

![Sidebar com parâmetros, gráficos interativos e tabela mês a mês](https://placeholder)

## Terminal

```bash
python main.py
```

Fluxo interativo com perguntas, tabela formatada e gráficos matplotlib.

## Estrutura do Projeto

```
.
├── calculadora/
│   ├── models.py       # Dataclasses: InvestmentParams, MonthlyResult, SimulationResult
│   ├── engine.py       # Cálculos: juros compostos, conversão CDI
│   └── formatters.py   # Formatação R$, tabelas pandas
├── ui/
│   ├── streamlit_app.py  # Interface web (Streamlit + Plotly)
│   ├── terminal.py       # Interface CLI interativa
│   └── charts.py         # Gráficos matplotlib (usado pelo terminal)
├── main.py             # Ponto de entrada CLI
├── requirements.txt
└── REQUISITOS.md       # Especificação completa do projeto
```

## Dependências

- [pandas](https://pandas.pydata.org/) — manipulação de dados
- [matplotlib](https://matplotlib.org/) — gráficos no terminal
- [tabulate](https://github.com/astanin/python-tabulate) — tabelas no terminal
- [streamlit](https://streamlit.io/) — interface web
- [plotly](https://plotly.com/python/) — gráficos interativos na web

## Exemplo de uso (Web)

1. Selecione o modo: **% do CDI**
2. Informe: R$ 10.000 inicial, R$ 500/mês, 24 meses, CDI 13,75%, rentabilidade 110%
3. Clique em **Calcular**

Resultado esperado: saldo final ~R$ 26.500 com ~R$ 2.500 em juros.

## Evoluções Planejadas

- [ ] Exportação para Excel (openpyxl)
- [ ] Interface desktop (Tkinter/PyQt)
- [ ] Simulação de imposto de renda (tabela regressiva)
- [ ] Comparação com poupança automática
