import matplotlib.pyplot as plt
import matplotlib.ticker as mticker


def _fmt_reais(value: float, _pos=None) -> str:
    """Formata eixo Y como R$ mil/milhão."""
    if value >= 1_000_000:
        return f"R$ {value/1_000_000:.1f}M"
    if value >= 1_000:
        return f"R$ {value/1_000:.0f}K"
    return f"R$ {value:.0f}"


def plot_balance_evolution(results: list) -> None:
    """
    Gráfico de linha: evolução do saldo ao longo dos meses.
    Uma linha por cenário + linha pontilhada do total investido (sem juros).
    """
    fig, ax = plt.subplots(figsize=(11, 6))
    fig.patch.set_facecolor("#0f1117")
    ax.set_facecolor("#1a1d27")

    colors = ["#00d4ff", "#ff6b6b", "#51cf66", "#ffd43b", "#cc5de8"]

    for i, result in enumerate(results):
        months = [r.month for r in result.monthly_data]
        balances = [r.balance for r in result.monthly_data]
        color = colors[i % len(colors)]
        ax.plot(months, balances, label=result.params.label, color=color, linewidth=2.5)

    # Linha de referência: total investido (sem juros) — usa o primeiro resultado
    invested = [r.total_invested for r in results[0].monthly_data]
    ax.plot(months, invested, label="Total Investido", color="#aaaaaa",
            linewidth=1.5, linestyle="--", alpha=0.7)

    ax.set_title("Evolução do Investimento", color="white", fontsize=15, pad=14)
    ax.set_xlabel("Meses", color="#aaaaaa", fontsize=11)
    ax.set_ylabel("Saldo", color="#aaaaaa", fontsize=11)
    ax.tick_params(colors="#aaaaaa")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(_fmt_reais))

    for spine in ax.spines.values():
        spine.set_edgecolor("#333344")

    ax.legend(facecolor="#1a1d27", edgecolor="#333344", labelcolor="white", fontsize=10)
    ax.grid(color="#2a2d3a", linestyle="--", linewidth=0.6, alpha=0.8)

    plt.tight_layout()
    plt.show()


def plot_interest_comparison(results: list) -> None:
    """
    Gráfico de barras: comparação de juros ganhos entre cenários.
    """
    if len(results) < 2:
        return  # Só faz sentido com mais de um cenário

    fig, ax = plt.subplots(figsize=(8, 5))
    fig.patch.set_facecolor("#0f1117")
    ax.set_facecolor("#1a1d27")

    labels = [r.params.label for r in results]
    interests = [r.total_interest for r in results]
    invested = [r.total_invested for r in results]
    colors = ["#00d4ff", "#ff6b6b", "#51cf66", "#ffd43b"]

    x = range(len(labels))
    width = 0.35

    bars1 = ax.bar([v - width / 2 for v in x], invested, width,
                   label="Total Investido", color="#555566")
    bars2 = ax.bar([v + width / 2 for v in x], interests, width,
                   label="Juros Ganhos", color=[colors[i % len(colors)] for i in x])

    ax.set_title("Comparativo de Rentabilidade", color="white", fontsize=14, pad=14)
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels, color="#aaaaaa", fontsize=10)
    ax.tick_params(colors="#aaaaaa")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(_fmt_reais))

    for spine in ax.spines.values():
        spine.set_edgecolor("#333344")

    ax.legend(facecolor="#1a1d27", edgecolor="#333344", labelcolor="white", fontsize=10)
    ax.grid(axis="y", color="#2a2d3a", linestyle="--", linewidth=0.6, alpha=0.8)

    plt.tight_layout()
    plt.show()
