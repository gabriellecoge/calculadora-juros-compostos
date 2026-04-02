from .models import InvestmentParams, MonthlyResult, SimulationResult


def cdi_rate_to_annual(cdi_annual: float, cdi_percentage: float) -> float:
    """
    Converte percentual do CDI em taxa anual equivalente.
    Ex: CDI de 13.75% a.a. com 110% de rentabilidade -> 15.125% a.a.

    cdi_annual: taxa anual do CDI em decimal (ex: 0.1375)
    cdi_percentage: percentual do CDI em decimal (ex: 1.10 para 110%)
    """
    return cdi_annual * cdi_percentage


def monthly_rate(annual_rate: float) -> float:
    """Converte taxa anual para mensal via capitalização composta."""
    return (1 + annual_rate) ** (1 / 12) - 1


def simulate(params: InvestmentParams) -> SimulationResult:
    """
    Simula investimento mês a mês com juros compostos e aportes mensais.

    Convenção: o aporte entra no início do mês, antes do cálculo dos juros.
    Isso é equivalente a aportes no final do mês anterior.
    """
    rate_m = monthly_rate(params.annual_rate)
    balance = params.principal
    monthly_data = []

    for month in range(1, params.periods + 1):
        # Aporte entra antes dos juros (exceto no mês 1, onde o principal já está)
        if month > 1:
            balance += params.monthly_contribution

        yield_amount = balance * rate_m
        balance += yield_amount

        total_invested = params.principal + params.monthly_contribution * (month - 1)
        accumulated_interest = balance - total_invested

        monthly_data.append(MonthlyResult(
            month=month,
            balance=balance,
            monthly_yield=yield_amount,
            total_invested=total_invested,
            accumulated_interest=accumulated_interest,
        ))

    final = monthly_data[-1]
    return SimulationResult(
        params=params,
        monthly_data=monthly_data,
        final_balance=final.balance,
        total_invested=final.total_invested,
        total_interest=final.accumulated_interest,
    )


def compare_scenarios(params_list: list) -> list:
    """Executa simulate() para cada cenário e retorna lista de SimulationResult."""
    return [simulate(p) for p in params_list]


def real_return(nominal_annual: float, ipca_annual: float) -> float:
    """
    Calcula o retorno real descontando a inflacao (formula de Fisher).
    Ex: nominal 13.75%, IPCA 4.87% -> retorno real ~8.47%

    nominal_annual: taxa nominal anual em decimal
    ipca_annual:    IPCA anual acumulado em decimal
    """
    return (1 + nominal_annual) / (1 + ipca_annual) - 1
