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

# ------------------------------------------------------------------ estilo
TEMAS = {
    '1 · Azul banca': dict(h1='#0B1B3F', h2='#1D4ED8', pri='#1D4ED8', bg='#F4F6FA', suave='#EFF6FF', txt_hero='#DBE4FF',
                           grupos=['#1E3A8A', '#2563EB', '#60A5FA', '#BFDBFE', '#E2E8F0'], kpi='tarjeta', hero='grande'),
    '2 · Verde fintech': dict(h1='#064E3B', h2='#10B981', pri='#059669', bg='#F2F7F5', suave='#ECFDF5', txt_hero='#D1FAE5',
                              grupos=['#065F46', '#059669', '#34D399', '#A7F3D0', '#E5E7EB'], kpi='borde', hero='grande'),
    '3 · Ejecutivo oscuro': dict(h1='#0B0F19', h2='#1F2937', pri='#B8860B', bg='#ECEEF2', suave='#FBF6E9', txt_hero='#E5E7EB',
                                 grupos=['#7C5A00', '#B8860B', '#D4A017', '#EED9A0', '#E5E7EB'], kpi='oscuro', hero='grande'),
    '4 · Coral minimal': dict(h1='#FFFFFF', h2='#FFFFFF', pri='#EA580C', bg='#FAFAF9', suave='#FFF7ED', txt_hero='#57534E',
                              grupos=['#9A3412', '#EA580C', '#FB923C', '#FED7AA', '#E7E5E4'], kpi='arriba', hero='compacto'),
}
_q = st.query_params.get('tema')
if 'tema' not in st.session_state:
    st.session_state['tema'] = next((k for k in TEMAS if _q and k.startswith(_q)), '1 · Azul banca')
T = TEMAS[st.session_state['tema']]
AZUL, GRIS, TINTA, SUAVE = T['pri'], '#CBD5E1', '#0F172A', '#64748B'
COL_GRUPO = dict(zip(ORDEN_GRUPOS, T['grupos']))
COL_SEM = {'Verde': '#16A34A', 'Amarillo': '#F59E0B', 'Rojo': '#DC2626'}

KPI_CSS = {
    'tarjeta': '.kpi {background:#fff; border-radius:16px; border:1px solid #E5E9F2; box-shadow:0 1px 2px rgba(15,23,42,.04);}',
    'borde': '.kpi {background:#fff; border-radius:12px; border:1px solid #E5E9F2; border-left:6px solid PRI; box-shadow:0 2px 6px rgba(15,23,42,.05);}',
    'oscuro': '.kpi {background:#111827; border-radius:16px; border:1px solid #1F2937;} .kpi .val {color:#F9FAFB !important;} .kpi .lab {color:#D4A017 !important;} .kpi .sub {color:#9CA3AF !important;}',
    'arriba': '.kpi {background:#fff; border-radius:10px; border:1px solid #E7E5E4; border-top:4px solid PRI;}',
}[T['kpi']].replace('PRI', T['pri'])
HERO_CSS = ('.hero {background: linear-gradient(120deg, H1 0%, H2 100%); color:#fff; border-radius:18px; padding:22px 28px; margin-bottom:18px;} .hero h1 {color:#fff;}'
            if T['hero'] == 'grande' else
            '.hero {background:#fff; border-bottom:3px solid PRI; border-radius:0; padding:8px 4px 14px 4px; margin-bottom:14px;} .hero h1 {color:#1C1917 !important; font-size:1.6rem !important;} .hero .tag {background:#F5F5F4 !important; color:#44403C !important;}'
            ).replace('H1', T['h1']).replace('H2', T['h2']).replace('PRI', T['pri'])

