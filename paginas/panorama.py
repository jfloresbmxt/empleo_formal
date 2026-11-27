"""
Página 1: Panorama del empleo formal.

0. Filtro de tipo de puesto (total, permanentes o eventuales): cambia toda la página
1. Tarjetas: empleo formal, sectores y entidades (último mes vs mismo mes del año anterior)
2. Evolución mensual, con filtro de sector, año de inicio y vista
3. Sectores con más empleo formal (promedio ene–M de cada año)
4. Cambio del empleo por sector y por entidad (contra el mes y año que se elijan)
"""
import pandas as pd
import streamlit as st

import componentes as comp
import config as cfg
import datos
import formato as f
import graficas as g
import metricas as m

comp.aplicar_estilos()

# =============================================================================
# Datos (con caché: solo se calculan la primera vez)
# =============================================================================
fecha_archivo = datos.fecha_archivo_base()
base, _, _ = datos.cargar_datos(fecha_archivo)
comp.encabezado(m.ultimo_mes(base), "Panorama", con_fecha=False)

st.markdown(f'<div class="nota">Puestos de trabajo afiliados al IMSS · último dato: {m.nombre_mes(m.ultimo_mes(base))}</div>',
            unsafe_allow_html=True)

# =============================================================================
# 0. Tipo de puesto (barra de filtro: cambia toda la página)
# =============================================================================
with st.container(key="barra_tipo"):
    col_texto, col_tipo = st.columns([2, 3], vertical_alignment="center")
    col_texto.markdown('<div class="barra-titulo">Tipo de puesto</div>'
                       '<div class="barra-ayuda">Cambia las tarjetas y todas las gráficas de esta página</div>',
                       unsafe_allow_html=True)
    tipo = col_tipo.radio("Tipo de puesto", list(cfg.TIPOS_PUESTO), format_func=cfg.TIPOS_PUESTO.get,
                          horizontal=True, label_visibility="collapsed", key="panorama_tipo")

# Textos que cambian con el tipo de puesto
TEXTOS_TIPO = {
    "ta": {"titulo": "Empleo formal", "puestos": "puestos de trabajo", "universo": "todo el empleo formal"},
    "per": {"titulo": "Empleo formal permanente", "puestos": "puestos de trabajo permanentes", "universo": "los puestos permanentes"},
    "eve": {"titulo": "Empleo formal eventual", "puestos": "puestos de trabajo eventuales", "universo": "los puestos eventuales"},
}
textos = TEXTOS_TIPO[tipo]
puestos = textos["puestos"]
puestos_mayuscula = puestos[0].upper() + puestos[1:]
# Las plataformas digitales están registradas como eventuales urbanos
con_plataformas = tipo != "per"

panorama = datos.datos_panorama(fecha_archivo, tipo)
fecha = panorama["fecha"]
resumen = panorama["resumen"]
nombres_sec = panorama["nombres_sec"]
mes = m.nombre_mes(fecha)
mes_anterior = m.nombre_mes(resumen["fecha_anterior"])

# =============================================================================
# 1. Tarjetas
# =============================================================================
sectores = resumen["sectores"]       # de la mayor pérdida a la mayor creación
entidades = resumen["entidades"]
sector_sube = sectores.iloc[-1]
sector_baja = sectores.iloc[0]
entidad_sube = entidades.iloc[-1]
entidad_baja = entidades.iloc[0]

col1, col2, col3 = st.columns(3, gap="small")
with col1:
    comp.tarjeta_valor(
        titulo=textos["titulo"],
        valor=f.fmt_millones(resumen["total"]),
        detalle=f"{puestos}, {mes}",
        etiqueta="Cambio anual*" if con_plataformas else "Cambio anual",
        texto=f"{f.fmt_mil_pct(resumen['cambio'], resumen['cambio_pct'])} vs {mes_anterior}",
        color_etiqueta=comp.clase_color(resumen["cambio"]),
    )
with col2:
    comp.tarjeta_extremos(
        "Sectores",
        sector_sube["nombre"], f.fmt_mil_pct(sector_sube["variacion_abs"], sector_sube["variacion_pct"]),
        sector_baja["nombre"], f.fmt_mil_pct(sector_baja["variacion_abs"], sector_baja["variacion_pct"]),
    )
