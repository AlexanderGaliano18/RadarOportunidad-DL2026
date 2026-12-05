"""Radar de oportunidad — MVP Data League 2026 · Reto 1.
Dashboard de campaña + espacio de trabajo del asesor + vista técnica de administrador (login).

    streamlit run app.py
"""
import json
import math
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from src.reglas import ACCIONES, ORDEN_GRUPOS, asignar_grupo, semaforo

PROC = Path(__file__).parent / 'outputs'
st.set_page_config(page_title='Radar de oportunidad', page_icon='📡', layout='wide', initial_sidebar_state='collapsed')

try:  # credenciales de demo; en Streamlit Cloud se cambian en Settings → Secrets
    ADMIN_USER, ADMIN_PASS = st.secrets['admin_user'], st.secrets['admin_pass']
except Exception:
    ADMIN_USER, ADMIN_PASS = 'admin', 'admin123'


# ------------------------------------------------------------------ estilo (azul marino + turquesa + dorado)
NAVY, TEAL, TEAL_D, ORO, GRIS, TINTA, SUAVE = '#0F172A', '#14B8A6', '#0F766E', '#F5B700', '#CBD5E1', '#0F172A', '#64748B'
AZUL = TEAL
COL_GRUPO = dict(zip(ORDEN_GRUPOS, ['#0F766E', '#14B8A6', '#5EEAD4', '#CCFBF1', '#E2E8F0']))
COL_SEM = {'Verde': '#16A34A', 'Amarillo': '#F5B700', 'Rojo': '#DC2626'}
st.markdown("""
<style>
#MainMenu, footer {visibility: hidden;} header[data-testid="stHeader"] {display: none;}
.stApp {background: #F1F5F9;}
.block-container {padding-top: 1rem; padding-bottom: 2rem; max-width: 1440px;}
.nav {background: #0F172A; border-radius: 14px; padding: 14px 22px; display: flex; align-items: center; justify-content: space-between; margin-bottom: 10px;}
.nav .logo {color: #fff; font-weight: 800; font-size: 1.25rem;} .nav .logo span {color: #14B8A6;}
.nav .der {text-align: right; color: #94A3B8; font-size: .8rem; line-height: 1.25;} .nav .der b {color: #fff; font-size: .95rem;}
div[data-baseweb="tab-list"] {gap: 8px;}
button[data-baseweb="tab"] {background: #fff; border-radius: 10px; padding: 6px 16px; border: 1px solid #E2E8F0;}
button[data-baseweb="tab"] p {font-weight: 650; color: #334155; font-size: .98rem;}
button[data-baseweb="tab"][aria-selected="true"] {background: #14B8A6; border-color: #14B8A6;}
button[data-baseweb="tab"][aria-selected="true"] p {color: #fff;}
div[data-baseweb="tab-highlight"], div[data-baseweb="tab-border"] {display: none !important;}
.kpi {background: #fff; border-radius: 16px; padding: 16px 18px; min-height: 118px; border: 1px solid #E2E8F0;}
.kpi .lab {font-size: .85rem; color: #475569; font-weight: 600;}
.kpi .val {font-size: 2rem; font-weight: 800; color: #0F172A; line-height: 1.15; margin-top: 6px;}
.kpi .sub {font-size: .82rem; color: #64748B; margin-top: 4px;}
.kpi .ico {float: right; font-size: 1.25rem;}
.kpi.dark {background: #0F172A; border-color: #0F172A;} .kpi.dark .lab {color: #CBD5E1;} .kpi.dark .val {color: #F5B700;} .kpi.dark .sub {color: #94A3B8;}
.kpi.teal .val {color: #0D9488;} .kpi.oro .val {color: #CA8A04;}
.up {color: #0D9488; font-weight: 700;}
div[data-testid="stVerticalBlockBorderWrapper"] {background: #fff; border-radius: 16px !important; border-color: #E2E8F0 !important;}
.ptit {font-size: 1.05rem; font-weight: 750; color: #0F172A;}
.badge {display:inline-block; padding: 3px 10px; border-radius: 8px; font-size: .78rem; font-weight: 700;}
.b-teal {background: #14B8A6; color: #fff;} .b-tealsoft {background: #CCFBF1; color: #0F766E;} .b-oro {background: #FEF3C7; color: #92400E;}
.b-verde {background: #DCFCE7; color: #166534;} .b-amar {background: #FEF3C7; color: #92400E;} .b-gris {background: #F1F5F9; color: #475569;} .b-rojo {background: #FEE2E2; color: #B91C1C;}
.strip {background: #fff; border: 1px solid #E2E8F0; border-radius: 14px; padding: 12px 18px; display: flex; align-items: center; gap: 18px; margin-bottom: 14px;}
.strip .t {font-weight: 750; white-space: nowrap;} .strip .bar {flex: 1; height: 10px; background: #E2E8F0; border-radius: 999px; overflow: hidden;}
.strip .bar div {height: 100%; background: #14B8A6; border-radius: 999px;}
.pill {padding: 5px 12px; border-radius: 999px; font-size: .85rem; font-weight: 650; white-space: nowrap;}
.card {background: #fff; border: 1px solid #E2E8F0; border-radius: 18px; padding: 22px 26px;}
.sig {color: #0D9488; font-size: .8rem; font-weight: 800; letter-spacing: .12em;}
.cliente {font-size: 2.1rem; font-weight: 800; color: #0F172A; margin: 2px 0;}
.sub2 {color: #64748B; font-size: .95rem;}
.prob {font-size: 3.8rem; font-weight: 800; color: #14B8A6; line-height: 1; text-align: right;}
.probl {color: #475569; font-size: .85rem; text-align: right;}
.oferta {background: #0F172A; border-radius: 14px; padding: 16px 20px; display: flex; gap: 16px; align-items: center; margin: 16px 0;}
.oferta .coin {width: 52px; height: 52px; border-radius: 999px; background: #F5B700; display: flex; align-items: center; justify-content: center; font-size: 1.5rem;}
.oferta .k {color: #94A3B8; font-size: .75rem; font-weight: 800; letter-spacing: .1em;} .oferta .t {color: #fff; font-size: 1.45rem; font-weight: 800;} .oferta .d {color: #CBD5E1; font-size: .9rem;}
.box {border: 1px solid #E2E8F0; border-radius: 14px; padding: 16px 18px; height: 100%;}
.box .k {color: #64748B; font-size: .78rem; font-weight: 800; letter-spacing: .06em; margin-bottom: 8px;}
.num {display: inline-flex; width: 24px; height: 24px; border-radius: 999px; background: #CCFBF1; color: #0F766E; font-weight: 800; font-size: .8rem; align-items: center; justify-content: center; margin-right: 10px;}
.razon {margin: 8px 0; color: #0F172A;}
.quote {font-style: italic; color: #1E293B; font-size: 1.05rem; line-height: 1.6;}
.tile {background: #F1F5F9; border-radius: 12px; padding: 10px 14px;} .tile .k {font-size: .78rem; color: #475569; font-weight: 600;} .tile .v {font-size: 1.35rem; font-weight: 800; color: #0F172A;}
.ahorro {background: #ECFDF5; border: 1px solid #A7F3D0; border-radius: 12px; padding: 10px 16px; margin: 12px 0 4px 0; display: flex; gap: 22px; align-items: center; flex-wrap: wrap;}
.ahorro .k {font-size: .75rem; color: #047857; font-weight: 800; letter-spacing: .06em;} .ahorro .v {font-size: 1.2rem; font-weight: 800; color: #0F172A;} .ahorro .vv {font-size: 1.2rem; font-weight: 800; color: #15803D;}
.fila {display: flex; align-items: center; gap: 12px; padding: 10px 0; border-bottom: 1px solid #F1F5F9;}
.fila .id {font-weight: 750; color: #0F172A;} .fila .of {font-size: .82rem; color: #64748B;} .fila .pp {margin-left: auto; font-weight: 800; font-size: 1.05rem;}
.cnt {border-radius: 12px; padding: 10px 14px;} .cnt .v {font-size: 1.5rem; font-weight: 800;} .cnt .k {font-size: .85rem;}
.st-key-r_Interesado button {background: #16A34A !important; color: #fff !important; border: none !important; min-height: 64px;}
.st-key-r_Volver button {background: #F5B700 !important; color: #0F172A !important; border: none !important; min-height: 64px;}
.st-key-r_NoContesta button {background: #E2E8F0 !important; color: #0F172A !important; border: none !important; min-height: 64px;}
.st-key-r_NoInteresado button {background: #fff !important; color: #DC2626 !important; border: 2px solid #DC2626 !important; min-height: 64px;}
.st-key-r_Interesado button p, .st-key-r_Volver button p, .st-key-r_NoContesta button p, .st-key-r_NoInteresado button p {font-weight: 800; font-size: 1.05rem;}
.nota {font-size: .82rem; color: #64748B;}
.etq {font-size: .76rem; color: #64748B; text-transform: uppercase; letter-spacing: .05em; font-weight: 700;}
.chipv {display:inline-block; padding: 3px 10px; border-radius: 8px; font-size: .8rem; font-weight: 700; background:#ECFEFF; color:#0F766E; border:1px solid #99F6E4;}
.g2 {display: grid; grid-template-columns: 1fr 1fr; gap: 16px;}
.g4 {display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin-top: 12px;}
.g2c {display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-top: 10px;}
.cab {display: flex; justify-content: space-between; align-items: flex-start; gap: 12px;}
/* ---------- tablets ---------- */
@media (max-width: 1024px) {
  .block-container {padding-left: 1rem; padding-right: 1rem;}
  .kpi .val {font-size: 1.6rem;} .prob {font-size: 3rem;} .cliente {font-size: 1.7rem;}
  .g4 {grid-template-columns: repeat(2, 1fr);}
  .strip {flex-wrap: wrap;} .strip .bar {flex-basis: 100%; order: 3;}
  div[data-testid="stPopover"] button p {font-size: .85rem;}
  .fila .of {font-size: .75rem;}
}
/* ---------- móviles ---------- */
@media (max-width: 640px) {
  div[data-testid="stPopover"] button {min-height: 42px;}
  .block-container {padding: .6rem .6rem 2rem .6rem;}
  .nav {flex-direction: column; align-items: flex-start; gap: 6px; padding: 12px 14px;}
  .nav .der {text-align: left;}
  .card {padding: 16px 14px;}
  .cab {flex-direction: column;}
  .prob, .probl {text-align: left;} .prob {font-size: 2.6rem;}
  .cliente {font-size: 1.4rem;}
  .g2 {grid-template-columns: 1fr;}
  .g4 {grid-template-columns: 1fr 1fr; gap: 8px;}
  .tile .v {font-size: 1.1rem;}
  .oferta {padding: 12px 14px;} .oferta .t {font-size: 1.15rem;} .oferta .coin {width: 40px; height: 40px; font-size: 1.1rem;}
  .quote {font-size: .98rem;}
  .ahorro {gap: 12px;} .ahorro .v, .ahorro .vv {font-size: 1.05rem;}
  .strip {gap: 8px;} .pill {font-size: .75rem; padding: 4px 9px;}
  .kpi {min-height: auto;} .kpi .val {font-size: 1.45rem;}
  button[data-baseweb="tab"] p {font-size: .85rem !important;}
  .fila .of {display: none;}
}
</style>""", unsafe_allow_html=True)