st.markdown(("""
<style>
#MainMenu, footer {visibility: hidden;} header[data-testid="stHeader"] {display: none;}
.stApp {background: BG;}
.block-container {padding-top: 1.4rem; padding-bottom: 2rem; max-width: 1400px;}
.hero h1 {font-size: 1.9rem; margin: 0; padding: 0; font-weight: 750;}
.hero p {color: TXTHERO; margin: 4px 0 0 0; font-size: .98rem;}
.hero .tag {display: inline-block; background: rgba(255,255,255,.16); border-radius: 999px; padding: 3px 12px; font-size: .8rem; margin-right: 6px; color: #fff;}
.kpi {padding: 16px 18px; min-height: 128px;}
.kpi .lab {font-size: .78rem; color: #64748B; text-transform: uppercase; letter-spacing: .05em; font-weight: 600;}
.kpi .val {font-size: 2rem; font-weight: 750; color: #0F172A; line-height: 1.15; margin-top: 6px;}
.kpi .sub {font-size: .85rem; color: #64748B; margin-top: 4px;}
.kpi .ico {float: right; font-size: 1.35rem; opacity: .9;}
.up {color: #15803D; font-weight: 600;} .down {color: #B91C1C; font-weight: 600;}
div[data-testid="stVerticalBlockBorderWrapper"] {background: #fff; border-radius: 16px !important; border-color: #E5E9F2 !important;}
.ptit {font-size: 1.02rem; font-weight: 700; color: #0F172A;}
.cli {background: #fff; border-radius: 16px; padding: 20px 22px; border: 1px solid #E5E9F2;}
.prob {font-size: 3.4rem; font-weight: 800; line-height: 1; color: PRI; margin: 6px 0;}
.chip {display: inline-block; padding: 4px 12px; border-radius: 999px; font-weight: 600; font-size: .85rem; margin: 2px 6px 2px 0;}
.verde {background: #DCFCE7; color: #166534;} .amarillo {background: #FEF3C7; color: #92400E;} .rojo {background: #FEE2E2; color: #991B1B;}
.alta {background: #FFEDD5; color: #9A3412;} .media {background: #DBEAFE; color: #1E40AF;} .baja {background: #F1F5F9; color: #334155;}
.guion {background: SUAVEBG; border-left: 4px solid PRI; padding: 14px 18px; border-radius: 10px; font-size: 1.04rem; line-height: 1.55; color: #0F172A;}
.ahorro {background: linear-gradient(120deg, #ECFDF5, #F0FDF4); border: 1px solid #BBF7D0; border-radius: 14px; padding: 14px 18px; margin: 4px 0 12px 0;}
.ahorro .fila {display: flex; align-items: center; gap: 18px; margin: 6px 0;} .ahorro .num {font-size: 1.45rem; font-weight: 750; color: #0F172A;}
.ahorro .mini {font-size: .8rem; color: #475569;} .ahorro .flecha {font-size: 1.4rem; color: #94A3B8;} .verdeok {color: #15803D !important;}
.mot {background: #F8FAFC; border: 1px solid #E5E9F2; border-radius: 10px; padding: 8px 12px; margin-bottom: 6px;}
.etq {font-size: .76rem; color: #64748B; text-transform: uppercase; letter-spacing: .05em; font-weight: 600;}
div[data-testid="stTabs"] button p {font-size: 1rem; font-weight: 600;}
div[data-testid="stTabs"] button[aria-selected="true"] p {color: PRI;}
""" + HERO_CSS + KPI_CSS + """
</style>""").replace('BG', T['bg']).replace('TXTHERO', T['txt_hero']).replace('SUAVEBG', T['suave']).replace('PRI', T['pri']), unsafe_allow_html=True)


def n(x, d=0):
    return f'{x:,.{d}f}'.replace(',', ' ')


def soles(x):
    return 'S/ ' + n(x) if pd.notna(x) else 's/d'


def kpi(col, ico, lab, val, sub=''):
    col.markdown(f'<div class="kpi"><span class="ico">{ico}</span><div class="lab">{lab}</div>'
                 f'<div class="val">{val}</div><div class="sub">{sub}</div></div>', unsafe_allow_html=True)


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

