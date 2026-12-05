"""Reglas de negocio: grupos de propensión y semáforo de elegibilidad (capa aparte del score)."""
import numpy as np
import pandas as pd

CORTES = {'caliente': 0.40, 'tibio_alto': 0.25, 'tibio_bajo': 0.12, 'sow_leal': 75}

ACCIONES = {
    'A1 Caliente multibanca': ('Llamada de asesor', 'Compra de deuda o ampliación'),
    'A2 Caliente leal': ('Llamada de asesor', 'Retención, renovación o ampliación'),
    'B Tibio alto': ('WhatsApp + seguimiento', 'Oferta pre-aprobada'),
    'C Tibio bajo': ('SMS / app', 'Simulador de cuota'),
    'D Frío': ('No contactar', 'Sin acción este mes'),
}
ORDEN_GRUPOS = list(ACCIONES)

CALIF_ROJA = ('2.DEFICIENTE', '3.DUDOSO', '4.EN PERDIDA')


def asignar_grupo(p, sow, c=CORTES):
    p = np.asarray(p); sow = np.asarray(sow)
    g = np.select(
        [(p >= c['caliente']) & (sow < c['sow_leal']), p >= c['caliente'], p >= c['tibio_alto'], p >= c['tibio_bajo']],
        ORDEN_GRUPOS[:4], default=ORDEN_GRUPOS[4])
    return pd.Categorical(g, categories=ORDEN_GRUPOS, ordered=True)


def semaforo(df, max_entidades=5, max_deuda_ingreso=24):
    """Rojo: calificación Deficiente/Dudoso/Pérdida o atraso > 30 días.
    Amarillo: CPP, atraso 9-30 días o sobreendeudado (umbral editable, ajustar con la política de riesgo).
    Verde: el resto."""
    calif = df['PEOR_CALIFICACION_RCC_ULT12M'].astype(str)
    atraso = df['PEOR_ATRASO_RCC'].fillna(0)
    deuda_ing = df['SALCAP_TOT_RCC'] / df['INGRESO'].replace(0, np.nan)
    rojo = calif.isin(CALIF_ROJA) | (atraso > 30)
    amarillo = (calif == '1.CPP') | atraso.between(9, 30) | (df['NROENT_TOT_RCC'] >= max_entidades) | (deuda_ing > max_deuda_ingreso)
    s = np.where(rojo, 'Rojo', np.where(amarillo, 'Amarillo', 'Verde'))
    return pd.Categorical(s, categories=['Verde', 'Amarillo', 'Rojo'], ordered=True)