def kpi(col, ico, lab, val, sub='', estilo=''):
    col.markdown(f'<div class="kpi {estilo}"><span class="ico">{ico}</span><div class="lab">{lab}</div>'
                 f'<div class="val">{val}</div><div class="sub">{sub}</div></div>', unsafe_allow_html=True)


def n(x, d=0):
    return f'{x:,.{d}f}'.replace(',', ' ')


def soles(x):
    return 'S/ ' + n(x) if pd.notna(x) else 's/d'




def caja(titulo, nota=''):
    c = st.container(border=True)
    c.markdown(f'<div class="ptit">{titulo}</div><div class="nota" style="font-size:.82rem;color:#64748B">{nota}</div>', unsafe_allow_html=True)
    return c


def chart(c, h=260):
    return c.properties(height=h, background='#FFFFFF').configure_view(stroke=None).configure_axis(
        labelColor=SUAVE, titleColor=SUAVE, gridColor='#EEF2F7', domainColor='#CBD5E1', labelFontSize=12, titleFontSize=12
    ).configure_legend(labelColor=TINTA, titleColor=SUAVE, orient='bottom')


# ------------------------------------------------------------------ textos del asesor
FRASES = {
    'Entidades con consumo directo (3M)': 'Tiene créditos de consumo en varias entidades',
    'Entidades con deuda (multibanca)': 'Trabaja con varios bancos',
    'Deuda en otras entidades': 'Tiene deuda fuera de nuestro banco',
    'Participación del banco en su deuda': 'La mayor parte de su deuda está en otras entidades',
    'Uso de tarjeta en el sistema': 'Usa activamente sus tarjetas de crédito',
    'Uso de tarjeta / ingreso': 'Usa mucho su tarjeta respecto a su ingreso',
    'Entidades donde usa tarjeta': 'Usa tarjetas de varias entidades',
    'Crecimiento de deuda en 60M': 'Su deuda ha venido creciendo',
    'Desembolsos en 60M': 'Ha pedido créditos con frecuencia',
    'Saldo de convenio (12M)': 'Tiene créditos por convenio',
    'Avance de cuotas pagadas': 'Va avanzado en el pago de su crédito',
    'Meses pendientes por pagar': 'Le quedan pocas cuotas',
    'Meses de vigencia del crédito': 'Tiempo que lleva con su crédito actual',
    'Antigüedad en el sistema': 'Cliente con historia en el sistema financiero',
    'Ticket promedio de desembolso': 'Suele pedir montos altos',
    'Variación de saldo en el sistema (3M)': 'Su deuda en el sistema se movió en los últimos 3 meses',
    'Saldo de consumo promedio (3M)': 'Tiene saldo de consumo activo',
    'Deuda total en el sistema': 'Tiene deuda importante en el sistema',
    'Tasa actual': 'Paga una tasa alta hoy',
}
GUION = {
    'A1 Caliente multibanca': ('Buenos días, le saluda {asesor} del banco. Vemos que maneja créditos en varias entidades. '
                               'Si junta esas deudas en una sola cuota con nosotros, podría pagar alrededor de {ahorro} menos al mes. '
                               '¿Le envío la simulación?'),
    'A2 Caliente leal': ('Buenos días, le saluda {asesor} del banco. Por su buen historial con nosotros tiene un monto '
                         'pre-aprobado para ampliar o renovar su crédito. ¿Le gustaría conocer la cuota?'),
    'B Tibio alto': ('Hola, soy {asesor} del banco 👋 Por ser cliente tiene una oferta de crédito pre-aprobada. '
                     'Si desea, le envío la simulación de su cuota por aquí.'),
    'C Tibio bajo': 'Mensaje automático por SMS/app con el simulador de cuota. No requiere llamada.',
    'D Frío': 'No contactar este mes.',
}
RESULTADOS = {'✅ Interesado': 'Interesado', '📅 Volver a llamar': 'Volver a llamar',
              '❌ No interesado': 'No interesado', '📵 No contesta': 'No contesta'}