# ------------------------------------------------------------------ cabecera
cab, acc = st.columns([5, 1], vertical_alignment='center')
cab.markdown(f"""<div class="hero"><h1>📡 Radar de oportunidad</h1>
<p>A quién llamar primero para colocar crédito de consumo en octubre 2025 · {n(N)} clientes con crédito vigente</p>
<div style="margin-top:10px"><span class="tag">Modelo LightGBM · AUC validado 0,729</span><span class="tag">📄 {FUENTE}</span>
<span class="tag">{'🔓 Administrador' if ss.admin else '👤 Asesor'}</span></div></div>""", unsafe_allow_html=True)
with acc:
    with st.popover('🎨 Diseño', width='stretch'):
        st.radio('Colores', list(TEMAS), key='tema')
        st.radio('Distribución del dashboard', ['A · KPIs arriba', 'B · KPIs a la izquierda', 'C · Dos columnas'], key='layout')
    with st.popover('📤 Cargar datos', width='stretch'):
        zona_carga('menu')
        if 'radar_subido' in ss and radar_local is not None and st.button('Volver a los datos de septiembre', width='stretch'):
            ss.pop('radar_subido'); ss.pop('fuente', None); st.rerun()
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
    with st.popover('⚙️ Supuestos', width='stretch'):
        st.slider('% de la cartera a contactar', 5, 100, key='pct', step=5)
        st.number_input('Contactos por asesor al mes', 100, 5000, key='prod', step=20)
        st.slider('Factor estacional', 0.5, 2.0, key='factor', step=0.05, help='1,0 = mes normal. Julio 2025 fue 1,45×.')
        st.slider('Captura del banco', 0.05, 1.0, key='captura', step=0.05, help='Parte de los desembolsos del sistema que se lleva el banco.')
        st.number_input('Ticket promedio (S/)', 500, 100000, key='ticket', step=100)
        st.slider('Margen neto sobre el monto', 0.01, 0.30, key='margen', step=0.01)
        st.number_input('Costo mensual por asesor (S/)', 500, 20000, key='costo_asesor', step=100)
        st.markdown('**Simulador de ahorro (ficha del asesor)**')
        st.slider('Tasa que hoy paga en otras entidades (TEA)', 0.15, 1.20, key='tasa_ref', step=0.01)
        st.slider('Tasa que ofrece el banco (TEA)', 0.10, 0.80, key='tasa_banco', step=0.01)
        st.number_input('Plazo de la oferta (meses)', 6, 72, key='plazo', step=6)
        st.caption('Supuestos: no están en la base; ajústalos con datos del banco.')

nombres = ['📊 Dashboard', '📞 Llamar ahora', '🗂️ Mis resultados']
if ss.admin:
    nombres += ['💰 Capacidad y ROI', '🧠 Modelo', '🧪 Calidad de datos']
tabs = st.tabs(nombres)

# ================================================================== DASHBOARD
with tabs[0]:
    if DEMO:
        st.info('🧪 **Modo demo** con clientes sintéticos para mostrar el flujo. Para usar la cartera real, sube `prueba.csv` en **📤 Cargar datos** (arriba a la derecha).')
    lay = ss.get('layout', 'A · KPIs arriba')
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

