"""
Página 2: Detalle por sector.

1. Sector (por división) y tarjetas: empleo, cambio anual y entidades
2. Evolución mensual, con año de inicio y vista
3. El sector por entidad: niveles, variación absoluta o variación %, en mapa y en barras
"""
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
base, nombres_sec, nombres_ent = datos.cargar_datos(fecha_archivo)
grupos = datos.datos_panorama(fecha_archivo, "ta")["grupos"]
fecha = m.ultimo_mes(base)
mes = m.nombre_mes(fecha)
mes_anterior = m.nombre_mes(m.mismo_mes_anio_anterior(fecha))

comp.encabezado(fecha, "Detalle por sector")

# =============================================================================
# 1. Sector y tarjetas
# =============================================================================
col_div, col_sec, _ = st.columns([3, 3, 4])
codigos, nombre = comp.selector_sector(grupos, nombres_sec, "sector", False, col_div, col_sec,
                                       con_toda_division=False, sector_inicial=cfg.SECTOR_INICIAL)
codigo = codigos[0]
sector = datos.datos_sector(fecha_archivo, codigo)

comp.titulo_seccion(nombre, f"Cambio anual: {mes} vs {mes_anterior}")

entidades = sector["entidades"]          # de la mayor pérdida a la mayor creación
entidad_sube = entidades.iloc[-1]
entidad_baja = entidades.iloc[0]

# Si ninguna entidad crea (o pierde) empleo, se dice así
nombre_sube = entidad_sube["nombre"]
texto_sube = f.fmt_mil_pct(entidad_sube["variacion_abs"], entidad_sube["variacion_pct"])
if entidad_sube["variacion_abs"] <= 0:
    nombre_sube = "Ninguna entidad"
    texto_sube = ""
nombre_baja = entidad_baja["nombre"]
texto_baja = f.fmt_mil_pct(entidad_baja["variacion_abs"], entidad_baja["variacion_pct"])
if entidad_baja["variacion_abs"] >= 0:
    nombre_baja = "Ninguna entidad"
    texto_baja = ""

col1, col2, col3 = st.columns(3, gap="small")
with col1:
    comp.tarjeta_valor(
        titulo="Empleo en el sector",
        valor=f.fmt_numero(sector["total"]),
        detalle=f"puestos de trabajo, {mes}",
        etiqueta="Participación en el empleo formal",
        texto=f"{sector['participacion']:.1f}% del total",
    )
with col2:
    comp.tarjeta_valor(
        titulo="Cambio anual",
        valor=f.fmt_mil(sector["cambio"]),
        detalle=f"{f.fmt_pct(sector['cambio_pct'])} vs {mes_anterior}",
        etiqueta="Entidades con pérdida de empleo",
        texto=f"{sector['entidades_con_perdida']} de {len(entidades)}",
    )
with col3:
    comp.tarjeta_extremos("Entidades", nombre_sube, texto_sube, nombre_baja, texto_baja)


# =============================================================================
# 2. Evolución mensual (panel blanco)
# =============================================================================
@st.fragment
def seccion_evolucion(sector, codigo, fecha, mes):
    with st.container(key="panel_evolucion"):
        # 2.1 Filtros
        _, col_desde, col_vista = st.columns([6, 2, 2])
        desde = col_desde.slider("Desde", cfg.ANIO_INICIO_SERIES, fecha.year - 1, cfg.ANIO_INICIO_SERIES, key="sector_desde")
        vista = col_vista.radio("Vista", ["Niveles", "Variación anual %"], horizontal=True, key="sector_vista")

        # 2.2 Serie
        serie = sector["serie"]
        variacion = m.variacion_anual(serie)
        if vista == "Niveles":
            serie_grafica = serie[serie.index.year >= desde]
        else:
            serie_grafica = variacion[variacion.index.year >= desde].dropna()

        # 2.3 Título, gráfica y nota
        inicio = m.nombre_mes(serie_grafica.index.min())
        comp.titulo_seccion("Evolución mensual", f"Puestos de trabajo · {inicio} – {mes}")
        fig = g.grafica_evolucion(serie_grafica, vista)
        st.plotly_chart(fig, config=g.CONFIG_PLOTLY, key="sector_evolucion")
        if codigo in cfg.SECTORES_PLATAFORMAS:
            comp.nota(cfg.NOTA_PLATAFORMAS_SERIE)


seccion_evolucion(sector, codigo, fecha, mes)