def frase(m):
    if m in FRASES:
        return FRASES[m]
    for pre, cuando in (('Cambio 1 mes: ', 'el último mes'), ('Cambio 2 meses: ', 'en los últimos 2 meses')):
        if m.startswith(pre):
            return f'Cambió su {m[len(pre):].lower()} {cuando}'
    return m


def cuota(monto, tea, meses):
    i = (1 + tea) ** (1 / 12) - 1
    return monto * i / (1 - (1 + i) ** -meses) if monto > 0 else 0.0


def simular(c):
    """Compra de deuda si tiene deuda fuera del banco; si no, ampliación por su ticket habitual."""
    ss_ = st.session_state
    if c.DEUDA_OTRAS > 500:
        hoy, banco = cuota(c.DEUDA_OTRAS, ss_.tasa_ref, ss_.plazo), cuota(c.DEUDA_OTRAS, ss_.tasa_banco, ss_.plazo)
        return {'tipo': 'compra', 'monto': c.DEUDA_OTRAS, 'cuota_hoy': hoy, 'cuota_banco': banco, 'ahorro': max(hoy - banco, 0)}
    monto = c.TICKET_PROMEDIO_DESEM_ENT_ULTTOTAL if pd.notna(c.TICKET_PROMEDIO_DESEM_ENT_ULTTOTAL) else 5000
    q = cuota(monto, ss_.tasa_banco, ss_.plazo)
    carga = f'{q / c.INGRESO:.0%}' if pd.notna(c.INGRESO) and c.INGRESO > 0 else 's/d'
    return {'tipo': 'ampliacion', 'monto': monto, 'cuota_banco': q, 'ahorro': 0, 'carga': carga}


# ------------------------------------------------------------------ datos
MOD = Path(__file__).parent / 'models'
REQUERIDAS = ['ID_REGISTRO', 'FECHA', 'INGRESO', 'SALCAP_TOT_RCC', 'SALDO_VIGENTE', 'NROENT_TOT_RCC', 'SOW_ENT',
              'PEOR_CALIFICACION_RCC_ULT12M', 'PEOR_ATRASO_RCC']


def enriquecer(r):
    r = r.copy()
    r['GRUPO'] = asignar_grupo(r.PROBABILIDAD, r.SOW_ENT)
    r['SEMAFORO'] = semaforo(r)
    r['CANAL'] = r.GRUPO.astype(str).map(lambda g: ACCIONES[g][0])
    r['OFERTA'] = r.GRUPO.astype(str).map(lambda g: ACCIONES[g][1])
    r['DEUDA_OTRAS'] = (r.SALCAP_TOT_RCC - r.SALDO_VIGENTE).clip(lower=0)
    return r.sort_values('PROBABILIDAD', ascending=False).reset_index(drop=True)


@st.cache_data
def cargar_local():
    r = enriquecer(pd.read_csv(PROC / 'radar_septiembre.csv.gz')) if (PROC / 'radar_septiembre.csv.gz').exists() else None
    base = PROC if (PROC / 'metricas.json').exists() else MOD
    bt = pd.read_csv(base / 'backtest_agosto.csv') if (base / 'backtest_agosto.csv').exists() else None
    met = json.load(open(base / 'metricas.json', encoding='utf-8')) if (base / 'metricas.json').exists() else {}
    return r, bt, met


def zona_carga(clave):
    """Subir el corte a puntuar (obligatorio) y el histórico (opcional) y puntuarlos con los modelos de models/."""
    act_f = st.file_uploader('Corte a puntuar (formato prueba.csv)', type=['csv', 'gz'], key=f'act-{clave}')
    hist_f = st.file_uploader('Historial opcional (formato entrenamiento.csv)', type=['csv', 'gz'], key=f'hist-{clave}',
                              help='Con el historial se calculan los cambios mes a mes y el score es el del envío D. Sin él funciona, con menos precisión.')
    if st.button('🚀 Puntuar clientes', type='primary', width='stretch', disabled=act_f is None, key=f'btn-{clave}'):
        from src.puntuar import puntuar
        try:
            comp = 'gzip' if act_f.name.endswith('.gz') else None
            actual = pd.read_csv(act_f, compression=comp)
            faltan = [c for c in REQUERIDAS if c not in actual.columns]
            if faltan:
                st.error('Al archivo le faltan columnas: ' + ', '.join(faltan)); return
            hist = None
            if hist_f is not None:
                hist = pd.read_csv(hist_f, compression='gzip' if hist_f.name.endswith('.gz') else None)
            with st.spinner(f'Puntuando {len(actual):,} clientes con el modelo (≈ 15–30 s)…'.replace(',', ' ')):
                radar_n, enl = puntuar(actual, hist)
            ss['radar_subido'] = enriquecer(radar_n)
            ss['fuente'] = f'{act_f.name} · corte {str(actual.FECHA.max())[:7]} · {enl:.0%} con historial'
            ss['resultados'] = {}
            st.rerun()
        except Exception as e:
            st.error(f'No se pudo puntuar el archivo: {e}')


ss = st.session_state
radar_local, bt, met = cargar_local()
radar = ss.get('radar_subido', radar_local)
FUENTE = ss.get('fuente', 'outputs/ · corte septiembre 2025')
DEMO = False
if radar is None:
    # Sin datos reales: modo demo con clientes SINTÉTICOS (cada columna sorteada por separado, ninguna fila es real)
    radar = enriquecer(pd.read_csv(MOD / 'demo_sintetico.csv.gz'))
    FUENTE = 'Modo demo · clientes sintéticos · sube tus datos en 📤'
    DEMO = True

ss.setdefault('resultados', {}); ss.setdefault('admin', False)
for k, v in {'pct': 30, 'prod': 1320, 'factor': 1.0, 'captura': 0.30, 'ticket': 5100, 'margen': 0.03, 'costo_asesor': 4500, 'tasa_ref': 0.45, 'tasa_banco': 0.30, 'plazo': 24}.items():
    ss.setdefault(k, v)
