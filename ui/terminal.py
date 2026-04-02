import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from calculadora.models import InvestmentParams
from calculadora.engine import cdi_rate_to_annual, compare_scenarios
from calculadora.formatters import print_monthly_table, print_summary
from calculadora.cdi_fetcher import fetch_cdi
from ui.charts import plot_balance_evolution, plot_interest_comparison

DIVIDER = "-" * 52


def ask_float(prompt: str, min_val: float = 0.0) -> float:
    """Solicita um número decimal válido maior ou igual a min_val."""
    while True:
        try:
            value = float(input(f"  {prompt}: ").replace(",", "."))
            if value < min_val:
                print(f"  ! Valor deve ser >= {min_val}. Tente novamente.")
            else:
                return value
        except ValueError:
            print("  ! Entrada inválida. Digite um número.")


def ask_int(prompt: str, min_val: int = 1) -> int:
    """Solicita um número inteiro válido maior ou igual a min_val."""
    while True:
        try:
            value = int(input(f"  {prompt}: "))
            if value < min_val:
                print(f"  ! Valor deve ser >= {min_val}. Tente novamente.")
            else:
                return value
        except ValueError:
            print("  ! Entrada inválida. Digite um número inteiro.")


def ask_optional_float(prompt: str, default: float = 0.0) -> float:
    """Retorna default se o usuário pressionar Enter sem digitar."""
    raw = input(f"  {prompt} [Enter = {default}]: ").strip()
    if not raw:
        return default
    try:
        return float(raw.replace(",", "."))
    except ValueError:
        print(f"  ! Entrada inválida, usando {default}.")
        return default


def ask_rate(prompt: str) -> float:
    """
    Solicita uma taxa percentual e pergunta se é mensal ou anual.
    Retorna sempre como taxa anual em decimal.
    """
    rate_pct = ask_float(prompt)
    print("  Essa taxa é:")
    print("    [1] Ao mês")
    print("    [2] Ao ano")
    while True:
        choice = input("  Escolha (1 ou 2): ").strip()
        if choice == "1":
            rate_monthly = rate_pct / 100
            rate_annual = (1 + rate_monthly) ** 12 - 1
            print(f"  -> Taxa anual equivalente: {rate_annual * 100:.4f}% a.a.")
            return rate_annual
        elif choice == "2":
            return rate_pct / 100
        else:
            print("  ! Digite 1 ou 2.")


def collect_base_params(label: str) -> tuple:
    """Coleta principal, aporte e período. Retorna (principal, aporte, períodos)."""
    print(f"\n  {DIVIDER}")
    print(f"  Cenário: {label}")
    print(f"  {DIVIDER}")
    principal = ask_float("Valor inicial (R$)", min_val=0.01)
    aporte = ask_optional_float("Aporte mensal (R$)")
    periods = ask_int("Período (meses)", min_val=1)
    return principal, aporte, periods


def collect_fixed_rate_params(label: str = "Taxa Fixa") -> InvestmentParams:
    """Modo 1: taxa fixa informada pelo usuário."""
    principal, aporte, periods = collect_base_params(label)
    print(f"\n  Taxa de juros ({label})")
    annual_rate = ask_rate("Taxa (%)")
    return InvestmentParams(principal, aporte, annual_rate, periods, label)


def collect_cdi_params(label: str = None) -> InvestmentParams:
    """Modo 2: rentabilidade atrelada ao CDI."""
    cdi_label = label or "CDI"
    principal, aporte, periods = collect_base_params(cdi_label)

    print("\n  CDI")

    # Tenta buscar CDI ao vivo do Banco Central
    print("  Buscando taxa CDI no Banco Central...", end=" ", flush=True)
    cdi_data = fetch_cdi()
    if cdi_data["error"]:
        print(f"falhou ({cdi_data['error']})")
        cdi_annual_pct = ask_float("Taxa CDI atual (% ao ano, ex: 13.75)")
    else:
        live_pct = round(cdi_data["annual_rate"] * 100, 2)
        src = "cache" if cdi_data["from_cache"] else f"ref. {cdi_data['reference_date']}"
        print(f"OK  -> {live_pct:.2f}% a.a. ({src})")
        raw = input(f"  Taxa CDI (% ao ano) [Enter = {live_pct}]: ").strip()
        cdi_annual_pct = float(raw.replace(",", ".")) if raw else live_pct

    cdi_pct = ask_float("Rentabilidade (% do CDI, ex: 110 para 110% do CDI)", min_val=0.01)

    annual_rate = cdi_rate_to_annual(cdi_annual_pct / 100, cdi_pct / 100)
    effective_label = label or f"{cdi_pct:.0f}% do CDI"
    print(f"  -> Taxa anual efetiva: {annual_rate * 100:.4f}% a.a.")

    return InvestmentParams(principal, aporte, annual_rate, periods, effective_label)


def choose_mode() -> int:
    """Exibe menu de modo e retorna a escolha (1, 2 ou 3)."""
    print(f"\n  {DIVIDER}")
    print("  Modo de cálculo:")
    print("    [1] Taxa fixa")
    print("    [2] Percentual do CDI")
    print("    [3] Comparar dois cenários")
    print(f"  {DIVIDER}")
    while True:
        choice = input("  Escolha (1, 2 ou 3): ").strip()
        if choice in ("1", "2", "3"):
            return int(choice)
        print("  ! Digite 1, 2 ou 3.")


def ask_show_monthly() -> bool:
    """Pergunta se o usuário quer ver a tabela mês a mês."""
    ans = input("\n  Exibir tabela mês a mês? (s/N): ").strip().lower()
    return ans == "s"


def run_terminal_ui() -> None:
    print("\n" + "=" * 52)
    print("   CALCULADORA DE JUROS COMPOSTOS / CDI")
    print("=" * 52)

    mode = choose_mode()

    if mode == 1:
        params_list = [collect_fixed_rate_params("Investimento")]

    elif mode == 2:
        params_list = [collect_cdi_params()]

    else:  # mode == 3
        print("\n  Configure o Cenário A:")
        print("    [1] Taxa fixa   [2] % do CDI")
        tipo_a = input("  Tipo do Cenário A (1 ou 2): ").strip()
        params_a = collect_fixed_rate_params("Cenário A") if tipo_a == "1" else collect_cdi_params("Cenário A")

        print("\n  Configure o Cenário B:")
        print("    [1] Taxa fixa   [2] % do CDI")
        tipo_b = input("  Tipo do Cenário B (1 ou 2): ").strip()
        params_b = collect_fixed_rate_params("Cenário B") if tipo_b == "1" else collect_cdi_params("Cenário B")

        params_list = [params_a, params_b]

    results = compare_scenarios(params_list)

    # Tabela mês a mês (opcional)
    if ask_show_monthly():
        for result in results:
            print_monthly_table(result)

    # Resumo
    print_summary(results)

    # Gráficos
    plot_balance_evolution(results)
    if len(results) > 1:
        plot_interest_comparison(results)
