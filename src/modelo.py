"""Modelo envioD: LightGBM sin historial de TARGET, mayo-agosto con el mismo peso, promedio de 3 semillas.
Incluye backtest (entrena mayo-julio, evalúa agosto) y los 3 motivos principales del score por cliente."""
import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

PARAMS = dict(objective='binary', learning_rate=0.05, num_leaves=31, min_child_samples=200,
              feature_fraction=0.6, bagging_fraction=0.8, bagging_freq=1, lambda_l2=10,
              verbose=-1, num_threads=2)
N_ARBOLES = 280
SEMILLAS = (0, 1, 2)
N_ARBOLES_BACKTEST = 230

# Variables que no se muestran como motivo (uso responsable: no se decide por demografía)
NO_MOTIVO = {'GENERO', 'ESTADO_CIVIL', 'EDAD', 'TIPO_VIVIENDA', 'NIVEL_EDUCATIVO'}

NOMBRES = {
    'MTOUSO_TARJETA_RCC': 'Uso de tarjeta en el sistema',
    'TARJ_ING': 'Uso de tarjeta / ingreso',
    'NROENT_DIR_CONSUMO_RCC_3M': 'Entidades con consumo directo (3M)',
    'NROENT_USO_TARJ_RCC': 'Entidades donde usa tarjeta',
    'NROENT_TOT_RCC': 'Entidades con deuda (multibanca)',
    'ENT_OTRAS': 'Deuda en otras entidades',
    'SOW_ENT': 'Participación del banco en su deuda',
    'PROM_INC_RCC_ULT60M': 'Crecimiento de deuda en 60M',
    'SALCAP_TOT_RCC': 'Deuda total en el sistema',
    'DEUDA_ING': 'Deuda total / ingreso',
    'RATIOSALDO_RCC_3M': 'Variación de saldo en el sistema (3M)',
    'SALDO_CONSUMO_PROM_RCC_ULT3M': 'Saldo de consumo promedio (3M)',
    'CONS_ING': 'Saldo de consumo / ingreso',
    'MESES_VIG_CREORI_MIN': 'Meses de vigencia del crédito',
    'D1_MESES_VIG_CREORI_MIN': 'Vigencia del crédito vs mes previo',
    'AVANCE_CUO_TOT': 'Avance de cuotas pagadas',
    'MESES_PENDIENTES_MAX': 'Meses pendientes por pagar',
    'NRO_CUO_PAG_MIN': 'Cuotas pagadas',
    'TICKET_PROMEDIO_DESEM_ENT_ULTTOTAL': 'Ticket promedio de desembolso',
    'TICKET_ING': 'Ticket promedio / ingreso',
    'NRO_DESEMBOLSOS_ENT_ULT60M': 'Desembolsos en 60M',
    'INGRESO': 'Ingreso',
    'SALDO_VIGENTE': 'Saldo vigente en el banco',
    'SALDO_ING': 'Saldo vigente / ingreso',
    'SALDO_MONTO': 'Saldo vigente / monto desembolsado',
    'TASA_MAXIMA_ACTUAL_ENT': 'Tasa actual',
    'ANTIGÜEDAD_SF': 'Antigüedad en el sistema',
    'ANTIGUEDAD_PRIMER_DESEM_ENT': 'Antigüedad con el banco',
    'PLAZO_PROM_MESES_ENT': 'Plazo promedio',
    'TASA_MIN_ENT': 'Tasa mínima en el banco',
    'HAS_L3': 'Historial de 3 meses con el banco',
    'MONTO_DESEMBOLSADO_ENT': 'Monto desembolsado por el banco',
    'NRO_CREDITOS_ACTUAL_ENT': 'Créditos vigentes en el banco',
    'NRO_MESES_ACTIVO_ENT_ULT60M': 'Meses activo con el banco (60M)',
    'NRO_PRODUCTOS_ENT_ULTTOTAL': 'Productos con el banco',
    'PEOR_CALIFICACION_RCC_ULT12M': 'Calificación en el sistema (12M)',
    'PLAZO_MESES_MIN_ORI': 'Plazo original del crédito',
    'SALDO_CMAC_ENTRE_SALDOTOT_3M': 'Peso de cajas en su deuda (3M)',
    'SALDO_CMAC_ENTRE_SALDOTOT': 'Peso de cajas en su deuda',
    'SALDO_COEF_VAR_ENT_ULT6M': 'Variabilidad del saldo (6M)',
    'SALDO_COEF_VAR_ENT_ULT12M': 'Variabilidad del saldo (12M)',
    'SALDO_COEF_VAR_ENT_ULT24M': 'Variabilidad del saldo (24M)',
    'SALDO_COEF_VAR_ENT_ULTTOTAL': 'Variabilidad del saldo (histórica)',
    'SALDO_STDDEV_ENT_ULT6M': 'Movimiento del saldo (6M)',
    'SALDO_STDDEV_ENT_ULT12M': 'Movimiento del saldo (12M)',
    'SALDO_STDDEV_ENT_ULT24M': 'Movimiento del saldo (24M)',
    'SALDO_STDDEV_ENT_ULT60M': 'Movimiento del saldo (60M)',
    'TASA_MAX_ENT': 'Tasa máxima en el banco',
    'AVANCE_MONTO_MAX': 'Avance del monto pagado',
    'SALDO_CONVENIO_PROM_RCC_ULT12M': 'Saldo de convenio (12M)',
}


def nombre(var):
    if var in NOMBRES:
        return NOMBRES[var]
    for pre, txt in (('D1_', 'Cambio 1 mes: '), ('D2_', 'Cambio 2 meses: ')):
        if var.startswith(pre):
            return txt + NOMBRES.get(var[3:], var[3:])
    return var


def _entrenar(df, cols, n, semilla):
    return lgb.train({**PARAMS, 'seed': semilla}, lgb.Dataset(df[cols], df.TARGET), n)


def backtest_agosto(al, cols):
    t = al[al.M.isin([0, 1, 2])]; v = al[al.M == 3]
    p = _entrenar(t, cols, N_ARBOLES_BACKTEST, 0).predict(v[cols])
    return v.ID_REGISTRO.values, v.TARGET.values, p, roc_auc_score(v.TARGET, p)


def entrenar_y_predecir(al, cols):
    t = al[al.M.isin([0, 1, 2, 3])]; te = al[al.M == 4]
    modelos = [_entrenar(t, cols, N_ARBOLES, s) for s in SEMILLAS]
    p = np.mean([m.predict(te[cols]) for m in modelos], axis=0)
    return te, p, modelos


def motivos(modelo, X, cols, k=3):
    """Top-k variables que más empujan el score hacia arriba (contribuciones SHAP de LightGBM)."""
    contrib = modelo.predict(X[cols], pred_contrib=True)[:, :-1]
    contrib = pd.DataFrame(contrib, columns=cols)
    contrib = contrib.drop(columns=[c for c in cols if c in NO_MOTIVO])
    vals = contrib.to_numpy(); nombres = np.array(contrib.columns)
    orden = np.argsort(-vals, axis=1)[:, :k]
    salida = {}
    for j in range(k):
        idx = orden[:, j]
        v = vals[np.arange(len(vals)), idx]
        salida[f'MOTIVO_{j + 1}'] = [nombre(n) if x > 0 else '' for n, x in zip(nombres[idx], v)]
    return pd.DataFrame(salida, index=X.index)
