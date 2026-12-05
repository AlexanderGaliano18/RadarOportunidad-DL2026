"""Reproduce el pipeline completo y deja listos los archivos que usa la app.

    python preparar.py

Lee data/ y escribe en outputs/ (y los modelos en models/):
 - radar_septiembre.csv.gz  score, motivos y variables de la ficha por cliente (68 248 filas)
 - backtest_agosto.csv      deciles reales de agosto (entrena mayo-julio)
 - metricas.json            AUC del backtest, tasas base, validación de datos
 - envio_kaggle.csv         ID_REGISTRO, PROBABILIDAD: reproduce el envío D de Kaggle (AUC público 0.7234)"""
import json

import numpy as np
import pandas as pd

from src.datos import DATA, MODELOS, PROCESADO, cargar_datos, validar
from src.features import columnas_modelo, construir
from src.modelo import backtest_agosto, entrenar_y_predecir, motivos

FICHA = ['ID_REGISTRO', 'NROENT_TOT_RCC', 'SOW_ENT', 'SALCAP_TOT_RCC', 'SALDO_VIGENTE', 'INGRESO',
         'AVANCE_CUO_TOT', 'MESES_PENDIENTES_MAX', 'TASA_MAXIMA_ACTUAL_ENT', 'ANTIGÜEDAD_SF',
         'NRO_DESEMBOLSOS_ENT_ULT60M', 'PEOR_CALIFICACION_RCC_ULT12M', 'PEOR_ATRASO_RCC',
         'TICKET_PROMEDIO_DESEM_ENT_ULTTOTAL', 'PLAZO_PROM_MESES_ENT', 'MTOUSO_TARJETA_RCC',
         'NROENT_DIR_CONSUMO_RCC_3M']


def main():
    PROCESADO.mkdir(parents=True, exist_ok=True)
    tr = cargar_datos(DATA / 'entrenamiento.csv'); te = cargar_datos(DATA / 'prueba.csv')
    print('1/5 validación'); val = validar(te, previo=tr[tr.FECHA == tr.FECHA.max()])
    print('2/5 variables (enlace de clientes entre meses)'); al = construir(tr, te); cols = columnas_modelo(al)
    print('3/5 backtest: mayo-julio -> agosto')
    ids, y, p_bt, auc = backtest_agosto(al, cols)
    d = pd.DataFrame({'y': y, 'p': p_bt}).sort_values('p', ascending=False).reset_index(drop=True)
    d['decil'] = np.arange(len(d)) * 10 // len(d) + 1
    bt = d.groupby('decil').agg(clientes=('y', 'size'), desembolsos=('y', 'sum'), prob_media=('p', 'mean')).reset_index()
    bt.to_csv(PROCESADO / 'backtest_agosto.csv', index=False)
    print(f'   AUC agosto = {auc:.4f}')
    print('4/5 modelo final: mayo-agosto -> septiembre')
    sep, p, modelos = entrenar_y_predecir(al, cols); m0 = modelos[0]
    env = pd.DataFrame({'ID_REGISTRO': sep.ID_REGISTRO.values, 'PROBABILIDAD': p})
    plantilla = cargar_datos(DATA / 'plantilla_envio.csv')[['ID_REGISTRO']]
    plantilla.merge(env, on='ID_REGISTRO', how='left').to_csv(PROCESADO / 'envio_kaggle.csv', index=False)
    MODELOS.mkdir(exist_ok=True)
    for i, m in enumerate(modelos):
        m.save_model(str(MODELOS / f'lgbm_envioD_semilla{i}.txt'))
    bt.to_csv(MODELOS / 'backtest_agosto.csv', index=False)
    print('5/5 motivos del score y ficha')
    mot = motivos(m0, sep, cols)
    radar = sep[FICHA].copy(); radar['PEOR_CALIFICACION_RCC_ULT12M'] = radar['PEOR_CALIFICACION_RCC_ULT12M'].astype(str)
    radar.insert(1, 'PROBABILIDAD', p); radar = pd.concat([radar, mot], axis=1)
    radar.to_csv(PROCESADO / 'radar_septiembre.csv.gz', index=False)
    tasas = tr.groupby('FECHA').TARGET.mean().round(4).to_dict()
    json.dump({'auc_backtest_agosto': round(auc, 4), 'tasa_target_por_mes': tasas,
               'clientes_septiembre': int(len(sep)), 'validacion_septiembre': val},
              open(PROCESADO / 'metricas.json', 'w'), indent=2, ensure_ascii=False, default=str)
    (MODELOS / 'metricas.json').write_text((PROCESADO / 'metricas.json').read_text(encoding='utf-8'), encoding='utf-8')
    print('Listo. Archivos en outputs/ y models/')


if __name__ == '__main__':
    main()