res = ss['resultados']

# ------------------------------------------------------------------ cálculos de campaña
p = (radar.PROBABILIDAD * ss.factor).clip(upper=1)
N = len(radar); esperados = p.sum(); tasa = esperados / N
eleg_mask = radar.SEMAFORO != 'Rojo'
eleg = p[eleg_mask]
n_cont = min(int(round(N * ss.pct / 100)), len(eleg)); esp_c = eleg.head(n_cont).sum()
azar = esp_c / tasa
ase, ase_az = math.ceil(n_cont / ss.prod), math.ceil(azar / ss.prod)
captados = esp_c * ss.captura; ingreso = captados * ss.ticket * ss.margen
costo, costo_az = ase * ss.costo_asesor, ase_az * ss.costo_asesor
prio = radar.GRUPO.astype(str).isin(ORDEN_GRUPOS[:2])


# ------------------------------------------------------------------ barra superior
st.markdown(f"""<div class="nav"><div class="logo">📡 Radar de <span>Oportunidad</span></div>
<div class="der">{'Administrador' if ss.admin else 'Asesor'} · {FUENTE}<br><b>{n(N)} clientes · modelo LightGBM · AUC validado 0,729</b></div></div>""", unsafe_allow_html=True)
a1, a2, a3, a4 = st.columns([2.2, 1, 1, 1])
with a2:
    with st.popover('📤 Cargar datos', width='stretch'):
        zona_carga('menu')
        if 'radar_subido' in ss and radar_local is not None and st.button('Volver a los datos de septiembre', width='stretch'):
            ss.pop('radar_subido'); ss.pop('fuente', None); st.rerun()
with a3:
    with st.popover('⚙️ Supuestos', width='stretch'):
        st.slider('Tasa que hoy paga en otras entidades (TEA)', 0.15, 1.20, key='tasa_ref', step=0.01)
        st.slider('Tasa que ofrece el banco (TEA)', 0.10, 0.80, key='tasa_banco', step=0.01)
        st.number_input('Plazo de la oferta (meses)', 6, 72, key='plazo', step=6)
        st.slider('Factor estacional', 0.5, 2.0, key='factor', step=0.05, help='1,0 = mes normal. Julio 2025 fue 1,45×.')
        st.caption('Los parámetros de campaña están en Vista gerente.')
with a4:
    if ss.admin:
        if st.button('Cerrar sesión', width='stretch'):
            ss.admin = False; st.rerun()
    else:
        with st.popover('🔐 Administrador', width='stretch'):
            with st.form('login'):
                u = st.text_input('Usuario'); pw = st.text_input('Contraseña', type='password')
                if st.form_submit_button('Entrar', width='stretch'):
                    if u == ADMIN_USER and pw == ADMIN_PASS:
                        ss.admin = True; st.rerun()
                    else:
                        st.error('Usuario o contraseña incorrectos')

nombres = ['📊 Dashboard', '📞 Mi cola de llamadas']
if ss.admin:
    nombres += ['👔 Vista gerente', '✅ Backtest', '🧪 Calidad de datos']
tabs = st.tabs(nombres)

with tabs[0]:
    if DEMO:
        st.info('🧪 **Modo demo** con clientes sintéticos para mostrar el flujo. Para usar la cartera real, sube `prueba.csv` en **📤 Cargar datos** (arriba a la derecha).')
    lay = 'A'
    if lay.startswith('B'):
        izq_k, cont = st.columns([1, 3.3], gap='medium')
        k = [izq_k] * 5
    else:
        k = st.columns(5) if lay.startswith('A') else (st.columns(3) + st.columns(2))
        cont = st.container()
    kpi(k[0], '🎯', 'Desembolsos esperados', n(esperados), f'tasa de {tasa:.1%} sobre {n(N)} clientes')
    kpi(k[1], '🔥', 'Clientes prioritarios', n(prio.sum()), f'grupos A1 + A2 · {p[prio].sum() / esperados:.0%} de los desembolsos')
    kpi(k[2], '📞', f'Lista de llamadas ({ss.pct} %)', n(n_cont), f'captura el <span class="up">{esp_c / esperados:.0%}</span> de los desembolsos')
    kpi(k[3], '✂️', 'Llamadas evitadas', n(max(azar - n_cont, 0)), f'<span class="up">−{1 - n_cont / azar:.0%}</span> frente a llamar al azar')
    kpi(k[4], '👥', 'Asesores necesarios', n(ase), f'<span class="up">{ase - ase_az}</span> vs {ase_az} al azar')
    st.write('')
    with cont:

        g = radar.assign(p=p).groupby('GRUPO', observed=False).agg(Clientes=('p', 'size'), Desembolsos=('p', 'sum')).reset_index()
        g['Grupo'] = g.GRUPO.astype(str); g['Canal'] = g.Grupo.map(lambda x: ACCIONES[x][0])
        g['pct'] = g.Desembolsos / esperados
        escala = alt.Scale(domain=ORDEN_GRUPOS, range=list(COL_GRUPO.values()))

        if lay.startswith('A'):
            c1, c2, c3 = st.columns([1.05, 1.35, 1])
        else:
            c1, c2 = st.columns(2); c3 = st.container()
        with c1:
            with caja('Cartera por grupo', 'Clientes en cada nivel de prioridad'):
                dona = alt.Chart(g).mark_arc(innerRadius=50, outerRadius=88, stroke='#fff', strokeWidth=2).encode(
                    theta='Clientes:Q', color=alt.Color('Grupo:N', scale=escala, sort=ORDEN_GRUPOS, title=None, legend=alt.Legend(columns=2)),
                    order=alt.Order('GRUPO:O'), tooltip=['Grupo', alt.Tooltip('Clientes:Q', format=',')])
                st.altair_chart(chart(dona, 280), width='stretch')
        with c2:
            with caja('Dónde están los desembolsos', 'Desembolsos esperados en octubre por grupo'):
                barras = alt.Chart(g).mark_bar(cornerRadiusTopLeft=6, cornerRadiusTopRight=6).encode(
                    x=alt.X('Grupo:N', sort=ORDEN_GRUPOS, title=None, axis=alt.Axis(labelAngle=0, labelExpr="split(datum.label, ' ')[0]")),
                    y=alt.Y('Desembolsos:Q', title=None), color=alt.Color('Grupo:N', scale=escala, legend=None),
                    tooltip=['Grupo', 'Canal', alt.Tooltip('Desembolsos:Q', format=',.0f'), alt.Tooltip('pct:Q', format='.0%', title='% del total')])
                txt = barras.mark_text(dy=-8, color=TINTA, fontWeight=600).encode(text=alt.Text('pct:Q', format='.0%'), color=alt.value(TINTA))
                st.altair_chart(chart(barras + txt, 280), width='stretch')
        with c3:
            with caja('Semáforo de elegibilidad', 'Riesgo: quién puede recibir oferta'):
                sem = radar.SEMAFORO.astype(str).value_counts().reindex(['Verde', 'Amarillo', 'Rojo']).rename_axis('Semáforo').reset_index(name='Clientes')
                sb = alt.Chart(sem).mark_bar(cornerRadiusEnd=6, height=34).encode(
                    y=alt.Y('Semáforo:N', sort=['Verde', 'Amarillo', 'Rojo'], title=None),
                    x=alt.X('Clientes:Q', title=None, axis=None),
                    color=alt.Color('Semáforo:N', scale=alt.Scale(domain=list(COL_SEM), range=list(COL_SEM.values())), legend=None))
                st.altair_chart(chart(sb + sb.mark_text(align='left', dx=6, color=TINTA, fontWeight=600).encode(
                    text=alt.Text('Clientes:Q', format=','), color=alt.value(TINTA)), 200), width='stretch')
                st.caption('🔴 Rojo: Deficiente/Dudoso/Pérdida o atraso > 30 días → no se ofrece. 🟡 Amarillo: revisar capacidad de pago.')

        c4, c5 = st.columns([1.4, 1]) if not lay.startswith('B') else (st.container(), st.container())
        with c4:
            with caja('Distribución del score', 'Cuántos clientes hay en cada nivel de probabilidad; las líneas marcan los cortes de grupo'):
                hist = radar.assign(p=p, Grupo=radar.GRUPO.astype(str))
                h = alt.Chart(hist).mark_bar().encode(
                    x=alt.X('p:Q', bin=alt.Bin(step=0.025), title='Probabilidad de desembolso', axis=alt.Axis(format='%')),
                    y=alt.Y('count():Q', title='Clientes', stack=True),
                    color=alt.Color('Grupo:N', scale=escala, sort=ORDEN_GRUPOS, legend=None), tooltip=['Grupo', alt.Tooltip('count():Q', title='Clientes')])
                cortes = alt.Chart(pd.DataFrame({'x': [0.12, 0.25, 0.40]})).mark_rule(strokeDash=[4, 4], color=SUAVE).encode(x='x:Q')
                st.altair_chart(chart(h + cortes, 250), width='stretch')
        with c5:
            with caja('Qué empuja el score', 'Motivo principal más frecuente entre los clientes prioritarios'):
                mot = radar[prio].MOTIVO_1.dropna().map(frase).value_counts().head(6).rename_axis('Motivo').reset_index(name='Clientes')
                mb = alt.Chart(mot).mark_bar(color=AZUL, cornerRadiusEnd=5).encode(
                    y=alt.Y('Motivo:N', sort='-x', title=None, axis=alt.Axis(labelLimit=260)), x=alt.X('Clientes:Q', title=None))
                st.altair_chart(chart(mb, 250), width='stretch')

        with caja('Top 15 oportunidades del mes', 'Clientes con mayor probabilidad y semáforo verde: empezar por aquí'):
            top = radar[radar.SEMAFORO == 'Verde'].head(15).copy()
            top['Prob.'] = top.PROBABILIDAD * 100
            top['Por qué'] = top.MOTIVO_1.map(lambda m: frase(m) if isinstance(m, str) else '')
            st.dataframe(top[['ID_REGISTRO', 'GRUPO', 'Prob.', 'OFERTA', 'CANAL', 'DEUDA_OTRAS', 'NROENT_TOT_RCC', 'Por qué']].rename(columns={
                'ID_REGISTRO': 'Cliente', 'GRUPO': 'Grupo', 'OFERTA': 'Qué ofrecer', 'CANAL': 'Canal',
                'DEUDA_OTRAS': 'Deuda en otros bancos', 'NROENT_TOT_RCC': 'Bancos'}),
                hide_index=True, width='stretch',
                column_config={'Prob.': st.column_config.ProgressColumn(format='%.0f %%', min_value=0, max_value=100),
                               'Deuda en otros bancos': st.column_config.NumberColumn(format='S/ %.0f')})
            st.caption('Valores esperados según el score de septiembre. Ningún grupo ni acción usa género, estado civil ni edad.')


