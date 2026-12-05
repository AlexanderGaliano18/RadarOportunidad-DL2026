"""Puntúa un corte nuevo con los modelos guardados en models/, sin reentrenar.
Lo usa la app cuando el usuario sube su propio CSV."""
import numpy as np
import pandas as pd
import lightgbm as lgb

from src.datos import MODELOS
from src.features import construir
from src.modelo import motivos

N_MOTIVOS = 10000

FICHA = ['ID_REGISTRO', 'NROENT_TOT_RCC', 'SOW_ENT', 'SALCAP_TOT_RCC', 'SALDO_VIGENTE', 'INGRESO',
         'AVANCE_CUO_TOT', 'MESES_PENDIENTES_MAX', 'TASA_MAXIMA_ACTUAL_ENT', 'ANTIGÜEDAD_SF',
         'NRO_DESEMBOLSOS_ENT_ULT60M', 'PEOR_CALIFICACION_RCC_ULT12M', 'PEOR_ATRASO_RCC',
         'TICKET_PROMEDIO_DESEM_ENT_ULTTOTAL', 'PLAZO_PROM_MESES_ENT', 'MTOUSO_TARJETA_RCC',
         'NROENT_DIR_CONSUMO_RCC_3M']


def cargar_modelos():
    rutas = sorted(MODELOS.glob('lgbm_envioD_semilla*.txt'))
    if not rutas:
        raise FileNotFoundError('No hay modelos en models/. Corre python preparar.py')
    return [lgb.Booster(model_file=str(r)) for r in rutas]


def puntuar(actual, historico=None, modelos=None):
    """actual: corte a puntuar (formato de prueba.csv). historico: cortes anteriores con o sin TARGET
    (formato de entrenamiento.csv); con él se calculan los cambios mes a mes y el resultado es el del envío D."""
    modelos = modelos or cargar_modelos()
    actual = actual.copy()
    hist = historico.copy() if historico is not None else actual.iloc[0:0].copy()
    for df in (actual, hist):
        if 'TARGET' not in df.columns:
            df['TARGET'] = np.nan
    hist = hist[hist.FECHA < actual.FECHA.min()]
    al = construir(hist, actual)
    cols = modelos[0].feature_name()
    faltan = [c for c in cols if c not in al.columns]
    for c in faltan:
        al[c] = np.nan
    act = al[al.FECHA == actual.FECHA.max()]
    X = act[cols]
    p = np.mean([m.predict(X) for m in modelos], axis=0)
    radar = act[FICHA].copy()
    radar['PEOR_CALIFICACION_RCC_ULT12M'] = radar['PEOR_CALIFICACION_RCC_ULT12M'].astype(str)
    radar.insert(1, 'PROBABILIDAD', p)
    # Motivos (SHAP) solo para los clientes con mayor probabilidad: son los que llegan a la cola del asesor.
    # Calcularlos para toda la cartera toma ~80 s; así baja a ~12 s.
    top = act.iloc[np.argsort(-p)[:N_MOTIVOS]]
    mot = motivos(modelos[0], top, cols).reindex(act.index).fillna('')
    radar = pd.concat([radar, mot], axis=1)
    enlazados = float(act.PREV.notna().mean())
    return radar.reset_index(drop=True), enlazados
