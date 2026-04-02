import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import streamlit as st
import plotly.graph_objects as go
from calculadora.models import InvestmentParams
from calculadora.engine import compare_scenarios, cdi_rate_to_annual
from calculadora.formatters import fmt_currency, fmt_percentage, result_to_dataframe
from calculadora.engine import real_return
from calculadora.cdi_fetcher import fetch_cdi, fetch_ipca

st.set_page_config(
    page_title="Calculadora de Juros Compostos",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded",
)

COLORS = ["#00d4ff", "#ff6b6b", "#51cf66", "#ffd43b", "#cc5de8"]
DARK_BG = "#0f1117"
PANEL_BG = "#1a1d27"
GRID_COLOR = "#2a2d3a"


# ─── CDI ao vivo ──────────────────────────────────────────────────────────────

@st.cache_data(ttl=3600)
def get_live_cdi() -> dict:
    return fetch_cdi()


@st.cache_data(ttl=3600)
def get_live_ipca() -> dict:
    return fetch_ipca()


def render_cdi_badge(cdi_data: dict):
    """Exibe badge de status do CDI ao vivo."""
    if cdi_data["error"]:
        st.warning(f"CDI ao vivo indisponivel: {cdi_data['error']}")
    elif cdi_data["from_cache"]:
        st.caption(f"CDI: **{cdi_data['annual_rate'] * 100:.2f}% a.a.** "
                   f"(cache — ref. {cdi_data['reference_date']})")
    else:
        st.success(f"CDI atualizado: **{cdi_data['annual_rate'] * 100:.2f}% a.a.** "
                   f"— ref. {cdi_data['reference_date']} (Banco Central)")


# ─── Gráficos ─────────────────────────────────────────────────────────────────

def build_line_chart(results: list) -> go.Figure:
    fig = go.Figure()

    for i, result in enumerate(results):
        months = [r.month for r in result.monthly_data]
        balances = [r.balance for r in result.monthly_data]
        hover = [fmt_currency(b) for b in balances]

        fig.add_trace(go.Scatter(
            x=months, y=balances,
            mode="lines",
            name=result.params.label,
            line=dict(color=COLORS[i % len(COLORS)], width=2.5),
            hovertemplate="Mes %{x}<br>Saldo: %{customdata}<extra></extra>",
            customdata=hover,
        ))

    ref = results[0].monthly_data
    fig.add_trace(go.Scatter(
        x=[r.month for r in ref],
        y=[r.total_invested for r in ref],
        mode="lines",
        name="Total Investido",
        line=dict(color="#aaaaaa", width=1.5, dash="dash"),
        opacity=0.7,
        hovertemplate="Mes %{x}<br>Investido: %{customdata}<extra></extra>",
        customdata=[fmt_currency(r.total_invested) for r in ref],
    ))

    fig.update_layout(
        paper_bgcolor=DARK_BG,
        plot_bgcolor=PANEL_BG,
        font_color="#aaaaaa",
        title=dict(text="Evolucao do Saldo", font=dict(size=16, color="white")),
        xaxis=dict(title="Meses", gridcolor=GRID_COLOR, showgrid=True),
        yaxis=dict(title="Saldo (R$)", gridcolor=GRID_COLOR, showgrid=True,
                   tickprefix="R$ ", separatethousands=True),
        hovermode="x unified",
        legend=dict(bgcolor=PANEL_BG, bordercolor="#333344", font=dict(color="white")),
        margin=dict(l=60, r=20, t=50, b=50),
    )
    return fig