# ================================================================== MI COLA DE LLAMADAS
with tabs[1]:
    with st.expander('👤 Mi jornada: nombre, número de asesor, meta y canal', expanded=False):
        f = st.columns([1.3, 1, 1, 1, 1.4])
        nombre = f[0].text_input('Tu nombre', 'Asesor')
        n_ase = f[1].number_input('Asesores', 1, 100, 16)
        mi = f[2].number_input('Tu número', 1, int(n_ase), 1)
        meta = f[3].number_input('Meta del día', 10, 200, 40, 5)
        canal = f[4].selectbox('Canal', ['Llamada de asesor', 'WhatsApp + seguimiento'])
    pool = radar[(radar.CANAL == canal) & (radar.SEMAFORO != 'Rojo')].reset_index(drop=True)
    mia = pool[pool.index % n_ase == (mi - 1)]
    pend = mia[~mia.ID_REGISTRO.isin(res)]
    hechos_ids = [i for i in mia.ID_REGISTRO if i in res]
    cnt = pd.Series([res[i] for i in hechos_ids]).value_counts() if hechos_ids else pd.Series(dtype=int)
    c_int, c_vol, c_noc, c_noi = (int(cnt.get(x, 0)) for x in ['Interesado', 'Volver a llamar', 'No contesta', 'No interesado'])
    st.markdown(f"""<div class="strip"><div class="t">Hoy: {len(hechos_ids)} de {meta} llamadas</div>
<div class="bar"><div style="width:{min(len(hechos_ids) / meta, 1) * 100:.0f}%"></div></div>
<span class="pill b-verde">{c_int} interesados</span><span class="pill b-amar">{c_vol} volver a llamar</span>
<span class="pill b-gris">{c_noc} no contestan</span><span class="pill b-rojo">{c_noi} no interesados</span></div>""", unsafe_allow_html=True)

    izq, der = st.columns([2.45, 1], gap='medium')
    with izq:
        if pend.empty:
            st.success('¡Terminaste tu cola! 🎉')
        else:
            c = pend.iloc[0]; pr = c.PROBABILIDAD; sem = str(c.SEMAFORO); grupo = str(c.GRUPO)
            nivel = 'ALTA' if pr >= 0.40 else 'MEDIA' if pr >= 0.25 else 'BAJA'
            sem_html = '<span class="badge b-verde">● Apto para ofrecer</span>' if sem == 'Verde' else '<span class="badge b-amar">● Revisar capacidad de pago</span>'
            desc = {'A1 Caliente multibanca': 'Unificar sus créditos de otros bancos en una sola cuota',
                    'A2 Caliente leal': 'Ampliar o renovar su crédito con nosotros',
                    'B Tibio alto': 'Oferta pre-aprobada con simulación de cuota'}.get(grupo, c.OFERTA)
            mots = [frase(x) for x in [c.MOTIVO_1, c.MOTIVO_2, c.MOTIVO_3] if isinstance(x, str) and x] or ['Su perfil se parece al de clientes que sí tomaron crédito']
            razones = ''.join(f'<div class="razon"><span class="num">{i + 1}</span>{m}</div>' for i, m in enumerate(mots))
            sim = simular(c)
            guion = GUION[grupo].format(asesor=nombre, ahorro=soles(sim['ahorro']))
            if sim['tipo'] == 'compra':
                sim_html = (f'<div class="ahorro"><div><div class="k">💡 HOY PAGA APROX.</div><div class="v">{soles(sim["cuota_hoy"])}/mes</div></div>'
                            f'<div><div class="k">CON NOSOTROS</div><div class="v">{soles(sim["cuota_banco"])}/mes</div></div>'
                            f'<div><div class="k">AHORRA</div><div class="vv">{soles(sim["ahorro"])}/mes</div></div>'
                            f'<div class="nota">sobre {soles(sim["monto"])} · TEA {ss.tasa_ref:.0%} → {ss.tasa_banco:.0%} · {ss.plazo} meses</div></div>')
            else:
                sim_html = (f'<div class="ahorro"><div><div class="k">💡 MONTO SUGERIDO</div><div class="v">{soles(sim["monto"])}</div></div>'
                            f'<div><div class="k">CUOTA</div><div class="v">{soles(sim["cuota_banco"])}/mes</div></div>'
                            f'<div><div class="k">CUOTA / INGRESO</div><div class="vv">{sim["carga"]}</div></div>'
                            f'<div class="nota">TEA {ss.tasa_banco:.0%} · {ss.plazo} meses</div></div>')
            otros = soles(c.DEUDA_OTRAS)
            cred5 = int(c.NRO_DESEMBOLSOS_ENT_ULT60M) if pd.notna(c.NRO_DESEMBOLSOS_ENT_ULT60M) else 0
            st.markdown(f"""<div class="card">
<div class="cab">
<div><div class="sig">SIGUIENTE LLAMADA · {len(hechos_ids) + 1} DE {meta}</div><div class="cliente">Cliente {c.ID_REGISTRO}</div>
<div class="sub2">{c.CANAL} · {grupo}</div><div style="margin-top:8px"><span class="badge b-teal">{grupo.replace(' ', ' · ', 1)}</span> {sem_html}</div></div>
<div><div class="prob">{pr:.0%}</div><div class="probl">probabilidad de pedir crédito<br>este mes · <b>{nivel}</b></div></div></div>
<div class="oferta"><div class="coin">💳</div><div><div class="k">QUÉ OFRECER</div><div class="t">{c.OFERTA}</div><div class="d">{desc}</div></div></div>
<div class="g2">
<div class="box"><div class="k">POR QUÉ LO LLAMAS</div>{razones}</div>
<div class="box"><div class="k">QUÉ DECIR</div><div class="quote">“{guion}”</div></div></div>
{sim_html}
<div class="g4">
<div class="tile"><div class="k">Bancos con deuda</div><div class="v">{int(c.NROENT_TOT_RCC)}</div></div>
<div class="tile"><div class="k">Deuda en otros bancos</div><div class="v">{otros}</div></div>
<div class="tile"><div class="k">Avance de cuotas</div><div class="v">{c.AVANCE_CUO_TOT:.0f}%</div></div>
<div class="tile"><div class="k">Créditos en 5 años</div><div class="v">{cred5}</div></div></div></div>""", unsafe_allow_html=True)
            if sem == 'Amarillo':
                st.warning('Antes de cerrar: confirma ingresos y que la nueva cuota no supere su capacidad de pago.')
            b = st.columns([1.2, 1, 1, 1])
            botones = [('r_Interesado', '✔ Interesado · pasa a evaluación', 'Interesado'), ('r_Volver', '↻ Volver a llamar', 'Volver a llamar'),
                       ('r_NoContesta', '✆ No contesta', 'No contesta'), ('r_NoInteresado', '✕ No interesado', 'No interesado')]
            for col, (key, etq, valor) in zip(b, botones):
                if col.button(etq, key=key, width='stretch'):
                    res[c.ID_REGISTRO] = valor; st.rerun()
    with der:
        filas = ''
        for _, r in pend.iloc[1:7].iterrows():
            g0 = str(r.GRUPO).split()[0]
            cls = 'b-teal' if g0 in ('A1', 'A2') else 'b-tealsoft'
            filas += (f'<div class="fila"><span class="badge {cls}" style="min-width:38px;text-align:center">{g0}</span>'
                      f'<div><div class="id">{r.ID_REGISTRO}</div><div class="of">{r.OFERTA}</div></div><div class="pp">{r.PROBABILIDAD:.0%}</div></div>')
        st.markdown(f"""<div class="card" style="padding:18px 20px"><div class="ptit">Siguen en tu cola</div>
<div class="nota">Ordenados por probabilidad · sin clientes en riesgo</div>{filas}
<div class="nota" style="margin-top:10px">Los grupos B y C salen por WhatsApp y SMS automáticos; no entran a la cola de llamadas.</div></div>""", unsafe_allow_html=True)
        st.write('')
        st.markdown(f"""<div class="card" style="padding:18px 20px"><div class="ptit">Ya llamados hoy</div>
<div class="g2c">
<div class="cnt" style="background:#DCFCE7;color:#166534"><div class="v">{c_int}</div><div class="k">Interesados</div></div>
<div class="cnt" style="background:#FEF3C7;color:#92400E"><div class="v">{c_vol}</div><div class="k">Volver a llamar</div></div>
<div class="cnt" style="background:#F1F5F9;color:#475569"><div class="v">{c_noc}</div><div class="k">No contestan</div></div>
<div class="cnt" style="background:#FEE2E2;color:#B91C1C"><div class="v">{c_noi}</div><div class="k">No interesados</div></div></div></div>""", unsafe_allow_html=True)
        if res:
            rr = pd.DataFrame({'ID_REGISTRO': list(res), 'Resultado': list(res.values())})
            st.download_button('⬇️ Descargar mis resultados', rr.to_csv(index=False).encode('utf-8'), 'resultados_llamadas.csv', 'text/csv', width='stretch')
            if st.button('↩️ Deshacer último', width='stretch'):
                res.pop(list(res)[-1]); st.rerun()
    st.caption('Ningún criterio usa género, estado civil ni edad. Los resultados viven mientras la sesión esté abierta: descárgalos antes de cerrar.')