# ================================================================== ASESOR
with tabs[1]:
    f = st.columns([1.3, 1, 1, 1, 1.4])
    nombre = f[0].text_input('Tu nombre', 'Asesor')
    n_ase = f[1].number_input('Asesores', 1, 100, 16)
    mi = f[2].number_input('Tu número', 1, int(n_ase), 1)
    meta = f[3].number_input('Meta del día', 10, 200, 60, 5)
    canal = f[4].selectbox('Canal', ['Llamada de asesor', 'WhatsApp + seguimiento'])
    pool = radar[(radar.CANAL == canal) & (radar.SEMAFORO != 'Rojo')].reset_index(drop=True)
    mia = pool[pool.index % n_ase == (mi - 1)]
    pend = mia[~mia.ID_REGISTRO.isin(res)]
    hechos = sum(1 for i in mia.ID_REGISTRO if i in res)
    inter = sum(1 for i in mia.ID_REGISTRO if res.get(i) == 'Interesado')

    k = st.columns(4)
    kpi(k[0], '📋', 'En mi cola', n(len(pend)), canal)
    kpi(k[1], '✅', 'Contactados hoy', f'{hechos}/{meta}', f'{min(hechos / meta, 1):.0%} de la meta')
    kpi(k[2], '🤝', 'Interesados', inter, f'{inter / hechos:.0%} de conversión' if hechos else 'aún sin llamadas')
    kpi(k[3], '🎯', 'Prob. media de mi cola', f'{pend.PROBABILIDAD.head(meta).mean():.0%}' if len(pend) else '-', 'próximos clientes del día')
    st.progress(min(hechos / meta, 1.0))

    if pend.empty:
        st.success('¡Terminaste tu cola! 🎉')
    else:
        c = pend.iloc[0]; pr = c.PROBABILIDAD; sem = str(c.SEMAFORO)
        nivel, cls = ('🔥 Prioridad alta', 'alta') if pr >= 0.40 else ('Prioridad media', 'media') if pr >= 0.25 else ('Prioridad baja', 'baja')
        sem_txt = {'Verde': '🟢 Apto para ofrecer', 'Amarillo': '🟡 Revisar capacidad de pago'}[sem]
        izq, der = st.columns([1, 2.1], gap='medium')
        with izq:
            st.markdown(f"""<div class="cli"><div class="etq">Cliente</div><div style="font-size:1.3rem;font-weight:700">{c.ID_REGISTRO}</div>
<div class="etq" style="margin-top:14px">Probabilidad de tomar crédito</div><div class="prob">{pr:.0%}</div>
<span class="chip {cls}">{nivel}</span><span class="chip {sem.lower()}">{sem_txt}</span>
<div class="etq" style="margin-top:16px">Qué ofrecer</div><div style="font-size:1.15rem;font-weight:700">{c.OFERTA}</div>
<div style="color:#64748B;font-size:.9rem;margin-top:2px">{c.GRUPO} · {c.CANAL}</div></div>""", unsafe_allow_html=True)
        with der:
            st.markdown('<div class="etq">Por qué llamarlo</div>', unsafe_allow_html=True)
            mots = [x for x in [c.MOTIVO_1, c.MOTIVO_2, c.MOTIVO_3] if isinstance(x, str) and x]
            for m in mots or ['Su perfil se parece al de clientes que sí tomaron crédito']:
                st.markdown(f'<div class="mot">✔️ {frase(m)}</div>', unsafe_allow_html=True)
            sim = simular(c)
            if sim['tipo'] == 'compra':
                st.markdown(f"""<div class="ahorro"><div class="etq">💡 Simulador de compra de deuda · {ss.plazo} meses</div>
<div class="fila"><div><div class="mini">Hoy paga aprox.</div><div class="num">{soles(sim['cuota_hoy'])}</div></div>
<div class="flecha">→</div><div><div class="mini">Con nosotros</div><div class="num">{soles(sim['cuota_banco'])}</div></div>
<div class="flecha">=</div><div><div class="mini">Ahorra al mes</div><div class="num verdeok">{soles(sim['ahorro'])}</div></div></div>
<div class="mini">Sobre {soles(sim['monto'])} de deuda en otras entidades · tasa {ss.tasa_ref:.0%} → {ss.tasa_banco:.0%} TEA (supuestos editables en ⚙️)</div></div>""", unsafe_allow_html=True)
            else:
                st.markdown(f"""<div class="ahorro"><div class="etq">💡 Simulador de ampliación · {ss.plazo} meses</div>
<div class="fila"><div><div class="mini">Monto sugerido</div><div class="num">{soles(sim['monto'])}</div></div>
<div class="flecha">→</div><div><div class="mini">Cuota mensual</div><div class="num">{soles(sim['cuota_banco'])}</div></div>
<div class="flecha">=</div><div><div class="mini">Cuota / ingreso</div><div class="num">{sim['carga']}</div></div></div>
<div class="mini">Monto = su ticket habitual · tasa del banco {ss.tasa_banco:.0%} TEA</div></div>""", unsafe_allow_html=True)
            st.markdown('<div class="etq" style="margin-top:10px">Qué decir</div>', unsafe_allow_html=True)
            st.markdown(f'<div class="guion">{GUION[str(c.GRUPO)].format(asesor=nombre, ahorro=soles(sim['ahorro']))}</div>', unsafe_allow_html=True)
            if sem == 'Amarillo':
                st.warning('Antes de cerrar: confirma ingresos y que la nueva cuota no supere su capacidad de pago.')
        d = st.columns(6)
        meses = int(c.MESES_PENDIENTES_MAX)
        for col, ico, lab, val in [(d[0], '🏦', 'Deuda en otros bancos', soles(c.DEUDA_OTRAS)), (d[1], '🔢', 'Bancos con deuda', int(c.NROENT_TOT_RCC)),
                                   (d[2], '📈', 'Cuotas pagadas', f'{c.AVANCE_CUO_TOT:.0f} %'), (d[3], '⏳', 'Le quedan', f'{meses} ' + ('mes' if meses == 1 else 'meses')),
                                   (d[4], '💵', 'Ingreso mensual', soles(c.INGRESO)),
                                   (d[5], '％', 'Tasa actual', f'{c.TASA_MAXIMA_ACTUAL_ENT:.1f} %' if pd.notna(c.TASA_MAXIMA_ACTUAL_ENT) else 's/d')]:
            col.markdown(f'<div class="kpi"><span class="ico">{ico}</span><div class="lab">{lab}</div>'
                         f'<div class="val" style="font-size:1.35rem">{val}</div></div>', unsafe_allow_html=True)
        st.write('')
        b = st.columns(len(RESULTADOS))
        for col, (etq, valor) in zip(b, RESULTADOS.items()):
            if col.button(etq, width='stretch', type='primary' if valor == 'Interesado' else 'secondary', key=f'{valor}-{c.ID_REGISTRO}'):
                res[c.ID_REGISTRO] = valor; st.rerun()
        with st.expander('Ver los siguientes 10 de mi cola'):
            cola = pend.iloc[1:11].copy(); cola['Prob.'] = cola.PROBABILIDAD * 100
            cola['Por qué'] = cola.MOTIVO_1.map(lambda m: frase(m) if isinstance(m, str) else '')
            cola['Semáforo'] = cola.SEMAFORO.astype(str).map({'Verde': '🟢', 'Amarillo': '🟡'})
            st.dataframe(cola[['ID_REGISTRO', 'Prob.', 'Semáforo', 'OFERTA', 'Por qué']].rename(columns={'ID_REGISTRO': 'Cliente', 'OFERTA': 'Qué ofrecer'}),
                         hide_index=True, width='stretch',
                         column_config={'Prob.': st.column_config.ProgressColumn(format='%.0f %%', min_value=0, max_value=100)})

