import pytest
from calculadora.models import InvestmentParams
from calculadora.engine import (
    simulate,
    compare_scenarios,
    cdi_rate_to_annual,
    monthly_rate,
    real_return,
)


# ─── monthly_rate ─────────────────────────────────────────────────────────────

def test_monthly_rate_known_value():
    # 13.75% a.a. deve resultar em ~1.0794% ao mês
    rate = monthly_rate(0.1375)
    assert abs(rate - 0.010794) < 0.000001


def test_monthly_rate_zero():
    assert monthly_rate(0.0) == 0.0


def test_monthly_rate_roundtrip():
    # Converter para mensal e de volta para anual deve preservar o valor
    annual = 0.12
    m = monthly_rate(annual)
    annual_back = (1 + m) ** 12 - 1
    assert abs(annual_back - annual) < 1e-10


# ─── cdi_rate_to_annual ───────────────────────────────────────────────────────

def test_cdi_100_percent():
    # 100% do CDI deve retornar o proprio CDI
    assert cdi_rate_to_annual(0.1375, 1.0) == pytest.approx(0.1375)


def test_cdi_110_percent():
    assert cdi_rate_to_annual(0.1375, 1.10) == pytest.approx(0.15125)


def test_cdi_zero_percentage():
    assert cdi_rate_to_annual(0.1375, 0.0) == 0.0


# ─── simulate ─────────────────────────────────────────────────────────────────

def test_simulate_no_contribution_single_month():
    # R$ 1000 a 1% ao mês (aprox 12.68% a.a.) por 1 mês
    annual = (1.01) ** 12 - 1
    params = InvestmentParams(1000.0, 0.0, annual, 1, "Teste")
    result = simulate(params)

    assert len(result.monthly_data) == 1
    assert result.monthly_data[0].balance == pytest.approx(1010.0, rel=1e-6)
    assert result.monthly_data[0].monthly_yield == pytest.approx(10.0, rel=1e-6)


def test_simulate_correct_number_of_months():
    params = InvestmentParams(5000.0, 0.0, 0.10, 24, "Teste")
    result = simulate(params)
    assert len(result.monthly_data) == 24


def test_simulate_balance_grows_over_time():
    params = InvestmentParams(1000.0, 0.0, 0.12, 12, "Teste")
    result = simulate(params)
    balances = [r.balance for r in result.monthly_data]
    assert all(balances[i] < balances[i + 1] for i in range(len(balances) - 1))


def test_simulate_with_contribution_total_invested():
    # R$ 1000 inicial + R$ 500/mês por 12 meses = R$ 6500 investidos
    params = InvestmentParams(1000.0, 500.0, 0.10, 12, "Teste")
    result = simulate(params)
    # No mês 12: total_invested = 1000 + 500 * 11 = 6500
    assert result.total_invested == pytest.approx(6500.0)


def test_simulate_final_balance_matches_last_month():
    params = InvestmentParams(10000.0, 500.0, 0.1375, 24, "Teste")
    result = simulate(params)
    assert result.final_balance == pytest.approx(result.monthly_data[-1].balance)


def test_simulate_interest_always_positive():
    params = InvestmentParams(1000.0, 100.0, 0.08, 12, "Teste")
    result = simulate(params)
    assert all(r.monthly_yield > 0 for r in result.monthly_data)


def test_simulate_zero_rate_no_interest():
    params = InvestmentParams(1000.0, 0.0, 0.0, 6, "Teste")
    result = simulate(params)
    assert result.total_interest == pytest.approx(0.0, abs=1e-9)
    assert result.final_balance == pytest.approx(1000.0, abs=1e-9)


def test_simulate_accumulated_interest_increases():
    params = InvestmentParams(5000.0, 0.0, 0.12, 12, "Teste")
    result = simulate(params)
    interests = [r.accumulated_interest for r in result.monthly_data]
    assert all(interests[i] < interests[i + 1] for i in range(len(interests) - 1))


# ─── compare_scenarios ────────────────────────────────────────────────────────

def test_compare_higher_rate_yields_more():
    p_low = InvestmentParams(10000.0, 0.0, 0.10, 12, "10%")
    p_high = InvestmentParams(10000.0, 0.0, 0.15, 12, "15%")
    results = compare_scenarios([p_low, p_high])
    assert results[1].final_balance > results[0].final_balance


def test_compare_returns_correct_count():
    params = [
        InvestmentParams(1000.0, 0.0, 0.10, 12, "A"),
        InvestmentParams(1000.0, 0.0, 0.12, 12, "B"),
        InvestmentParams(1000.0, 0.0, 0.14, 12, "C"),
    ]
    results = compare_scenarios(params)
    assert len(results) == 3


def test_compare_preserves_labels():
    params = [
        InvestmentParams(1000.0, 0.0, 0.10, 12, "Cenario A"),
        InvestmentParams(1000.0, 0.0, 0.12, 12, "Cenario B"),
    ]
    results = compare_scenarios(params)
    assert results[0].params.label == "Cenario A"
    assert results[1].params.label == "Cenario B"


# ─── real_return ──────────────────────────────────────────────────────────────

def test_real_return_formula_fisher():
    # nominal 13.75%, IPCA 4.87% -> real ~8.47% (formula de Fisher)
    rr = real_return(0.1375, 0.0487)
    assert abs(rr - 0.0847) < 0.001


def test_real_return_zero_inflation():
    # sem inflacao, retorno real == nominal
    assert real_return(0.12, 0.0) == pytest.approx(0.12)


def test_real_return_inflation_equals_nominal():
    # inflacao igual ao nominal -> retorno real zero
    assert real_return(0.10, 0.10) == pytest.approx(0.0, abs=1e-10)


def test_real_return_inflation_above_nominal():
    # inflacao acima do nominal -> retorno real negativo
    assert real_return(0.05, 0.10) < 0
