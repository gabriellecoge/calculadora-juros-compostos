import pandas as pd
from tabulate import tabulate
from .models import SimulationResult


def fmt_currency(value: float) -> str:
    """Formata valor como moeda brasileira. Ex: 1234.56 -> 'R$ 1.234,56'"""
    formatted = f"{value:_.2f}".replace(".", ",").replace("_", ".")
    return f"R$ {formatted}"


def fmt_percentage(value: float, decimals: int = 2) -> str:
    """Formata decimal como percentual. Ex: 0.1375 -> '13,75%'"""
    return f"{value * 100:.{decimals}f}%".replace(".", ",")


def result_to_dataframe(result: SimulationResult) -> pd.DataFrame:
    """Converte SimulationResult em DataFrame pandas com valores formatados."""
    rows = []
    for r in result.monthly_data:
        rows.append({
            "Mes": r.month,
            "Saldo": fmt_currency(r.balance),
            "Rendimento do Mes": fmt_currency(r.monthly_yield),
            "Total Investido": fmt_currency(r.total_invested),
            "Juros Acumulados": fmt_currency(r.accumulated_interest),
        })
    return pd.DataFrame(rows)


def print_monthly_table(result: SimulationResult) -> None:
    """Imprime tabela mês a mês no terminal."""
    df = result_to_dataframe(result)
    print(f"\n  Evolucao Mensal - {result.params.label}")
    print(tabulate(df, headers="keys", tablefmt="grid", showindex=False))


def print_summary(results: list) -> None:
    """Imprime tabela resumo comparando todos os cenários."""
    rows = []
    for r in results:
        rows.append({
            "Cenario": r.params.label,
            "Prazo": f"{r.params.periods} meses",
            "Total Investido": fmt_currency(r.total_invested),
            "Saldo Final": fmt_currency(r.final_balance),
            "Juros Ganhos": fmt_currency(r.total_interest),
            "Rentabilidade": fmt_percentage(r.total_interest / r.total_invested),
        })
    df = pd.DataFrame(rows)
    print("\n  Resumo Comparativo")
    print(tabulate(df, headers="keys", tablefmt="grid", showindex=False))