# ================================================================== MIS RESULTADOS
with tabs[2]:
    if not res:
        st.info('Aún no registras contactos. Aparecerán aquí y podrás descargarlos al final del día.')
    else:
        r = pd.DataFrame({'ID_REGISTRO': list(res), 'Resultado': list(res.values())}).merge(
            radar[['ID_REGISTRO', 'PROBABILIDAD', 'GRUPO', 'OFERTA']], on='ID_REGISTRO', how='left')
        cnt = r.Resultado.value_counts(); k = st.columns(4)
        for col, (etq, v) in zip(k, RESULTADOS.items()):
            kpi(col, etq.split()[0], v, int(cnt.get(v, 0)), f'{cnt.get(v, 0) / len(r):.0%} de los contactos')
        st.write('')
        st.dataframe(r.assign(PROBABILIDAD=r.PROBABILIDAD * 100).rename(columns={
            'ID_REGISTRO': 'Cliente', 'PROBABILIDAD': 'Prob.', 'GRUPO': 'Grupo', 'OFERTA': 'Oferta'}), hide_index=True, width='stretch',
            column_config={'Prob.': st.column_config.ProgressColumn(format='%.0f %%', min_value=0, max_value=100)})
        a, b2 = st.columns(2)
        a.download_button('⬇️ Descargar mis resultados', r.to_csv(index=False).encode('utf-8'), 'resultados_llamadas.csv', 'text/csv', width='stretch')
        if b2.button('↩️ Deshacer último registro', width='stretch'):
            res.pop(list(res)[-1]); st.rerun()
    st.caption('Los resultados se guardan mientras la sesión esté abierta: descárgalos antes de cerrar.')