def build_bar_chart(results: list) -> go.Figure:
    labels = [r.params.label for r in results]
    invested = [r.total_invested for r in results]
    interests = [r.total_interest for r in results]

    fig = go.Figure(data=[
        go.Bar(
            name="Total Investido",
            x=labels, y=invested,
            marker_color="#555566",
            text=[fmt_currency(v) for v in invested],
            textposition="outside",
            textfont=dict(color="#aaaaaa"),
        ),
        go.Bar(
            name="Juros Ganhos",
            x=labels, y=interests,
            marker_color=[COLORS[i % len(COLORS)] for i in range(len(labels))],
            text=[fmt_currency(v) for v in interests],
            textposition="outside",
            textfont=dict(color="white"),
        ),
    ])

    fig.update_layout(
        barmode="group",
        paper_bgcolor=DARK_BG,
        plot_bgcolor=PANEL_BG,
        font_color="#aaaaaa",
        title=dict(text="Comparativo de Rentabilidade", font=dict(size=16, color="white")),
        yaxis=dict(gridcolor=GRID_COLOR, tickprefix="R$ ", separatethousands=True),
        legend=dict(bgcolor=PANEL_BG, bordercolor="#333344", font=dict(color="white")),
        margin=dict(l=60, r=20, t=50, b=50),
    )
    return fig


# ─── Inputs reutilizáveis ──────────────────────────────────────────────────────

def render_base_inputs(prefix: str = ""):
    principal = st.number_input(
        "Valor Inicial (R$)", min_value=0.01, value=10000.0,
        step=500.0, format="%.2f", key=f"{prefix}principal",
    )
    aporte = st.number_input(
        "Aporte Mensal (R$)", min_value=0.0, value=500.0,
        step=100.0, format="%.2f", key=f"{prefix}aporte",
    )
    periods = st.number_input(
        "Periodo (meses)", min_value=1, max_value=600,
        value=24, step=1, key=f"{prefix}periods",
    )
    return principal, aporte, int(periods)


def render_rate_inputs(prefix: str = "", tipo: str = "Taxa Fixa",
                       cdi_data: dict = None) -> tuple:
    """Retorna (annual_rate, label)."""
    if tipo == "Taxa Fixa":
        taxa_pct = st.number_input(
            "Taxa anual (%)", min_value=0.01, value=12.0,
            step=0.25, format="%.2f", key=f"{prefix}taxa",
        )
        return taxa_pct / 100, f"Taxa Fixa {taxa_pct:.2f}%"
    else:
        # Preenche com CDI ao vivo se disponível
        default_cdi = 13.75
        if cdi_data and not cdi_data["error"] and cdi_data["annual_rate"]:
            default_cdi = round(cdi_data["annual_rate"] * 100, 2)

        cdi_pct = st.number_input(
            "Taxa CDI atual (% a.a.)", min_value=0.01, value=default_cdi,
            step=0.25, format="%.2f", key=f"{prefix}cdi_taxa",
        )
        rentab = st.number_input(
            "Rentabilidade (% do CDI)", min_value=1.0, value=100.0,
            step=5.0, format="%.1f", key=f"{prefix}cdi_rentab",
        )
        annual_rate = cdi_rate_to_annual(cdi_pct / 100, rentab / 100)
        st.caption(f"Taxa efetiva: **{annual_rate * 100:.4f}% a.a.**")
        return annual_rate, f"{rentab:.0f}% do CDI"


# ─── Métricas ─────────────────────────────────────────────────────────────────

def render_metrics(results: list, ipca_data: dict = None):
    ipca_rate = ipca_data["annual_rate"] if ipca_data and not ipca_data["error"] else None

    if len(results) == 1:
        r = results[0]
        cols = st.columns(4) if ipca_rate else st.columns(3)
        cols[0].metric("Saldo Final", fmt_currency(r.final_balance))
        cols[1].metric("Juros Ganhos", fmt_currency(r.total_interest))
        cols[2].metric("Rentabilidade Nominal",
                       fmt_percentage(r.total_interest / r.total_invested))
        if ipca_rate:
            rr = real_return(r.params.annual_rate, ipca_rate)
            cols[3].metric(
                "Retorno Real",
                fmt_percentage(rr),
                help=f"Descontando IPCA de {fmt_percentage(ipca_rate)} (12 meses)",
            )
    else:
        cols = st.columns(len(results))
        for i, r in enumerate(results):
            with cols[i]:
                st.markdown(f"**{r.params.label}**")
                st.metric("Saldo Final", fmt_currency(r.final_balance))
                st.metric("Juros Ganhos", fmt_currency(r.total_interest))
                st.metric("Rentabilidade Nominal",
                          fmt_percentage(r.total_interest / r.total_invested))
                if ipca_rate:
                    rr = real_return(r.params.annual_rate, ipca_rate)
                    st.metric(
                        "Retorno Real",
                        fmt_percentage(rr),
                        help=f"Descontando IPCA de {fmt_percentage(ipca_rate)}",
                    )


