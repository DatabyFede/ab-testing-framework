"""
ab-testing-framework
====================
Framework en Python para diseñar, simular y analizar tests A/B.
Cubre desde el cálculo del tamaño de muestra hasta el análisis de resultados
con p-values, intervalos de confianza y visualizaciones.

Uso:
    from ab_testing import ABTest
    test = ABTest(control_rate=0.10, mde=0.02)
    print(test.required_sample_size())
    results = test.analyze(control_conversions=95, control_visitors=1000,
                           treatment_conversions=120, treatment_visitors=1000)
"""

import numpy as np
import pandas as pd
from scipy import stats
from scipy.stats import chi2_contingency, norm
import warnings
warnings.filterwarnings("ignore")


# ──────────────────────────────────────────────
# CLASE PRINCIPAL
# ──────────────────────────────────────────────

class ABTest:
    """
    Framework completo para tests A/B de tasas de conversión.

    Parámetros:
        control_rate   : tasa de conversión baseline (ej: 0.10 para 10%)
        mde            : mínimo efecto detectable absoluto (ej: 0.02 para +2pp)
        alpha          : nivel de significancia (default: 0.05)
        power          : potencia estadística (default: 0.80)
        two_tailed     : True para test bilateral, False para unilateral
    """

    def __init__(
        self,
        control_rate: float,
        mde: float,
        alpha: float = 0.05,
        power: float = 0.80,
        two_tailed: bool = True,
    ):
        if not 0 < control_rate < 1:
            raise ValueError("control_rate debe estar entre 0 y 1")
        if not 0 < mde < 1:
            raise ValueError("mde debe estar entre 0 y 1")
        if control_rate + mde > 1:
            raise ValueError("control_rate + mde no puede superar 1")

        self.control_rate = control_rate
        self.mde          = mde
        self.alpha        = alpha
        self.power        = power
        self.two_tailed   = two_tailed
        self.treatment_rate = control_rate + mde

    # ──────────────────────────────────────────────
    # 1. TAMAÑO DE MUESTRA
    # ──────────────────────────────────────────────

    def required_sample_size(self) -> dict:
        """
        Calcula el tamaño de muestra necesario por grupo usando
        la fórmula de Cohen para proporciones.

        Retorna dict con n por grupo, n total y duración estimada.
        """
        alpha = self.alpha / 2 if self.two_tailed else self.alpha
        z_alpha = norm.ppf(1 - alpha)
        z_beta  = norm.ppf(self.power)

        p1 = self.control_rate
        p2 = self.treatment_rate
        p_pool = (p1 + p2) / 2

        # Fórmula estándar para diferencia de proporciones
        numerator   = (z_alpha * np.sqrt(2 * p_pool * (1 - p_pool)) +
                       z_beta  * np.sqrt(p1 * (1 - p1) + p2 * (1 - p2))) ** 2
        denominator = (p2 - p1) ** 2
        n_per_group = int(np.ceil(numerator / denominator))

        return {
            "n_per_group":  n_per_group,
            "n_total":      n_per_group * 2,
            "control_rate": round(self.control_rate * 100, 2),
            "treatment_rate": round(self.treatment_rate * 100, 2),
            "mde_absolute": round(self.mde * 100, 2),
            "mde_relative": round(self.mde / self.control_rate * 100, 2),
            "alpha":        self.alpha,
            "power":        self.power,
        }

    # ──────────────────────────────────────────────
    # 2. ANÁLISIS DE RESULTADOS
    # ──────────────────────────────────────────────

    def analyze(
        self,
        control_conversions: int,
        control_visitors: int,
        treatment_conversions: int,
        treatment_visitors: int,
    ) -> dict:
        """
        Analiza los resultados de un test A/B.

        Retorna:
            - tasas de conversión observadas
            - lift absoluto y relativo
            - p-value (z-test y chi-squared)
            - intervalos de confianza al 95%
            - si el resultado es estadísticamente significativo
            - potencia observada
        """
        p_c = control_conversions   / control_visitors
        p_t = treatment_conversions / treatment_visitors

        # ── Z-test para proporciones ──
        p_pool = (control_conversions + treatment_conversions) / \
                 (control_visitors + treatment_visitors)
        se_pool = np.sqrt(p_pool * (1 - p_pool) * (1/control_visitors + 1/treatment_visitors))
        z_stat  = (p_t - p_c) / se_pool
        p_value_z = 2 * (1 - norm.cdf(abs(z_stat))) if self.two_tailed else (1 - norm.cdf(z_stat))

        # ── Chi-squared test ──
        contingency = np.array([
            [control_conversions,   control_visitors   - control_conversions],
            [treatment_conversions, treatment_visitors - treatment_conversions],
        ])
        chi2, p_value_chi2, _, _ = chi2_contingency(contingency, correction=False)

        # ── Intervalos de confianza (Wilson) ──
        def wilson_ci(conversions, visitors, confidence=0.95):
            z = norm.ppf((1 + confidence) / 2)
            p = conversions / visitors
            n = visitors
            center = (p + z**2 / (2*n)) / (1 + z**2 / n)
            margin = z * np.sqrt(p*(1-p)/n + z**2/(4*n**2)) / (1 + z**2/n)
            return round(center - margin, 4), round(center + margin, 4)

        ci_control   = wilson_ci(control_conversions,   control_visitors)
        ci_treatment = wilson_ci(treatment_conversions, treatment_visitors)

        # ── Lift ──
        lift_abs = p_t - p_c
        lift_rel = (p_t - p_c) / p_c if p_c > 0 else 0

        # ── Potencia observada ──
        se_obs = np.sqrt(p_c*(1-p_c)/control_visitors + p_t*(1-p_t)/treatment_visitors)
        z_alpha = norm.ppf(1 - self.alpha/2) if self.two_tailed else norm.ppf(1 - self.alpha)
        observed_power = 1 - norm.cdf(z_alpha - abs(lift_abs) / se_obs)

        significant = p_value_z < self.alpha

        return {
            "control_rate":        round(p_c * 100, 3),
            "treatment_rate":      round(p_t * 100, 3),
            "lift_absolute_pp":    round(lift_abs * 100, 3),
            "lift_relative_pct":   round(lift_rel * 100, 2),
            "z_statistic":         round(z_stat, 4),
            "p_value_ztest":       round(p_value_z, 6),
            "p_value_chi2":        round(p_value_chi2, 6),
            "ci_control_95":       ci_control,
            "ci_treatment_95":     ci_treatment,
            "observed_power":      round(observed_power * 100, 1),
            "significant":         significant,
            "verdict":             "✅ Resultado significativo" if significant else "❌ No significativo",
            "alpha":               self.alpha,
            "control_visitors":    control_visitors,
            "treatment_visitors":  treatment_visitors,
            "control_conversions": control_conversions,
            "treatment_conversions": treatment_conversions,
        }

    # ──────────────────────────────────────────────
    # 3. SIMULADOR DE TEST
    # ──────────────────────────────────────────────

    def simulate(self, n_per_group: int = None, seed: int = 42) -> dict:
        """
        Simula un test A/B con los parámetros del objeto.
        Útil para validar el diseño antes de lanzar el test real.
        """
        np.random.seed(seed)
        n = n_per_group or self.required_sample_size()["n_per_group"]

        control_data   = np.random.binomial(1, self.control_rate,   n)
        treatment_data = np.random.binomial(1, self.treatment_rate, n)

        return self.analyze(
            control_conversions=int(control_data.sum()),
            control_visitors=n,
            treatment_conversions=int(treatment_data.sum()),
            treatment_visitors=n,
        )

    # ──────────────────────────────────────────────
    # 4. ANÁLISIS DE SENSIBILIDAD
    # ──────────────────────────────────────────────

    def sensitivity_analysis(self) -> pd.DataFrame:
        """
        Muestra cómo cambia el tamaño de muestra necesario
        según distintos niveles de MDE y potencia.
        Útil para negociar el diseño del test con stakeholders.
        """
        mde_range   = [0.005, 0.01, 0.015, 0.02, 0.03, 0.05]
        power_range = [0.70, 0.80, 0.90]

        rows = []
        for mde in mde_range:
            if self.control_rate + mde >= 1:
                continue
            row = {"MDE (pp)": round(mde * 100, 1),
                   "MDE relativo (%)": round(mde / self.control_rate * 100, 1)}
            for pwr in power_range:
                tmp = ABTest(self.control_rate, mde, self.alpha, pwr, self.two_tailed)
                n = tmp.required_sample_size()["n_per_group"]
                row[f"Power {int(pwr*100)}%"] = f"{n:,}"
            rows.append(row)

        return pd.DataFrame(rows)

    # ──────────────────────────────────────────────
    # 5. SEQUENTIAL TESTING (Peek problem)
    # ──────────────────────────────────────────────

    def sequential_pvalues(
        self,
        control_conversions: int,
        control_visitors: int,
        treatment_conversions: int,
        treatment_visitors: int,
        checkpoints: int = 10,
    ) -> pd.DataFrame:
        """
        Simula cómo evoluciona el p-value a lo largo del test
        en distintos checkpoints. Demuestra el 'peek problem':
        el peligro de detener el test antes de tiempo.
        """
        steps = np.linspace(0.1, 1.0, checkpoints)
        rows  = []

        for frac in steps:
            n_c = max(1, int(control_visitors   * frac))
            n_t = max(1, int(treatment_visitors * frac))
            c_c = max(0, int(control_conversions   * frac))
            c_t = max(0, int(treatment_conversions * frac))

            if c_c == 0 and c_t == 0:
                rows.append({"pct_data": round(frac*100), "p_value": 1.0,
                             "control_rate": 0, "treatment_rate": 0,
                             "significant": False})
                continue

            res = self.analyze(c_c, n_c, c_t, n_t)
            rows.append({
                "pct_data":      round(frac * 100),
                "p_value":       res["p_value_ztest"],
                "control_rate":  res["control_rate"],
                "treatment_rate":res["treatment_rate"],
                "significant":   res["significant"],
            })

        return pd.DataFrame(rows)


# ──────────────────────────────────────────────
# MAIN
# ──────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 55)
    print("  AB TESTING FRAMEWORK — Demo")
    print("=" * 55)

    # Diseño del test
    test = ABTest(control_rate=0.10, mde=0.02, alpha=0.05, power=0.80)

    print("\n── Tamaño de muestra necesario ──")
    sample = test.required_sample_size()
    for k, v in sample.items():
        print(f"  {k}: {v}")

    print("\n── Simulación del test ──")
    sim = test.simulate()
    for k, v in sim.items():
        print(f"  {k}: {v}")

    print("\n── Análisis de sensibilidad ──")
    print(test.sensitivity_analysis().to_string(index=False))

    print("\n── Sequential p-values (peek problem) ──")
    seq = test.sequential_pvalues(
        control_conversions=95,   control_visitors=1000,
        treatment_conversions=118, treatment_visitors=1000,
    )
    print(seq.to_string(index=False))