if not ss.admin:
    st.stop()

# ================================================================== ADMIN · CAPACIDAD Y ROI
with tabs[3]:
    k = st.columns(4)
    kpi(k[0], '🏦', 'Créditos captados', n(captados), f'captura del banco {ss.captura:.0%} (supuesto)')
    kpi(k[1], '💰', 'Ingreso esperado', soles(ingreso), f'ticket {soles(ss.ticket)} · margen {ss.margen:.0%}')
    kpi(k[2], '🧾', 'Costo de planilla', soles(costo), f'{ase} asesores × {soles(ss.costo_asesor)}')
    kpi(k[3], '📈', 'ROI de campaña', f'{(ingreso - costo) / costo:.0%}', f'al azar: {(ingreso - costo_az) / costo_az:.0%}')
    st.write('')
    c1, c2 = st.columns([1.3, 1])
    with c1:
        with caja('Desembolsos esperados según el tamaño del equipo', 'Con el radar cada asesor llama primero a los clientes más probables'):
            filas = [{'Asesores': a, 'Con el radar': eleg.head(a * ss.prod).sum(), 'Al azar': min(a * ss.prod, len(eleg)) * tasa}
                     for a in range(1, max(ase_az, 10) * 2)]
            eq = pd.DataFrame(filas).melt('Asesores', var_name='Estrategia', value_name='Desembolsos')
            st.altair_chart(chart(alt.Chart(eq).mark_line(point=True, strokeWidth=3).encode(
                x='Asesores:Q', y=alt.Y('Desembolsos:Q', title='Desembolsos esperados'),
                color=alt.Color('Estrategia:N', scale=alt.Scale(domain=['Con el radar', 'Al azar'], range=[AZUL, '#94A3B8']), title=None)), 300), width='stretch')
    with c2:
        with caja('Radar vs llamar al azar', f'Para lograr {n(esp_c)} desembolsos esperados'):
            comp = pd.DataFrame({'Indicador': ['Llamadas', 'Asesores', 'Costo de planilla', 'Llamadas por desembolso', 'Costo por crédito captado'],
                                 'Con el radar': [n(n_cont), n(ase), soles(costo), f'{n_cont / esp_c:.1f}', soles(costo / captados)],
                                 'Al azar': [n(azar), n(ase_az), soles(costo_az), f'{1 / tasa:.1f}', soles(costo_az / captados)]})
            st.dataframe(comp, hide_index=True, width='stretch')
            lista = radar.assign(p=p)[eleg_mask].head(n_cont)[['ID_REGISTRO', 'GRUPO', 'p', 'SEMAFORO', 'CANAL', 'OFERTA', 'MOTIVO_1', 'MOTIVO_2', 'MOTIVO_3']]
            st.download_button(f'⬇️ Exportar lista de campaña ({n(len(lista))} clientes)', lista.to_csv(index=False).encode('utf-8'),
                               'lista_campana_octubre.csv', 'text/csv', width='stretch')
    st.caption('Captura, margen, productividad y costo por asesor son supuestos editables en ⚙️ Supuestos.')