if not ss.admin:
    st.stop()


# ================================================================== VISTA GERENTE
with tabs[2]:
    pz, cz = st.columns([1, 3.3], gap='medium')
    with pz:
        with st.container(border=True):
            st.markdown('<div class="sig">PARÁMETROS DE CAMPAÑA</div>', unsafe_allow_html=True)
            st.slider('% de cartera a contactar', 5, 100, key='pct', step=5)
            st.number_input('Contactos por asesor / mes (supuesto)', 100, 5000, key='prod', step=20)
            st.slider('Tasa de captura del banco (supuesto)', 0.05, 1.0, key='captura', step=0.05)
            st.number_input('Ticket promedio (S/)', 500, 100000, key='ticket', step=100)
            st.slider('Margen neto (supuesto)', 0.01, 0.30, key='margen', step=0.01)
            st.number_input('Costo por asesor / mes (S/)', 500, 20000, key='costo_asesor', step=100)
            lista = radar.assign(p=p)[eleg_mask].head(n_cont)[['ID_REGISTRO', 'GRUPO', 'p', 'SEMAFORO', 'CANAL', 'OFERTA', 'MOTIVO_1', 'MOTIVO_2', 'MOTIVO_3']]
            st.download_button('⬇️ Exportar lista al CRM', lista.to_csv(index=False).encode('utf-8'), 'lista_campana_octubre.csv', 'text/csv', width='stretch', type='primary')
        semc = radar.SEMAFORO.astype(str).value_counts()
        st.markdown(f"""<div class="card" style="padding:16px 18px;margin-top:12px"><div class="ptit">Semáforo de riesgo</div><div class="nota">Separado del score de propensión</div>
<div class="cnt" style="background:#DCFCE7;color:#166534;margin-top:8px;display:flex;justify-content:space-between"><b>Verde · contactar</b><b>{n(semc.get('Verde', 0))}</b></div>
<div class="cnt" style="background:#FEF3C7;color:#92400E;margin-top:8px;display:flex;justify-content:space-between"><b>Amarillo · revisar</b><b>{n(semc.get('Amarillo', 0))}</b></div>
<div class="cnt" style="background:#FEE2E2;color:#B91C1C;margin-top:8px;display:flex;justify-content:space-between"><b>Rojo · excluidos</b><b>{n(semc.get('Rojo', 0))}</b></div></div>""", unsafe_allow_html=True)
    with cz:
        st.markdown('<div style="font-size:1.6rem;font-weight:800">Plan de campaña · octubre 2025 <span class="badge b-oro">ESPERADO SEGÚN EL SCORE</span></div><div class="nota">Mueve los parámetros y los resultados se recalculan</div>', unsafe_allow_html=True)
        st.write('')
        colocacion = captados * ss.ticket
        k = st.columns(5)
        kpi(k[0], '', 'Desembolsos esperados', n(esperados), 'en toda la cartera')
        kpi(k[1], '', 'Clientes a contactar', n(n_cont), f'captan el {esp_c / esperados:.0%} ({n(esp_c)})')
        kpi(k[2], '', 'Llamadas evitadas', f'−{1 - n_cont / azar:.0%}', f'vs {n(azar)} al azar', 'teal')
        kpi(k[3], '', 'Asesores necesarios', f'{ase} <span style="font-size:1rem;color:#94A3B8">vs {ase_az}</span>', f'{ase_az - ase} liberados')
        kpi(k[4], '', 'Colocación esperada', f'S/ {colocacion / 1e6:.1f}M', f'{n(esp_c)} × {ss.captura:.0%} × {soles(ss.ticket)}', 'dark')
        st.write('')
        g1, g2 = st.columns([1.25, 1])
        with g1:
            with caja('¿Por qué no llamar a todos?', '% de desembolsos esperados según % de cartera contactada, ordenada por score'):
                cur = pd.DataFrame({'x': (pd.RangeIndex(1, N + 1) / N), 'y': (p.cumsum() / esperados).values}).iloc[::200]
                area = alt.Chart(cur).mark_area(line={'color': TEAL, 'strokeWidth': 3}, color=alt.Gradient(gradient='linear', stops=[
                    alt.GradientStop(color='#FFFFFF', offset=0), alt.GradientStop(color='#CCFBF1', offset=1)], x1=1, x2=1, y1=1, y2=0)).encode(
                    x=alt.X('x:Q', axis=alt.Axis(format='%', title=None)), y=alt.Y('y:Q', axis=alt.Axis(format='%', title=None)))
                azr = alt.Chart(pd.DataFrame({'x': [0, 1], 'y': [0, 1]})).mark_line(strokeDash=[5, 5], color='#94A3B8').encode(x='x:Q', y='y:Q')
                pto = pd.DataFrame({'x': [ss.pct / 100], 'y': [esp_c / esperados], 't': [f'{ss.pct}% contactado → {esp_c / esperados:.0%} de desembolsos']})
                punto = alt.Chart(pto).mark_point(filled=True, size=160, color=ORO).encode(x='x:Q', y='y:Q')
                regla = alt.Chart(pto).mark_rule(color=ORO, strokeDash=[3, 3]).encode(x='x:Q')
                etq = alt.Chart(pto).mark_text(align='left', dx=10, dy=24, fontWeight=700, color=NAVY).encode(x='x:Q', y='y:Q', text='t:N')
                st.altair_chart(chart(area + azr + regla + punto + etq, 270), width='stretch')
        with g2:
            gg = radar.assign(p=p).groupby('GRUPO', observed=False).agg(cl=('p', 'size'), d=('p', 'sum')).reset_index()
            filas = ''
            for _, r in gg.iterrows():
                gname = str(r.GRUPO); cod, nom = gname.split(' ', 1); pc = r.d / esperados
                filas += (f'<div class="fila"><span class="badge" style="background:{COL_GRUPO[gname]};color:{"#fff" if cod in ("A1","A2") else "#0F766E"};min-width:34px;text-align:center">{cod}</span>'
                          f'<div style="width:46%"><div class="id">{nom}</div><div class="of">{n(r.cl)} clientes · {ACCIONES[gname][0]}</div></div>'
                          f'<div style="flex:1;height:8px;background:#F1F5F9;border-radius:999px"><div style="width:{pc / 0.4 * 100:.0f}%;max-width:100%;height:8px;background:{COL_GRUPO[gname] if cod != "D" else "#CBD5E1"};border-radius:999px"></div></div>'
                          f'<div class="pp" style="margin-left:10px">{pc:.0%}</div></div>')
            st.markdown(f'<div class="card" style="padding:18px 20px"><div class="ptit">A quién y por qué canal</div><div class="nota">% de desembolsos esperados por grupo</div>{filas}</div>', unsafe_allow_html=True)
        st.write('')
        hechos = pd.Series(list(res.values())).value_counts() if res else pd.Series(dtype=int)
        k = st.columns(4)
        kpi(k[0], '', 'Llamadas hechas (sesión)', len(res), 'registradas por los asesores')
        kpi(k[1], '', 'Contestaron', len(res) - int(hechos.get('No contesta', 0)), '')
        kpi(k[2], '', 'Interesados', int(hechos.get('Interesado', 0)), 'pasan a evaluación', 'teal')
        kpi(k[3], '', 'ROI de campaña', f'{(ingreso - costo) / costo:.0%}', f'al azar {(ingreso - costo_az) / costo_az:.0%} · margen {ss.margen:.0%}', 'dark')


