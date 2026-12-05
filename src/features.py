"""Variables del modelo envioD.
1) Enlace de cada cliente con su registro del mes anterior (no hay ID de cliente).
2) Cambios de 1 y 2 meses, ratios sobre ingreso.
El historial de TARGET (T_*) se calcula pero NO entra al modelo: cambió de comportamiento entre meses."""
import numpy as np
import pandas as pd

CATS = ['PEOR_CALIFICACION_RCC_ULT12M', 'GENERO', 'ESTADO_CIVIL', 'TIPO_VIVIENDA', 'NIVEL_EDUCATIVO']
DYN = ['SALDO_VIGENTE', 'NRO_CREDITOS_ACTUAL_ENT', 'SALCAP_TOT_RCC', 'NROENT_TOT_RCC', 'MTOUSO_TARJETA_RCC',
       'NROENT_DIR_CONSUMO_RCC_3M', 'MONTO_DESEMBOLSADO_ENT', 'NRO_DESEMBOLSOS_ENT_ULT60M', 'SOW_ENT',
       'RATIOSALDO_RCC_3M', 'MESES_PENDIENTES_MAX', 'NRO_CUO_PAG_MIN', 'AVANCE_CUO_TOT',
       'SALDO_CONSUMO_PROM_RCC_ULT3M', 'PEOR_ATRASO_RCC', 'TASA_MAXIMA_ACTUAL_ENT', 'NROENT_USO_TARJ_RCC',
       'INGRESO', 'MESES_VIG_CREORI_MIN']


def enlazar_clientes(al):
    """Devuelve una Serie ID_REGISTRO -> ID del mismo cliente en el mes anterior (solo pares únicos)."""
    al = al.copy()
    al['SF0'] = al['ANTIGÜEDAD_SF'] - al.M
    al['A0'] = (al.ANTIGUEDAD_PRIMER_DESEM_ENT - al.M).round(0)
    base = ['GENERO', 'ESTADO_CIVIL', 'NIVEL_EDUCATIVO', 'TIPO_VIVIENDA', 'SF0']
    cols = base + ['A0', 'EDAD', 'INGRESO', 'ID_REGISTRO']
    prev = {}
    for m in sorted(al.M.unique())[:-1]:
        a = al[al.M == m][cols]; b = al[al.M == m + 1][cols]; got = []
        for key in [base + ['A0', 'INGRESO'], base + ['A0'], base + ['INGRESO']]:
            aa = a[~a.ID_REGISTRO.isin([g for g, _ in got])]
            bb = b[~b.ID_REGISTRO.isin([h for _, h in got])]
            j = aa.merge(bb, on=key, suffixes=('', '_n'))
            j = j[(j.EDAD_n - j.EDAD).between(0, 1)]
            na = j.groupby('ID_REGISTRO').size(); nb = j.groupby('ID_REGISTRO_n').size()
            u = j[j.ID_REGISTRO.map(na).eq(1) & j.ID_REGISTRO_n.map(nb).eq(1)]
            got += list(zip(u.ID_REGISTRO, u.ID_REGISTRO_n))
        for g, h in got:
            prev[h] = g
    return al.ID_REGISTRO.map(prev)


def construir(entrenamiento, prueba):
    """Une los cortes, enlaza clientes y crea todas las variables. M: mayo=0 ... septiembre=4."""
    al = pd.concat([entrenamiento, prueba], ignore_index=True)
    al['M'] = pd.to_datetime(al.FECHA).dt.month - 5
    al['PREV'] = enlazar_clientes(al)
    for c in CATS:
        al[c] = pd.Categorical(al[c].astype(str))
    idx = al.set_index('ID_REGISTRO')
    cur = al.PREV
    for L in (1, 2, 3, 4):
        ok = cur.notna(); sub = idx.reindex(cur[ok])
        al.loc[ok, f'T_L{L}'] = sub.TARGET.values
        al[f'HAS_L{L}'] = ok.astype(int)
        if L <= 2:
            for c in DYN:
                v = np.full(len(al), np.nan); v[ok.values] = sub[c].values
                al[f'D{L}_{c}'] = al[c] - v
        nxt = np.full(len(al), None, dtype=object); nxt[ok.values] = sub.PREV.values
        cur = pd.Series(nxt, index=al.index).where(lambda s: s.notna())
    T = [f'T_L{L}' for L in (1, 2, 3, 4)]
    al['T_SUM'] = al[T].sum(axis=1, min_count=1); al['T_MEAN'] = al[T].mean(axis=1)
    al['NLAGS'] = al[[f'HAS_L{L}' for L in (1, 2, 3, 4)]].sum(axis=1)
    al['DEUDA_ING'] = al.SALCAP_TOT_RCC / (al.INGRESO + 1)
    al['SALDO_ING'] = al.SALDO_VIGENTE / (al.INGRESO + 1)
    al['TICKET_ING'] = al.TICKET_PROMEDIO_DESEM_ENT_ULTTOTAL / (al.INGRESO + 1)
    al['SALDO_MONTO'] = al.SALDO_VIGENTE / (al.MONTO_DESEMBOLSADO_ENT + 1)
    al['TARJ_ING'] = al.MTOUSO_TARJETA_RCC / (al.INGRESO + 1)
    al['CONS_ING'] = al.SALDO_CONSUMO_PROM_RCC_ULT3M / (al.INGRESO + 1)
    al['ENT_OTRAS'] = al.NROENT_TOT_RCC - 1
    return al


def columnas_modelo(al):
    return [c for c in al.columns
            if c not in ['ID_REGISTRO', 'FECHA', 'TARGET', 'PREV', 'M'] and not c.startswith('T_')]
