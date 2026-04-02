# Calculadora de Juros Compostos x Investimento CDI

## Objetivo

Construir uma calculadora financeira em Python que permita simular e comparar investimentos com juros compostos, incluindo opção de rentabilidade atrelada ao CDI.

---

## Funcionalidades Requeridas

### Entradas do Usuário
- Valor inicial investido (principal)
- Aporte mensal (opcional, padrão = 0)
- Período em meses
- Modo de cálculo:
  - **Modo 1** — Taxa fixa (informar % ao mês ou ao ano)
  - **Modo 2** — % do CDI (informar CDI atual + rentabilidade, ex: 110% do CDI)
  - **Modo 3** — Comparação entre dois cenários simultaneamente

### Cálculos
- Juros compostos mês a mês com aportes mensais
- Conversão automática de taxa mensal para anual (capitalização composta)
- Conversão de % do CDI para taxa anual equivalente
- Suporte a múltiplos cenários para comparação

### Saídas
- Tabela mês a mês com colunas:
  - Mês | Saldo | Rendimento do Mês | Total Investido | Juros Acumulados
- Gráfico de evolução do saldo ao longo do tempo
- Linha de referência do total investido (sem juros) no gráfico
- Tabela resumo comparativa entre cenários (quando Modo 3)

---

## Estrutura de Arquivos

```
projetoclaudecoude/
├── calculadora/
│   ├── __init__.py
│   ├── models.py         # dataclasses: InvestmentParams, MonthlyResult, SimulationResult
│   ├── engine.py         # lógica de cálculo (juros compostos, CDI)
│   └── formatters.py     # formatação de moeda, percentual, DataFrame pandas
├── ui/
│   ├── __init__.py
│   ├── terminal.py       # interface interativa no terminal (input/output)
│   └── charts.py         # gráficos matplotlib
├── main.py               # ponto de entrada
├── requirements.txt      # dependências Python
└── REQUISITOS.md         # este arquivo
```

**Princípio de arquitetura:** o pacote `calculadora/` nunca importa bibliotecas de UI (`matplotlib`, `input`, `streamlit`). Toda lógica de negócio é pura e reutilizável por qualquer interface.

---

## Modelos de Dados

```python
@dataclass
class InvestmentParams:
    principal: float              # Valor inicial
    monthly_contribution: float   # Aporte mensal
    annual_rate: float            # Taxa anual decimal (ex: 0.1375 para 13.75%)
    periods: int                  # Número de meses
    label: str                    # Nome do cenário (ex: "110% CDI")

@dataclass
class MonthlyResult:
    month: int
    balance: float
    monthly_yield: float
    total_invested: float
    accumulated_interest: float

@dataclass
class SimulationResult:
    params: InvestmentParams
    monthly_data: list[MonthlyResult]
    final_balance: float
    total_invested: float
    total_interest: float
```

---

## Regras de Negócio

- Taxa mensal → anual: `(1 + r_mensal)^12 - 1` (nunca multiplicação simples por 12)
- % do CDI → taxa anual: `cdi_anual * percentual_cdi` (multiplicação direta)
- Convenção de aportes: o aporte mensal entra no final de cada mês, antes do cálculo dos juros
- Formatação monetária em pt-BR (`R$ 1.234,56`) implementada manualmente para compatibilidade com Windows

---

## Dependências

```
pandas>=2.0.0
matplotlib>=3.7.0
tabulate>=0.9.0
```

Instalação: `pip install -r requirements.txt`

---

## Ordem de Implementação

| Passo | Arquivo | Motivo |
|-------|---------|--------|
| 1 | `calculadora/models.py` | Sem dependências, define contratos entre módulos |
| 2 | `calculadora/engine.py` | Pode ser testado sem UI |
| 3 | `calculadora/formatters.py` | Depende de models + pandas |
| 4 | `ui/terminal.py` | Usa engine + formatters |
| 5 | `ui/charts.py` | Adiciona matplotlib por último |
| 6 | `main.py` | Integração final (< 10 linhas) |

---

## Evoluções Futuras Planejadas

| Versão | Interface | Arquivos novos | Reaproveitamento |
|--------|-----------|---------------|-----------------|
| **v1** | Terminal (CLI) | `ui/terminal.py`, `ui/charts.py` | — |
| **v2** | Excel | `ui/excel_exporter.py` + openpyxl | engine + formatters inteiros |
| **v3** | Web (Streamlit) | `ui/streamlit_app.py` | engine + models inteiros |
| **v4** | Desktop (Tkinter/PyQt) | `ui/desktop_app.py` | engine em thread separada |