# ================================================================== BACKTEST
with tabs[3]:
    st.markdown('<div style="font-size:1.6rem;font-weight:800">¿Funciona? Lo probamos con agosto <span class="badge b-tealsoft">VALIDADO CONTRA LA REALIDAD</span></div>'
                '<div class="nota">Entrena con mayo–julio, predice agosto (un mes que el modelo nunca vio) y compara con quién desembolsó de verdad</div>', unsafe_allow_html=True)
    st.write('')
    b = bt.copy(); b['D'] = 11 - b.decil; b = b.sort_values('D')
    tasa_ag = b.desembolsos.sum() / b.clientes.sum(); b['tasa'] = b.desembolsos / b.clientes
    cap20 = b.sort_values('D', ascending=False).desembolsos.head(2).sum() / b.desembolsos.sum()
    k = st.columns(4)
    kpi(k[0], '', 'ROC-AUC agosto', f'{met.get("auc_backtest_agosto", 0.729):.3f}', '0.5 = azar · 1.0 = perfecto', 'teal')
    kpi(k[1], '', 'ROC-AUC en Kaggle', '0.7234', 'envío de septiembre · leaderboard público')
    kpi(k[2], '', 'Lift en el decil 10', f'{b.tasa.iloc[-1] / tasa_ag:.1f}×', f'pide {b.tasa.iloc[-1] / tasa_ag:.1f} veces más que el promedio', 'oro')
    kpi(k[3], '', 'Captura real del 20% superior', f'{cap20:.0%}', 'de los desembolsos de agosto', 'dark')
    st.write('')
    g1, g2 = st.columns([1.45, 1])
    with g1:
        with caja('Tasa real de desembolso por decil de score', 'Si el modelo ordena bien, las barras suben de izquierda a derecha'):
            b['Decil'] = 'D' + b.D.astype(str); b['col'] = b.D.map(lambda d: 'oro' if d == 10 else 'teal' if d == 9 else 'suave')
            orden = list(b.Decil)
            bars = alt.Chart(b).mark_bar(cornerRadiusTopLeft=5, cornerRadiusTopRight=5).encode(
                x=alt.X('D:O', title='Decil de score (D10 = 10% con mayor probabilidad)', axis=alt.Axis(labelAngle=0, labelExpr="'D' + datum.label")),
                y=alt.Y('tasa:Q', axis=alt.Axis(format='%', title=None)),
                color=alt.Color('col:N', scale=alt.Scale(domain=['suave', 'teal', 'oro'], range=['#99F6E4', TEAL, ORO]), legend=None))
            txt = bars.mark_text(dy=-8, fontWeight=700, color=NAVY).encode(text=alt.Text('tasa:Q', format='.0%'), color=alt.value(NAVY))
            linea = alt.Chart(pd.DataFrame({'y': [tasa_ag], 't': [f'promedio real agosto {tasa_ag:.1%}']})).mark_rule(strokeDash=[6, 4], color=NAVY).encode(y='y:Q')
            lt = alt.Chart(pd.DataFrame({'y': [tasa_ag], 't': [f'promedio real agosto {tasa_ag:.1%}'], 'x': [1]})).mark_text(align='left', dx=-20, dy=-8, fontWeight=700, color=NAVY).encode(x=alt.X('x:O'), y='y:Q', text='t:N')
            st.altair_chart(chart(bars + txt + linea + lt, 300), width='stretch')
    with g2:
        aporte = [('Modelo completo', 0.726, TEAL), ('Sin demografía', 0.725, TEAL), ('Solo saldos del sistema', 0.698, '#94A3B8'),
                  ('Solo multibanca', 0.687, '#94A3B8'), ('Solo vida del crédito', 0.606, '#CBD5E1'), ('Azar', 0.500, '#E2E8F0')]
        filas = ''.join(f'<div class="fila"><div class="id" style="width:42%">{nm}</div><div style="flex:1;height:10px;background:#F1F5F9;border-radius:999px">'
                        f'<div style="width:{(v - 0.45) / 0.3 * 100:.0f}%;height:10px;background:{cl};border-radius:999px"></div></div><div class="pp" style="margin-left:10px">{v:.3f}</div></div>'
                        for nm, v, cl in aporte)
        st.markdown(f"""<div class="card" style="padding:18px 20px"><div class="ptit">¿Qué aporta cada grupo de variables?</div><div class="nota">ROC-AUC en agosto · modelo base de exploración (HistGradientBoosting)</div>{filas}
<div class="cnt" style="background:#ECFEFF;color:#0F172A;margin-top:12px"><b>Uso responsable:</b> quitar género, estado civil, edad, ingreso, vivienda y educación cuesta solo −0.0009 de AUC.</div></div>""", unsafe_allow_html=True)
    st.write('')
    k = st.columns(3)
    for col, t, d in [(k[0], 'Sin fuga de datos', 'Validación temporal: nunca se entrena con el mes que se evalúa.'),
                      (k[1], 'Estable', 'Septiembre se parece a agosto: medianas con desvío menor a 3%.'),
                      (k[2], 'Reproducible', 'Semillas fijas; preparar.py regenera el envío de Kaggle exacto (AUC 0.7234).')]:
        col.markdown(f'<div class="card" style="padding:14px 18px"><div class="ptit">{t}</div><div class="nota" style="font-size:.9rem;color:#334155">{d}</div></div>', unsafe_allow_html=True)