with col3:
    comp.tarjeta_extremos(
        "Entidades",
        entidad_sube["nombre"], f.fmt_mil_pct(entidad_sube["variacion_abs"], entidad_sube["variacion_pct"]),
        entidad_baja["nombre"], f.fmt_mil_pct(entidad_baja["variacion_abs"], entidad_baja["variacion_pct"]),
    )

nota_tarjetas = cfg.NOTA_TARJETAS.format(mes=mes, mes_anterior=mes_anterior, universo=textos["universo"])
if con_plataformas:
    nota_tarjetas = nota_tarjetas + cfg.NOTA_TARJETAS_PLATAFORMAS
comp.nota(nota_tarjetas)

# =============================================================================
# 2. Evolución mensual (panel blanco)
# =============================================================================
# @st.fragment: al mover los filtros de esta sección solo se vuelve a dibujar esta sección,
# no toda la página
@st.fragment
def seccion_evolucion(panorama, fecha, mes, puestos_mayuscula, con_plataformas):
    nombres_sec = panorama["nombres_sec"]

    with st.container(key="panel_evolucion"):
        # 2.1 Filtros: primero el filtro, después el título
        col_div, col_sec, col_desde, col_vista = st.columns([3, 3, 2, 2])
        codigos, nombre_serie = comp.selector_sector(panorama["grupos"], nombres_sec, "panorama", True, col_div, col_sec)
        desde = col_desde.slider("Desde", cfg.ANIO_INICIO_SERIES, fecha.year - 1, cfg.ANIO_INICIO_SERIES, key="panorama_desde")
        vista = col_vista.radio("Vista", ["Niveles", "Variación anual %"], horizontal=True, key="panorama_vista")

        # 2.2 Serie elegida: total nacional o suma de los sectores elegidos
        if codigos is None:
            serie = panorama["total"]
        else:
            serie = panorama["series_sector"][codigos].sum(axis=1)

        variacion = m.variacion_anual(serie)

        if vista == "Niveles":
            serie_grafica = serie[serie.index.year >= desde]
        else:
            serie_grafica = variacion[variacion.index.year >= desde].dropna()

        # 2.3 Título y datos del último mes
        corto = m.nombre_mes_corto(fecha)
        inicio = m.nombre_mes(serie_grafica.index.min())          # en variación anual la serie empieza un año después
        comp.titulo_seccion(f"Evolución mensual: {nombre_serie}", f"{puestos_mayuscula} · {inicio} – {mes}")
        comp.nota(
            f"Último dato ({corto}): <b>{f.fmt_numero(serie[fecha])} puestos</b> &nbsp;·&nbsp; "
            f"Variación anual {corto}: <b>{f.fmt_pct(variacion[fecha])}</b>"
        )

        # 2.4 Gráfica
        fig = g.grafica_evolucion(serie_grafica, vista)
        st.plotly_chart(fig, config=g.CONFIG_PLOTLY, key="panorama_evolucion")

        # 2.5 Nota de plataformas digitales si la serie las incluye
        incluye_plataformas = codigos is None or len(set(codigos) & set(cfg.SECTORES_PLATAFORMAS)) > 0
        if incluye_plataformas and con_plataformas:
            comp.nota(cfg.NOTA_PLATAFORMAS_SERIE)


seccion_evolucion(panorama, fecha, mes, puestos_mayuscula, con_plataformas)

# =============================================================================
# 3. Sectores con más empleo formal (panel blanco, dos gráficas por fila)
# =============================================================================
mas_empleo = panorama["mas_empleo"]
anio = fecha.year