# =============================================================================
# 3. El sector por entidad: mapa y barras
# =============================================================================
@st.fragment
def seccion_entidades(entidades_, nombre, total_sector, mes, mes_anterior):
    MODOS = {"niv": "Niveles", "abs": "Variación absoluta", "pct": "Variación %"}
    periodo = f"{mes} vs {mes_anterior}"

    # 3.1 Título y qué mostrar
    col_titulo, col_modo = st.columns([3, 2], vertical_alignment="bottom")
    modo = col_modo.radio("Mostrar", list(MODOS), format_func=MODOS.get, horizontal=True, key="sector_modo")
    SUBTITULOS = {"niv": f"Puestos de trabajo en {mes} en cada entidad",
                  "abs": f"Cambio en número de puestos, {periodo}",
                  "pct": f"Variación porcentual, {periodo}"}
    with col_titulo:
        comp.titulo_seccion(f"{nombre} por entidad", SUBTITULOS[modo])

    # 3.2 Valor de cada entidad y escala de color
    entidades = entidades_.copy()
    COLUMNAS = {"niv": "actual", "abs": "variacion_abs", "pct": "variacion_pct"}
    columna = COLUMNAS[modo]
    absolutos = entidades[columna].abs().dropna()
    if modo == "pct":
        # Una entidad con muy poco empleo puede crecer +150%: la escala llega al percentil 90 y lo demás se satura
        escala = absolutos.quantile(0.9)
    else:
        escala = absolutos.max()
    if not escala > 0:
        escala = 1

    # 3.3 Textos de cada entidad (cursor y etiqueta de la barra)
    textos = []
    etiquetas = []
    for fila in entidades.itertuples():
        if modo == "niv":
            participacion = fila.actual / total_sector * 100 if total_sector > 0 else 0
            textos.append(f"<b>{fila.nombre}</b><br>{f.fmt_numero(fila.actual)} puestos ({participacion:.1f}% del sector)")
            etiquetas.append(f"{fila.actual / 1000:,.1f} mil" if fila.actual >= 1000 else f.fmt_numero(fila.actual))
        elif modo == "abs":
            textos.append(f"<b>{fila.nombre}</b><br>{f.fmt_cambio(fila.variacion_abs)} empleos ({f.fmt_pct(fila.variacion_pct)})")
            etiquetas.append(f.fmt_cambio(fila.variacion_abs))
        else:
            textos.append(f"<b>{fila.nombre}</b><br>{f.fmt_pct(fila.variacion_pct)} ({f.fmt_cambio(fila.variacion_abs)} empleos)")
            etiquetas.append(f.fmt_pct(fila.variacion_pct))
    entidades["texto"] = textos
    entidades["etiqueta"] = etiquetas

    col_mapa, col_barras = st.columns([2, 1], gap="small")

    # 3.4 Mapa con su leyenda
    TITULOS_MAPA = {"niv": "Mapa del empleo", "abs": "Mapa del cambio anual del empleo",
                    "pct": "Mapa de la variación anual del empleo"}
    with col_mapa.container(key="panel_mapa"):
        comp.titulo_seccion(TITULOS_MAPA[modo], SUBTITULOS[modo])
        fig = g.mapa_entidades(datos.cargar_mapa(), entidades, columna, modo, escala, textos)
        st.plotly_chart(fig, config=g.CONFIG_PLOTLY, key="sector_mapa")
        if modo == "niv":
            comp.leyenda_color(cfg.GRADIENTE_NIVELES, "0", "", f"{escala / 1000:,.1f} mil", "Menos empleo", "Más empleo")
        elif modo == "abs":
            comp.leyenda_color(cfg.GRADIENTE_DIVERGENTE, f.fmt_cambio(-escala), "0", f.fmt_cambio(escala),
                               "Pérdida de empleo", "Creación de empleo")
        else:
            comp.leyenda_color(cfg.GRADIENTE_DIVERGENTE, f"−{escala:.0f}% o menos", "0", f"+{escala:.0f}% o más",
                               "Pérdida de empleo", "Creación de empleo")

    # 3.5 Barras de las 32 entidades, de mayor a menor
    TITULOS_BARRAS = {"niv": "Empleo por entidad", "abs": "Cambio anual del empleo por entidad",
                      "pct": "Variación anual del empleo por entidad"}
    ordenadas = entidades.sort_values(columna, ascending=False, na_position="last")
    with col_barras.container(key="panel_barras"):
        subtitulo = SUBTITULOS[modo]
        if modo == "pct":
            subtitulo = f"{subtitulo} · n.d.: sin empleo en el sector hace un año"
        comp.titulo_seccion(TITULOS_BARRAS[modo], subtitulo)
        fig = g.grafica_barras_entidades(list(ordenadas["nombre"]), list(ordenadas[columna]), modo, escala,
                                         list(ordenadas["etiqueta"]), list(ordenadas["texto"]))
        st.plotly_chart(fig, config=g.CONFIG_PLOTLY, key="sector_barras")


seccion_entidades(entidades, nombre, sector["total"], mes, mes_anterior)

comp.nota(f"{cfg.NOTA_HOMOLOGACION} {cfg.FUENTE}")