# ================================================================== ADMIN · MODELO
with tabs[4]:
    b = bt.copy(); tasa_ag = b.desembolsos.sum() / b.clientes.sum()
    b['Tasa real'] = b.desembolsos / b.clientes; b['Lift'] = b['Tasa real'] / tasa_ag
    k = st.columns(4)
    kpi(k[0], '✅', 'AUC backtest agosto', f'{met["auc_backtest_agosto"]:.3f}', 'entrena may–jul, evalúa ago')
    kpi(k[1], '🏁', 'AUC Kaggle público', '0.723', 'corte de septiembre')
    kpi(k[2], '🔝', 'Tasa real decil 1', f'{b["Tasa real"].iloc[0]:.0%}', f'{b.Lift.iloc[0]:.1f}× el promedio ({tasa_ag:.0%})')
    kpi(k[3], '🔻', 'Tasa real decil 10', f'{b["Tasa real"].iloc[-1]:.0%}', f'{b.Lift.iloc[-1]:.1f}× el promedio')
    st.write('')
    c1, c2 = st.columns([1.4, 1])
    with c1:
        with caja('Validación con datos reales de agosto', 'Tasa real de desembolso por decil de score; la línea es el promedio'):
            barras = alt.Chart(b.assign(top=b.decil <= 3)).mark_bar(cornerRadiusTopLeft=5, cornerRadiusTopRight=5).encode(
                x=alt.X('decil:O', title='Decil (1 = score más alto)', axis=alt.Axis(labelAngle=0)),
                y=alt.Y('Tasa real:Q', axis=alt.Axis(format='%'), title=None),
                color=alt.condition('datum.top', alt.value(AZUL), alt.value(GRIS)),
                tooltip=[alt.Tooltip('desembolsos:Q', format=','), alt.Tooltip('Tasa real:Q', format='.1%'), alt.Tooltip('Lift:Q', format='.2f')])
            linea = alt.Chart(pd.DataFrame({'y': [tasa_ag]})).mark_rule(strokeDash=[5, 5], color=TINTA).encode(y='y:Q')
            st.altair_chart(chart(barras + linea, 300), width='stretch')
    with c2:
        with caja('Ficha del modelo'):
            st.markdown('''- **LightGBM** · 280 árboles · `lr=0.05` · `num_leaves=31` · `min_child_samples=200` · `feature_fraction=0.6` · `bagging_fraction=0.8` · `lambda_l2=10` · 3 semillas
- Entrena con mayo–agosto 2025, mismo peso por mes
- 47 variables originales + 6 ratios + cambios de 1 y 2 meses (cliente enlazado con su mes anterior, ≈86 %)
- **Sin historial de TARGET**: bajaba el AUC de 0,723 a 0,695
- Motivos por cliente: contribuciones SHAP, sin variables demográficas''')
        st.info('Predice demanda de crédito en **todo el sistema**, no ventas del banco ni riesgo de impago.')

# ================================================================== ADMIN · CALIDAD DE DATOS
with tabs[5]:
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
            st.graphviz_chart('''digraph { rankdir=LR; bgcolor="transparent"; node [shape=box, style="rounded,filled", fillcolor="#EFF6FF", color="#1D4ED8", fontname="Helvetica", fontsize=11];
                a [label="CSV o SQL"]; b [label="Validación"]; c [label="Variables"]; d [label="Modelo"]; e [label="Grupos +\\nsemáforo"]; f [label="Dashboard y\\ncola del asesor"];
                a -> b -> c -> d -> e -> f; }''')
            falt = pd.Series(v['faltantes_%'], name='% faltante').sort_values(ascending=False).rename_axis('Variable').reset_index()
            st.dataframe(falt, hide_index=True, width='stretch', height=200)