# ================================================================== ADMIN · CALIDAD DE DATOS
with tabs[4]:
    v = met['validacion_septiembre']
    k = st.columns(4)
    kpi(k[0], '🗂️', 'Filas en septiembre', n(v['filas']), 'clientes a puntuar')
    kpi(k[1], '🆔', 'IDs duplicados', v['ids_duplicados'], 'esperado: 0')
    kpi(k[2], '⚠️', 'Avance de monto negativo', v['avance_negativo'], 'valores a revisar')
    kpi(k[3], '📉', 'Mayor deriva vs agosto', f"{v.get('deriva_mediana_max_%', 0):.1f} %", 'cambio de medianas')
    st.write('')
    c1, c2 = st.columns(2)
    with c1:
        with caja('Tasa de desembolso por mes', 'Julio fue atípico: por eso existe el factor estacional'):
            tasas = pd.DataFrame({'Mes': [m[:7] for m in met['tasa_target_por_mes']], 'Tasa': list(met['tasa_target_por_mes'].values())})
            tb = alt.Chart(tasas).mark_bar(cornerRadiusTopLeft=6, cornerRadiusTopRight=6).encode(
                x=alt.X('Mes:N', axis=alt.Axis(labelAngle=0), title=None), y=alt.Y('Tasa:Q', axis=alt.Axis(format='%'), title=None),
                color=alt.condition(alt.datum.Mes == '2025-07', alt.value(AZUL), alt.value(GRIS)))
            st.altair_chart(chart(tb + tb.mark_text(dy=-8, color=TINTA).encode(text=alt.Text('Tasa:Q', format='.1%'), color=alt.value(TINTA)), 260), width='stretch')
    with c2:
        with caja('Flujo de datos mensual', '`python preparar.py` carga, valida, reentrena y genera el score'):
            st.graphviz_chart('''digraph { rankdir=LR; bgcolor="transparent"; node [shape=box, style="rounded,filled", fillcolor="#CCFBF1", color="#0D9488", fontname="Helvetica", fontsize=11];
                a [label="CSV o SQL"]; b [label="Validación"]; c [label="Variables"]; d [label="Modelo"]; e [label="Grupos +\\nsemáforo"]; f [label="Dashboard y\\ncola del asesor"];
                a -> b -> c -> d -> e -> f; }''')
            falt = pd.Series(v['faltantes_%'], name='% faltante').sort_values(ascending=False).rename_axis('Variable').reset_index()
            st.dataframe(falt, hide_index=True, width='stretch', height=200)