with st.container(key="panel_mas_empleo"):
    comp.titulo_seccion("Sectores con más empleo formal",
                        f"Promedio de {puestos} de {m.nombre_periodo(fecha)} de cada año")

    codigos_top = list(mas_empleo.index)
    for i in range(0, len(codigos_top), 2):
        columnas = st.columns(2, gap="large")
        for columna, codigo in zip(columnas, codigos_top[i:i + 2]):
            valores = mas_empleo.loc[codigo]
            cambio_pct = (valores[anio] / valores[anio - 1] - 1) * 100
            unidad = "Millones de puestos" if valores.max() >= 1_000_000 else "Miles de puestos"

            with columna:
                st.markdown(
                    f'<div class="t-nombre">{nombres_sec[codigo]}</div>'
                    f'<div class="t-chico">{unidad} · <b class="{comp.clase_color(cambio_pct)}">{f.fmt_pct(cambio_pct)}</b> vs {anio - 1}</div>',
                    unsafe_allow_html=True,
                )
                fig = g.grafica_barras_anios(valores)
                st.plotly_chart(fig, config=g.CONFIG_PLOTLY, key=f"panorama_barras_{codigo}")
                if codigo in cfg.SECTORES_PLATAFORMAS and con_plataformas:
                    comp.nota(cfg.NOTA_PLATAFORMAS_BARRAS.format(anio_anterior=anio - 1))

# =============================================================================
# 4. Cambio del empleo por sector y por entidad, contra el mes que se elija
# =============================================================================
@st.fragment
def seccion_cambio(fecha_archivo, tipo, fecha, puestos_mayuscula):
    mes = m.nombre_mes(fecha)

    # 4.1 Mes y año contra los que se compara (por omisión, el mismo mes del año anterior)
    NOMBRES_MES = {}
    for numero, nombre in enumerate(cfg.MESES, start=1):
        NOMBRES_MES[numero] = nombre.capitalize()
    anios = list(range(fecha.year, cfg.ANIO_INICIO_SERIES - 1, -1))

    with st.container(key="barra_comparar"):
        col_texto, col_mes, col_anio = st.columns([2, 1.2, 0.8], vertical_alignment="center")
        col_texto.markdown(f'<div class="barra-titulo">Cambio por sector y por entidad: {mes} contra…</div>'
                           '<div class="barra-ayuda">Elige el mes y el año de comparación (por omisión, un año antes)</div>',
                           unsafe_allow_html=True)
        mes_base = col_mes.selectbox("Mes de comparación", list(NOMBRES_MES), index=fecha.month - 1,
                                     format_func=NOMBRES_MES.get, label_visibility="collapsed", key="panorama_comparar_mes")
        anio_base = col_anio.selectbox("Año de comparación", anios, index=1, label_visibility="collapsed",
                                       key="panorama_comparar_anio")
    fecha_base = pd.Timestamp(year=anio_base, month=mes_base, day=1)

    if fecha_base >= fecha:
        st.warning(f"Elige un mes anterior a {mes}.")
        return

    # 4.2 Cambio por sector y por entidad
    sectores, entidades = datos.datos_comparacion(fecha_archivo, tipo, fecha_base)
    periodo = f"{puestos_mayuscula}, {mes} vs {m.nombre_mes(fecha_base)}"
    es_anual = fecha_base == m.mismo_mes_anio_anterior(fecha)
    nombre_cambio = "Cambio anual" if es_anual else "Cambio"

    col_sec, col_ent = st.columns([6, 5], gap="small")
    with col_sec.container(key="panel_cambio_sectores"):
        comp.titulo_seccion(f"{nombre_cambio} del empleo por sector", periodo)
        tabla_sectores = m.extremos(sectores, cfg.N_SECTORES_CAMBIO)
        fig = g.grafica_cambio(tabla_sectores)
        st.plotly_chart(fig, config=g.CONFIG_PLOTLY, key="panorama_cambio_sectores")

    with col_ent.container(key="panel_cambio_entidades"):
        comp.titulo_seccion(f"{nombre_cambio} del empleo por entidad", periodo)
        tabla_entidades = entidades.iloc[::-1]          # de la mayor creación a la mayor pérdida
        fig = g.grafica_cambio(tabla_entidades)
        st.plotly_chart(fig, config=g.CONFIG_PLOTLY, key="panorama_cambio_entidades")


seccion_cambio(fecha_archivo, tipo, fecha, puestos_mayuscula)

comp.nota(f"{cfg.NOTA_TIPOS} {cfg.FUENTE}")
