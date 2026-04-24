# A/B Testing Framework

![Python](https://img.shields.io/badge/Python-3.11-blue?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-1.28-red?logo=streamlit)
![scipy](https://img.shields.io/badge/scipy-1.9-blue)
![License](https://img.shields.io/badge/license-MIT-green)

En mi experiencia trabajando con datos, uno de los pedidos más frecuentes era "¿este cambio funcionó?". La respuesta correcta no es mirar si subió el número — es hacer el test bien desde el principio: calcular el tamaño de muestra antes, definir el criterio de éxito, y no mirar los resultados hasta tener suficientes datos.

Este framework cubre todo ese proceso, desde el diseño hasta el análisis, con una interfaz donde cualquier PM o analista puede usarlo sin tocar código.

**[→ Probalo en vivo acá](#)** *https://ab-testing-framework-694whjg3n9ihmrvfxsg7vc.streamlit.app/*

---

## Qué hace

### 📐 Diseño del test
- Calcula el tamaño de muestra necesario por grupo usando la fórmula de Cohen para proporciones
- Parámetros configurables: tasa baseline, MDE, α, potencia, test bilateral o unilateral
- Simulador integrado para validar el diseño antes de lanzar

### 📊 Análisis de resultados
- Z-test para proporciones y Chi-squared test
- Intervalos de confianza al 95% con método de Wilson
- Lift absoluto y relativo con potencia observada
- Visualización de CIs para comparar grupos

### 🔍 Análisis de sensibilidad
- Tabla de tamaño de muestra vs MDE vs potencia
- Útil para negociar el diseño del test con stakeholders ("si aceptamos detectar solo efectos del 3%, podemos lanzar con la mitad de usuarios")

### ⚠️ Peek Problem
- Visualiza cómo evoluciona el p-value a lo largo del test
- Demuestra por qué detener el test antes de tiempo infla la tasa de falsos positivos

---

## Instalación local

```bash
git clone https://github.com/DatabyFede/ab-testing-framework.git
cd ab-testing-framework
pip install -r requirements.txt
streamlit run app.py
```

O usá el módulo directamente en Python:

```python
from ab_testing import ABTest

# Diseño
test = ABTest(control_rate=0.10, mde=0.02, alpha=0.05, power=0.80)
print(test.required_sample_size())

# Análisis de resultados reales
results = test.analyze(
    control_conversions=95,   control_visitors=1000,
    treatment_conversions=120, treatment_visitors=1000,
)
print(results)

# Sensibilidad
print(test.sensitivity_analysis())
```

---

## Conceptos estadísticos cubiertos

**MDE (Minimum Detectable Effect)** — el cambio mínimo que el test puede detectar con la potencia y el tamaño de muestra definidos. Elegirlo bien es la decisión más importante del diseño.

**Potencia estadística** — probabilidad de detectar un efecto real cuando existe. Con potencia 80%, si el efecto real es igual al MDE, vas a detectarlo 8 de cada 10 veces.

**Intervalos de confianza de Wilson** — más precisos que el método normal estándar para tasas de conversión bajas o muestras chicas.

**Peek problem** — el error más común en tests A/B: mirar los resultados antes de tiempo y detener el test cuando el p-value cruza 0.05 por primera vez. Esto puede triplicar la tasa de falsos positivos.

---

## Lo que aprendí

El peek problem fue lo que más me sorprendió al investigar para este proyecto. Intuitivamente uno diría "si ya es significativo, ¿por qué seguir esperando?" — pero la visualización de cómo el p-value fluctúa durante el test lo deja muy claro. Un test bien diseñado requiere comprometerse con el tamaño de muestra desde el principio.

---

## Próximos pasos

- [ ] Soporte para tests de múltiples variantes (A/B/C)
- [ ] Sequential testing con corrección de Bonferroni
- [ ] Exportar reporte completo en PDF

---

## Otros proyectos

- [SQL Analytics Toolkit](https://github.com/DatabyFede/sql-analytics-toolkit) — cohortes, RFM, funnels y simulador de impacto en revenue
- [ML Explainer](https://github.com/DatabyFede/streamlit-ml-explainer) — entrenamiento de modelos y explicaciones SHAP interactivas
- [LATAM Macro Dashboard](https://github.com/DatabyFede/economic-viz-latam) — indicadores macroeconómicos de LATAM con datos reales del Banco Mundial

---

## Autor

**DatabyFede** · [LinkedIn](https://www.linkedin.com/in/federico-matyjaszczyk/) · [GitHub](https://github.com/DatabyFede)

> Parte de mi portfolio de proyectos de Data & IA — armado para volver al ruedo después de un tiempo fuera del mundo de los datos.
