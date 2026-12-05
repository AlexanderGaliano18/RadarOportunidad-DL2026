"""Carga y validación de datos. `cargar_datos` acepta CSV (o .csv.gz) o una base SQLite
sin que cambie el resto del código."""
import sqlite3
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
DATA = RAIZ / 'data'            # aquí van entrenamiento.csv, prueba.csv y plantilla_envio.csv
PROCESADO = RAIZ / 'outputs'    # resultados del pipeline (los lee la app)
MODELOS = RAIZ / 'models'

COLUMNAS_CLAVE = ['ID_REGISTRO', 'FECHA', 'INGRESO', 'SALCAP_TOT_RCC', 'NROENT_TOT_RCC', 'SOW_ENT']


def cargar_datos(fuente, tabla=None):
    """fuente = ruta a .csv / .csv.gz, o ruta a .db/.sqlite (con `tabla`)."""
    fuente = Path(fuente)
    if not fuente.exists() and Path(str(fuente) + '.gz').exists():
        fuente = Path(str(fuente) + '.gz')
    if not fuente.exists():
        raise FileNotFoundError(f'No se encontró {fuente.name}: copia los archivos de la competencia en la carpeta data/')
    if fuente.suffix in ('.db', '.sqlite'):
        with sqlite3.connect(fuente) as con:
            return pd.read_sql(f'SELECT * FROM {tabla}', con)
    return pd.read_csv(fuente)


def validar(df, previo=None):
    """Chequeos básicos: esquema, faltantes, rangos y deriva de medianas vs el mes anterior."""
    rep = {}
    faltan = [c for c in COLUMNAS_CLAVE if c not in df.columns]
    rep['columnas_faltantes'] = faltan
    rep['filas'] = len(df)
    rep['ids_duplicados'] = int(df['ID_REGISTRO'].duplicated().sum())
    rep['faltantes_%'] = (df.isna().mean() * 100).round(2).loc[lambda s: s > 0].to_dict()
    rep['avance_negativo'] = int((df.get('AVANCE_MONTO_MAX', pd.Series(dtype=float)) < 0).sum())
    if previo is not None:
        num = [c for c in df.select_dtypes('number').columns if c in previo.columns and c != 'TARGET']
        m1, m0 = df[num].median(), previo[num].median()
        deriva = ((m1 - m0).abs() / m0.abs().replace(0, pd.NA) * 100).dropna()
        rep['deriva_mediana_max_%'] = round(float(deriva.max()), 2) if len(deriva) else 0.0
        rep['variables_con_deriva_>10%'] = deriva[deriva > 10].round(1).to_dict()
    return rep
