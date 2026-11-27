"""
Página 3: Vista regional.

1. Cambio anual del empleo de las 32 entidades: gráfica o tabla, ordenada por variación absoluta o %
   (un clic en una entidad la abre en el análisis de abajo)
2. Análisis por entidad: tarjetas (con especialización), evolución mensual frente al nacional,
   composición por sector (mapa de árbol) y tabla de todos sus sectores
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
regional = datos.datos_regional(fecha_archivo)
fecha = regional["fecha"]
nacional = regional["nacional"]
mes = m.nombre_mes(fecha)
mes_anterior = m.nombre_mes(nacional["fecha_anterior"])

comp.encabezado(fecha, "Vista regional")

# Entidad que se analiza abajo (la primera vez, Coahuila)
if "regional_entidad" not in st.session_state:
    st.session_state["regional_entidad"] = cfg.ENTIDAD_INICIAL

# =============================================================================
# 1. Cambio anual del empleo por entidad
# =============================================================================
ORDENES = {"abs": "Variación absoluta", "pct": "Variación %"}
VISTAS = {"grafica": "Gráfica", "tabla": "Tabla"}
cambio_nacional = f.fmt_mil_pct(nacional["cambio"], nacional["cambio_pct"])

entidad_clic = None
with st.container(key="panel_variaciones"):
    # 1.1 Título y controles
    col_titulo, col_vista, col_orden = st.columns([4, 2, 3], vertical_alignment="bottom")
    with col_titulo:
        comp.titulo_seccion("Cambio anual del empleo por entidad",
                            f"Puestos de trabajo, {mes} vs {mes_anterior} · nacional: {cambio_nacional}")
    vista = col_vista.radio("Ver como", list(VISTAS), format_func=VISTAS.get, horizontal=True, key="regional_vista")
    orden = col_orden.radio("Ordenar por", list(ORDENES), format_func=ORDENES.get, horizontal=True, key="regional_orden")

    # 1.2 Entidades en el orden elegido
    columna_orden = "variacion_abs" if orden == "abs" else "variacion_pct"
    tabla = regional["entidades"].sort_values(columna_orden, ascending=False)

    # 1.3 Gráfica o tabla (las dos permiten elegir una entidad con un clic)
    if vista == "grafica":
        fig = g.grafica_variaciones_entidades(tabla, nacional["cambio_pct"])
        evento = st.plotly_chart(fig, config=g.CONFIG_PLOTLY, on_select="rerun", selection_mode="points",
                                 key="regional_grafica")
        puntos = evento.selection.points
        if len(puntos) > 0:
            entidad_clic = puntos[0]["customdata"]
    else:
        corto = m.nombre_mes_corto(fecha)
        corto_anterior = m.nombre_mes_corto(nacional["fecha_anterior"])
        vista_tabla = pd.DataFrame({
            "Lugar": range(1, len(tabla) + 1),
            "Entidad": tabla["nombre"],
            f"Empleo {corto_anterior}": tabla["anterior"],
            f"Empleo {corto}": tabla["actual"],
            "Variación absoluta": tabla["variacion_abs"],
            "Variación %": tabla["variacion_pct"],
        })
        renglon_nacional = pd.DataFrame({
            "Lugar": [None], "Entidad": ["Nacional"],
            f"Empleo {corto_anterior}": [nacional["total"] - nacional["cambio"]], f"Empleo {corto}": [nacional["total"]],
            "Variación absoluta": [nacional["cambio"]], "Variación %": [nacional["cambio_pct"]],
        })
        vista_tabla = pd.concat([vista_tabla, renglon_nacional], ignore_index=True)
        estilo = comp.estilo_tabla_variaciones(vista_tabla)
        evento = st.dataframe(estilo, hide_index=True, height=35 * len(vista_tabla) + 38, on_select="rerun",
                              selection_mode="single-row", key="regional_tabla")
        renglones = evento.selection.rows
        if len(renglones) > 0 and renglones[0] < len(tabla):
            entidad_clic = tabla.index[renglones[0]]

    comp.nota("Haz clic en una entidad para verla en el análisis por entidad.")

# Un clic nuevo cambia la entidad de abajo (solo si es distinto del anterior, para no pisar la lista)
if entidad_clic is not None and entidad_clic != st.session_state.get("regional_ultimo_clic"):
    st.session_state["regional_entidad"] = entidad_clic
    st.session_state["regional_ultimo_clic"] = entidad_clic

# =============================================================================
# 2. Análisis por entidad
# =============================================================================
st.markdown(f'<div style="border-top: 2px solid {cfg.GUINDA}; margin-top: 12px"></div>', unsafe_allow_html=True)
col_titulo, col_entidad = st.columns([3, 1], vertical_alignment="bottom")
with col_titulo:
    comp.titulo_seccion("Análisis por entidad", f"Cambio anual: {mes} vs {mes_anterior}")
# Entidades en orden alfabético (sin tomar en cuenta acentos)
nombres = regional["entidades"]["nombre"].to_dict()
pares = []
for clave, nombre_entidad in nombres.items():
    pares.append((m.quitar_acentos(nombre_entidad), clave))
claves = [clave for _, clave in sorted(pares)]
cve = col_entidad.selectbox("Entidad", claves, format_func=nombres.get, key="regional_entidad")

entidad = datos.datos_entidad(fecha_archivo, cve)
resumen = entidad["resumen"]
nombre = entidad["nombre"]

# 2.1 Tarjetas
sectores = resumen["sectores"]          # de la mayor pérdida a la mayor creación
sector_sube = sectores.iloc[-1]
sector_baja = sectores.iloc[0]
esp = entidad["especializacion"]

col1, col2, col3, col4 = st.columns(4, gap="small")
with col1:
    comp.tarjeta_valor(
        titulo="Empleo en la entidad",
        valor=f.fmt_numero(resumen["total"]),
        detalle=f"puestos de trabajo, {mes}",
        etiqueta="Participación en el empleo formal nacional",
        texto=f"{entidad['participacion']:.1f}% del total",
    )
with col2:
    comp.tarjeta_valor(
        titulo="Cambio anual",
        valor=f.fmt_mil(resumen["cambio"]),
        detalle=f"{f.fmt_pct(resumen['cambio_pct'])} vs {mes_anterior}",
        etiqueta="Lugar nacional en crecimiento",
        texto=f"{entidad['lugar']} de {len(regional['entidades'])} · nacional {f.fmt_pct(nacional['cambio_pct'])}",
    )
with col3:
    comp.tarjeta_extremos(
        "Sectores",
        sector_sube["nombre"], f.fmt_mil_pct(sector_sube["variacion_abs"], sector_sube["variacion_pct"]),
        sector_baja["nombre"], f.fmt_mil_pct(sector_baja["variacion_abs"], sector_baja["variacion_pct"]),
    )
with col4:
    comp.tarjeta_especializacion(
        esp["division"], f"{esp['division_peso']:.1f}% del empleo estatal ({esp['division_peso_nacional']:.1f}% nacional)",
        esp["sector"], f"{esp['sector_peso']:.1f}% del empleo estatal ({esp['sector_peso_nacional']:.1f}% nacional)",
    )


# 2.2 Evolución mensual (en variación anual, con la línea nacional para comparar)
@st.fragment
def seccion_evolucion(entidad, serie_nacional, fecha, mes):
    with st.container(key="panel_evolucion_entidad"):
        _, col_desde, col_vista = st.columns([6, 2, 2])
        desde = col_desde.slider("Desde", cfg.ANIO_INICIO_SERIES, fecha.year - 1, cfg.ANIO_INICIO_SERIES, key="regional_desde")
        vista = col_vista.radio("Vista", ["Niveles", "Variación anual %"], horizontal=True, key="regional_vista_serie")

        serie = entidad["serie"]
        comparacion = None
        if vista == "Niveles":
            serie_grafica = serie[serie.index.year >= desde]
        else:
            variacion = m.variacion_anual(serie)
            serie_grafica = variacion[variacion.index.year >= desde].dropna()
            variacion_nacional = m.variacion_anual(serie_nacional)
            comparacion = variacion_nacional[variacion_nacional.index.year >= desde].dropna()

        inicio = m.nombre_mes(serie_grafica.index.min())
        comp.titulo_seccion(f"Evolución mensual: {entidad['nombre']}", f"Puestos de trabajo · {inicio} – {mes}")
        fig = g.grafica_evolucion(serie_grafica, vista, comparacion, nombre=entidad["nombre"])
        st.plotly_chart(fig, config=g.CONFIG_PLOTLY, key="regional_evolucion")


seccion_evolucion(entidad, regional["serie_nacional"], fecha, mes)

# 2.3 Composición del empleo por sector (mapa de árbol)
with st.container(key="panel_arbol"):
    col_titulo, col_leyenda = st.columns([3, 2], vertical_alignment="bottom")
    with col_titulo:
        comp.titulo_seccion(f"Composición del empleo por sector: {nombre}",
                            f"Tamaño: puestos de trabajo en {mes} · color: cambio anual vs {mes_anterior}")
    with col_leyenda:
        comp.leyenda_color(cfg.GRADIENTE_ARBOL, "−10% o menos", "0", "+10% o más", "Pérdida de empleo", "Creación de empleo")
    fig = g.arbol_composicion(entidad["arbol"])
    st.plotly_chart(fig, config=g.CONFIG_PLOTLY, key="regional_arbol")

# 2.4 Todos los sectores de la entidad
composicion = entidad["composicion"]
with st.container(key="panel_sectores_entidad"):
    comp.titulo_seccion(f"Sectores en {nombre}",
                        f"Puestos de trabajo, {mes} · variación vs {mes_anterior} · {len(composicion)} sectores · "
                        f"peso nacional: parte del empleo del sector en el país que está en {nombre}")
    vista_sectores = pd.DataFrame({
        "Sector": composicion["nombre"],
        "Empleo": composicion["actual"],
        "Variación anual": composicion["variacion_abs"],
        "Variación %": composicion["variacion_pct"],
        "Peso en la entidad": composicion["peso_entidad"],
        "Peso nacional": composicion["peso_sector_nacional"],
    })
    estilo = comp.estilo_tabla_sectores(vista_sectores)
    st.dataframe(estilo, hide_index=True, height=520, key="regional_sectores")

comp.nota(cfg.FUENTE)
