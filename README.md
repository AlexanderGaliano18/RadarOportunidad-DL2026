# 📡 Radar de oportunidad — Data League 2026 · Reto 1

**Problema.** Un banco quiere ofrecer créditos de consumo a sus clientes con crédito vigente, pero no puede llamarlos a todos. Este proyecto estima la probabilidad de que cada cliente reciba un desembolso de consumo en octubre 2025 (en cualquier entidad) y la convierte en un MVP: un dashboard de campaña y una cola de llamadas para el asesor.

## Métrica

| Envío | Métrica | Valor |
|---|---|---|
| `envio_D_sin_historial_target.csv` (elegido en Kaggle) | ROC AUC, ranking público (30 % del test) | **0.723400** |
| Backtest propio (entrena mayo–julio, evalúa agosto) | ROC AUC | 0.7290 |

`python preparar.py` genera `outputs/envio_kaggle.csv`, que reproduce el envío D **fila por fila** (mismas probabilidades, mismo orden de la plantilla). Al subirlo a Kaggle da el mismo AUC: 0.723400.

## Cómo correrlo paso a paso

Requisitos: Python 3.11 o superior (probado con 3.13).

```bash
# 1. Clonar
git clone https://github.com/AlexanderGaliano18/RadarOportunidad-DL2026.git
cd RadarOportunidad-DL2026

# 2. Entorno e instalación de librerías (versiones fijas)
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 3. Copiar los datos oficiales en data/  (ver data/README.md)
#    data/entrenamiento.csv · data/prueba.csv · data/plantilla_envio.csv

# 4. Reproducir el envío y los resultados (≈ 5 minutos)
python preparar.py

# 5. Abrir el MVP
streamlit run app.py
```

El paso 4 imprime el AUC del backtest de agosto y deja en `outputs/` el envío para Kaggle y los archivos que usa la app. Semillas fijas (0, 1 y 2): siempre da el mismo resultado.

## Qué hay en cada carpeta

| Carpeta / archivo | Contenido |
|---|---|
| `data/` | **Vacía.** Aquí van `entrenamiento.csv`, `prueba.csv` y `plantilla_envio.csv` (no se publican por las bases). |
| `notebooks/` | `01_analisis_y_validacion.ipynb`: exploración, enlace de clientes entre meses, backtest de agosto y comprobación del envío. |
| `src/` | Preparación, modelo y predicción: `datos.py` (carga CSV o SQLite y validación), `features.py` (enlace de clientes y variables), `modelo.py` (LightGBM, backtest y motivos SHAP), `puntuar.py` (puntúa un CSV nuevo con los modelos guardados, sin reentrenar), `reglas.py` (grupos de prioridad y semáforo de riesgo). |
| `models/` | Los 3 modelos LightGBM del envío D (`lgbm_envioD_semilla0-2.txt`) sus métricas de validación (agregadas, sin datos de clientes) y `demo_sintetico.csv.gz` (3 000 clientes sintéticos para el modo demo). `preparar.py` regenera modelos y métricas. |
| `outputs/` | Resultados de `preparar.py`: `envio_kaggle.csv`, `radar_septiembre.csv.gz`, `backtest_agosto.csv`, `metricas.json`. |
| `preparar.py` | Pipeline completo de punta a punta. |
| `app.py` | MVP en Streamlit. |
| `requirements.txt` | Librerías y versiones. |

## Modelo

1. **Enlace de clientes entre meses.** La base no trae ID de cliente. Cada registro se enlaza con el del mes anterior por género, estado civil, educación, vivienda, antigüedad en el sistema financiero, meses desde el primer desembolso, ingreso y edad (+0 o +1). Solo se aceptan coincidencias únicas; queda enlazado ≈ 86 % de los registros.
2. **Variables.** Las 47 originales, 6 ratios sobre el ingreso y los cambios de 1 y 2 meses (saldo, deuda en el sistema, entidades, tarjeta, cuotas, tasa, atrasos, etc.).
3. **Sin historial de TARGET.** Saber si el cliente desembolsó antes cambió de comportamiento en agosto y bajaba el AUC público de 0.723 a 0.695, así que se excluye.
4. **LightGBM** binario: `learning_rate=0.05`, `num_leaves=31`, `min_child_samples=200`, `feature_fraction=0.6`, `bagging_fraction=0.8`, `bagging_freq=1`, `lambda_l2=10`, 280 árboles, promedio de 3 semillas, entrenado con mayo–agosto (mismo peso por mes).
5. **Validación temporal.** Entrena mayo–julio y evalúa agosto: AUC 0.729; el 30 % de clientes con mayor score concentra el 56 % de los desembolsos reales.

## MVP (app.py)

La app abre en **modo demo** con 3 000 clientes **sintéticos** (`models/demo_sintetico.csv.gz`: cada columna se sorteó por separado, ninguna fila es un cliente real) para mostrar el flujo sin datos. Además funciona aunque `data/` y `outputs/` estén vacíos: con **📤 Cargar datos** se sube el corte a puntuar (formato `prueba.csv`) y, opcionalmente, el historial (`entrenamiento.csv`). La app los puntúa con los modelos de `models/` sin reentrenar. Con historial el resultado es idéntico al envío D; sin historial el orden de clientes coincide en 98 % (correlación de Spearman 0,983). Si `outputs/` existe, abre directo con septiembre.

- **📊 Dashboard:** desembolsos esperados, clientes prioritarios, lista de llamadas, llamadas evitadas vs llamar al azar, asesores necesarios, cartera por grupo, semáforo, distribución del score, motivos y top de oportunidades.
- **📞 Mi cola de llamadas (asesor):** un cliente a la vez con su probabilidad, semáforo, qué ofrecer, por qué llamarlo (3 motivos del score en lenguaje simple), qué decir, **simulador de ahorro** (cuota que paga hoy por su deuda en otras entidades vs la cuota con el banco; tasas y plazo editables en ⚙️ Supuestos) y botones para registrar el resultado (interesado, volver a llamar, no contesta, no interesado).
- **Administrador** (🔐, demo: `admin` / `admin123`; en Streamlit Cloud se cambian en *Secrets* con `admin_user` y `admin_pass`):
  - **👔 Vista gerente:** parámetros de campaña, KPIs, colocación esperada, curva de captura, desembolsos por grupo y canal, ROI y exportación de la lista al CRM.
  - **✅ Backtest:** AUC de agosto y de Kaggle, tasa real por decil y lift. El gráfico "¿Qué aporta cada grupo de variables?" usa un modelo base de exploración (HistGradientBoosting, AUC 0.726), no el modelo final.
  - **🧪 Calidad de datos:** validación del corte, tasa por mes, faltantes y flujo de datos.

Grupos: A1/A2 (probabilidad ≥ 40 %, llamada), B (25–40 %, WhatsApp), C (12–25 %, SMS/app), D (< 12 %, no contactar). El semáforo rojo (calificación Deficiente/Dudoso/Pérdida o atraso > 30 días) excluye al cliente de la oferta. Ninguna acción usa género, estado civil ni edad.

## Supuestos y límites

- El TARGET cuenta desembolsos en todo el sistema, no ventas del banco: la app usa una tasa de captura editable.
- Productividad por asesor, margen y costo de asesor son supuestos editables.
- El modelo no mide riesgo de impago (la base no trae mora futura); por eso el semáforo es una capa aparte.
