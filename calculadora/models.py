from dataclasses import dataclass, field


@dataclass
class InvestmentParams:
    principal: float              # Valor inicial investido
    monthly_contribution: float   # Aporte mensal (0 se nenhum)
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
    monthly_data: list = field(default_factory=list)  # list[MonthlyResult]
    final_balance: float = 0.0
    total_invested: float = 0.0
    total_interest: float = 0.0