# ─── UI Principal ──────────────────────────────────────────────────────────────

def main():
    st.title("Calculadora de Juros Compostos / CDI")

    # Busca indicadores ao vivo uma vez por sessao
    cdi_data = get_live_cdi()
    ipca_data = get_live_ipca()

    with st.sidebar:
        st.header("Parametros")

        # Badge CDI ao vivo no topo da sidebar
        render_cdi_badge(cdi_data)
        if ipca_data and not ipca_data["error"]:
            st.caption(f"IPCA 12m: **{ipca_data['annual_rate'] * 100:.2f}%** "
                       f"(ref. {ipca_data['reference_date']})")
        if not cdi_data["error"]:
            if st.button("Atualizar CDI / IPCA", use_container_width=True):
                st.cache_data.clear()
                st.rerun()

        st.divider()

        modo = st.radio(
            "Modo de calculo",
            options=["Taxa Fixa", "% do CDI", "Comparar dois cenarios"],
            index=0,
        )

        st.divider()

        if modo == "Taxa Fixa":
            principal, aporte, periods = render_base_inputs()
            st.divider()
            annual_rate, label = render_rate_inputs(tipo="Taxa Fixa",
                                                    cdi_data=cdi_data)
            params_list = [InvestmentParams(principal, aporte, annual_rate,
                                            periods, label)]

        elif modo == "% do CDI":
            principal, aporte, periods = render_base_inputs()
            st.divider()
            annual_rate, label = render_rate_inputs(tipo="% do CDI",
                                                    cdi_data=cdi_data)
            params_list = [InvestmentParams(principal, aporte, annual_rate,
                                            periods, label)]

        else:
            st.subheader("Cenario A")
            tipo_a = st.selectbox("Tipo", ["Taxa Fixa", "% do CDI"], key="tipo_a")
            principal_a, aporte_a, periods_a = render_base_inputs("a_")
            annual_rate_a, label_a = render_rate_inputs("a_", tipo_a, cdi_data)
            params_a = InvestmentParams(principal_a, aporte_a, annual_rate_a,
                                        periods_a, label_a)

            st.divider()
            st.subheader("Cenario B")
            tipo_b = st.selectbox("Tipo", ["Taxa Fixa", "% do CDI"], key="tipo_b")
            principal_b, aporte_b, periods_b = render_base_inputs("b_")
            annual_rate_b, label_b = render_rate_inputs("b_", tipo_b, cdi_data)
            params_b = InvestmentParams(principal_b, aporte_b, annual_rate_b,
                                        periods_b, label_b)

            params_list = [params_a, params_b]

        st.divider()
        calcular = st.button("Calcular", type="primary", use_container_width=True)

    # ── Área principal ─────────────────────────────────────────────────────────
    if not calcular:
        st.info("Configure os parametros na barra lateral e clique em **Calcular**.")
        return

    results = compare_scenarios(params_list)

    render_metrics(results, ipca_data)
    st.divider()

    st.plotly_chart(build_line_chart(results), use_container_width=True)

    if len(results) > 1:
        st.plotly_chart(build_bar_chart(results), use_container_width=True)

    with st.expander("Ver tabela mes a mes", expanded=False):
        for result in results:
            if len(results) > 1:
                st.subheader(result.params.label)
            df = result_to_dataframe(result)
            st.dataframe(df, use_container_width=True, hide_index=True)


if __name__ == "__main__":
    main()
