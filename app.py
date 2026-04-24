"""
app.py — Interfaz Streamlit para el AB Testing Framework
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker

from ab_testing import ABTest

st.set_page_config(
    page_title="A/B Testing Framework · DatabyFede",
    page_icon="🧪",
    layout="wide"
)

st.markdown("""
<style>
    .verdict-ok  { background:#D1FAE5; border-left:4px solid #16A34A;
                   padding:1rem; border-radius:6px; font-size:1.1rem; font-weight:600; }
    .verdict-no  { background:#FEE2E2; border-left:4px solid #DC2626;
                   padding:1rem; border-radius:6px; font-size:1.1rem; font-weight:600; }
    .metric-card { background:#F8FAFC; border:1px solid #E2E8F0;
                   border-radius:8px; padding:0.8rem 1rem; text-align:center; }
    .metric-val  { font-size:1.8rem; font-weight:700; color:#1E40AF; }
    .metric-lbl  { font-size:0.8rem; color:#64748B; }
</style>
""", unsafe_allow_html=True)

st.title("🧪 A/B Testing Framework")
st.caption("Diseñá, simulá y analizá tests A/B con rigor estadístico.")
st.divider()

# ── TABS ──
tab1, tab2, tab3, tab4 = st.tabs([
    "📐 Diseño del test",
    "📊 Análisis de resultados",
    "🔍 Sensibilidad",
    "⚠️ Peek Problem"
])

# ──────────────────────────────────────────────
# TAB 1 — DISEÑO
# ──────────────────────────────────────────────
with tab1:
    st.markdown("### ¿Cuántos usuarios necesito?")
    st.caption("Calculá el tamaño de muestra antes de lanzar el test.")

    col1, col2 = st.columns(2)
    with col1:
        control_rate = st.slider("Tasa de conversión actual (control)", 0.01, 0.50, 0.10, 0.01,
                                  format="%.0f%%", help="Tu tasa de conversión baseline")
        mde = st.slider("MDE — Mínimo efecto detectable (pp)", 0.01, 0.15, 0.02, 0.005,
                         format="%.1f%%", help="El cambio mínimo que querés detectar")
    with col2:
        alpha = st.select_slider("Nivel de significancia (α)", [0.01, 0.05, 0.10], value=0.05)
        power = st.select_slider("Potencia estadística", [0.70, 0.80, 0.90], value=0.80)
        two_tailed = st.checkbox("Test bilateral", value=True)

    if control_rate + mde >= 1:
        st.error("La tasa de control + MDE no puede superar 100%.")
        st.stop()

    test = ABTest(control_rate, mde, alpha, power, two_tailed)
    sample = test.required_sample_size()

    st.divider()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("N por grupo",    f"{sample['n_per_group']:,}")
    c2.metric("N total",        f"{sample['n_total']:,}")
    c3.metric("MDE relativo",   f"{sample['mde_relative']}%")
    c4.metric("Tasa esperada",  f"{sample['treatment_rate']}%")

    st.divider()
    st.markdown("### Simulación con estos parámetros")
    if st.button("🎲 Simular test", use_container_width=True):
        sim = test.simulate()
        verdict_class = "verdict-ok" if sim["significant"] else "verdict-no"
        st.markdown(f"<div class='{verdict_class}'>{sim['verdict']} · p-value: {sim['p_value_ztest']}</div>",
                    unsafe_allow_html=True)
        st.divider()
        col_a, col_b, col_c, col_d = st.columns(4)
        col_a.metric("Control",   f"{sim['control_rate']}%")
        col_b.metric("Treatment", f"{sim['treatment_rate']}%",
                     delta=f"{sim['lift_absolute_pp']:+.2f}pp")
        col_c.metric("Lift relativo", f"{sim['lift_relative_pct']:+.1f}%")
        col_d.metric("Potencia obs.", f"{sim['observed_power']}%")

# ──────────────────────────────────────────────
# TAB 2 — ANÁLISIS DE RESULTADOS
# ──────────────────────────────────────────────
with tab2:
    st.markdown("### Analizá los resultados de tu test")
    st.caption("Ingresá los datos reales de tu experimento.")

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("**Grupo Control (A)**")
        ctrl_visitors = st.number_input("Visitantes control", 100, 1000000, 1000, 100)
        ctrl_conv     = st.number_input("Conversiones control", 0, ctrl_visitors, 95)
    with col2:
        st.markdown("**Grupo Treatment (B)**")
        treat_visitors = st.number_input("Visitantes treatment", 100, 1000000, 1000, 100)
        treat_conv     = st.number_input("Conversiones treatment", 0, treat_visitors, 120)

    alpha_r     = st.select_slider("α para este análisis", [0.01, 0.05, 0.10], value=0.05, key="alpha_r")
    two_tail_r  = st.checkbox("Test bilateral", value=True, key="tt_r")

    if st.button("🔬 Analizar resultados", type="primary", use_container_width=True):
        ctrl_rate_r  = ctrl_conv / ctrl_visitors
        mde_r        = max(0.001, abs(treat_conv/treat_visitors - ctrl_rate_r))
        test_r = ABTest(ctrl_rate_r, mde_r, alpha_r, 0.80, two_tail_r)
        res = test_r.analyze(ctrl_conv, ctrl_visitors, treat_conv, treat_visitors)

        verdict_class = "verdict-ok" if res["significant"] else "verdict-no"
        st.markdown(f"<div class='{verdict_class}'>{res['verdict']} · p-value: {res['p_value_ztest']} · α={alpha_r}</div>",
                    unsafe_allow_html=True)
        st.divider()

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Control",      f"{res['control_rate']}%")
        c2.metric("Treatment",    f"{res['treatment_rate']}%",
                  delta=f"{res['lift_absolute_pp']:+.2f}pp")
        c3.metric("Lift relativo", f"{res['lift_relative_pct']:+.1f}%")
        c4.metric("Potencia obs.", f"{res['observed_power']}%")

        st.divider()
        st.markdown("### Intervalos de confianza al 95%")
        ci_data = pd.DataFrame({
            "Grupo":  ["Control", "Treatment"],
            "Tasa":   [res["control_rate"]/100, res["treatment_rate"]/100],
            "CI_low": [res["ci_control_95"][0], res["ci_treatment_95"][0]],
            "CI_high":[res["ci_control_95"][1], res["ci_treatment_95"][1]],
        })
        fig = go.Figure()
        colors = ["#94A3B8", "#2563EB"]
        for i, row in ci_data.iterrows():
            fig.add_trace(go.Scatter(
                x=[row["CI_low"], row["CI_high"]],
                y=[row["Grupo"], row["Grupo"]],
                mode="lines", line=dict(color=colors[i], width=4),
                name=f"{row['Grupo']} CI",
                showlegend=False,
            ))
            fig.add_trace(go.Scatter(
                x=[row["Tasa"]], y=[row["Grupo"]],
                mode="markers", marker=dict(size=14, color=colors[i]),
                name=row["Grupo"],
            ))
        fig.update_layout(height=250, xaxis_tickformat=".1%",
                          xaxis_title="Tasa de conversión",
                          plot_bgcolor="white",
                          xaxis=dict(gridcolor="#F1F5F9"))
        st.plotly_chart(fig, use_container_width=True)

        col_z, col_c2 = st.columns(2)
        col_z.metric("Z-statistic",  res["z_statistic"])
        col_c2.metric("p-value (Chi²)", res["p_value_chi2"])

# ──────────────────────────────────────────────
# TAB 3 — SENSIBILIDAD
# ──────────────────────────────────────────────
with tab3:
    st.markdown("### Análisis de sensibilidad")
    st.caption("¿Cómo cambia el tamaño de muestra según el MDE y la potencia? Útil para negociar el diseño con tu equipo.")

    base_rate_s = st.slider("Tasa base", 0.01, 0.50, 0.10, 0.01, format="%.0f%%", key="base_s")
    alpha_s     = st.select_slider("α", [0.01, 0.05, 0.10], value=0.05, key="alpha_s")

    test_s = ABTest(base_rate_s, 0.02, alpha_s, 0.80)
    df_sens = test_s.sensitivity_analysis()
    st.dataframe(df_sens.style.highlight_min(subset=["Power 70%","Power 80%","Power 90%"],
                                              color="#FEF3C7"),
                 use_container_width=True, hide_index=True)

    st.caption("🟡 Amarillo = menor muestra necesaria (MDE más grande, más fácil de detectar)")

# ──────────────────────────────────────────────
# TAB 4 — PEEK PROBLEM
# ──────────────────────────────────────────────
with tab4:
    st.markdown("### ⚠️ El peligro de mirar el test antes de tiempo")
    st.caption("""
    El **peek problem** ocurre cuando detenés un test A/B en cuanto ves p < 0.05,
    sin esperar el tamaño de muestra planificado. Esto infla la tasa de falsos positivos
    y puede llevarte a conclusiones incorrectas.
    """)

    col1, col2 = st.columns(2)
    with col1:
        pk_ctrl_vis  = st.number_input("Visitantes control (total)", 100, 100000, 1000, 100, key="pk_cv")
        pk_ctrl_conv = st.number_input("Conversiones control (total)", 0, pk_ctrl_vis, 95, key="pk_cc")
    with col2:
        pk_treat_vis  = st.number_input("Visitantes treatment (total)", 100, 100000, 1000, 100, key="pk_tv")
        pk_treat_conv = st.number_input("Conversiones treatment (total)", 0, pk_treat_vis, 118, key="pk_tc")

    alpha_pk = st.select_slider("α", [0.01, 0.05, 0.10], value=0.05, key="alpha_pk")

    if st.button("📈 Ver evolución del p-value", use_container_width=True):
        ctrl_rate_pk = pk_ctrl_conv / pk_ctrl_vis
        mde_pk = max(0.001, abs(pk_treat_conv/pk_treat_vis - ctrl_rate_pk))
        test_pk = ABTest(ctrl_rate_pk, mde_pk, alpha_pk, 0.80)

        seq = test_pk.sequential_pvalues(
            pk_ctrl_conv, pk_ctrl_vis,
            pk_treat_conv, pk_treat_vis,
            checkpoints=20,
        )

        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=seq["pct_data"], y=seq["p_value"],
            mode="lines+markers", name="p-value",
            line=dict(color="#2563EB", width=2.5),
            marker=dict(color=["#16A34A" if s else "#DC2626" for s in seq["significant"]], size=10),
        ))
        fig.add_hline(y=alpha_pk, line_dash="dash", line_color="#DC2626",
                      annotation_text=f"α = {alpha_pk}", annotation_position="right")
        fig.update_layout(
            xaxis_title="% de datos recolectados",
            yaxis_title="p-value",
            height=380,
            plot_bgcolor="white",
            yaxis=dict(gridcolor="#F1F5F9", range=[0, max(0.3, seq["p_value"].max() * 1.1)]),
            xaxis=dict(gridcolor="#F1F5F9"),
        )
        st.plotly_chart(fig, use_container_width=True)

        n_sig = seq["significant"].sum()
        if n_sig > 0:
            first_sig = seq[seq["significant"]].iloc[0]["pct_data"]
            st.warning(f"⚠️ El test cruzó α={alpha_pk} por primera vez con solo el **{first_sig}%** de los datos. "
                       f"Si lo hubieras detenido ahí, podrías haber concluido un resultado falso positivo.")
        else:
            st.info("El test nunca cruzó el umbral de significancia con estos datos.")

        st.dataframe(seq, use_container_width=True, hide_index=True)
