"""
Página 4: Tabla dinámica.

Se elige qué va en filas y columnas, qué valor calcular y qué filtrar; la tabla se arma
sola con los datos mensuales (2000 en adelante) y se puede descargar a Excel.
"""
import io

import pandas as pd
import streamlit as st

import componentes as comp
import config as cfg
import datos
import metricas as m

comp.aplicar_estilos()

# =============================================================================
# Datos (con caché: solo se preparan la primera vez)
# =============================================================================
fecha_archivo = datos.fecha_archivo_base()
base = datos.datos_tabla_dinamica(fecha_archivo)
# Meses con datos, del más reciente al más antiguo
fecha = base["Mes"].max()
meses_disponibles = list(pd.date_range(base["Mes"].min(), fecha, freq="MS"))

comp.encabezado(fecha, "Tabla dinámica")
comp.titulo_seccion("Tabla dinámica", "Elige qué va en filas y columnas, qué valor calcular y qué filtrar · "
                                      "puestos de trabajo afiliados al IMSS, datos mensuales")

# Nombres de las opciones (lo que se ve en las listas)
OPCIONES_FILAS = {"ent": "Entidad", "sec": "Sector", "div": "División", "fecha": "Mes"}
OPCIONES_COLUMNAS = {"no": "Ninguna", "fecha": "Mes", "div": "División", "tipo": "Tipo de puesto"}
OPCIONES_VALOR = {"puestos": "Puestos de trabajo", "salario": "Salario diario promedio"}
OPCIONES_TIPO = {"ta": "Total", "per": "Permanentes", "eve": "Eventuales"}
OPCIONES_CALCULO = {"nivel": "Nivel", "vabs": "Variación anual absoluta", "vpct": "Variación anual %", "part": "Participación %"}
OPCIONES_ORDEN = {"valor": "Mayor a menor", "nombre": "Alfabético"}


col_config, col_tabla = st.columns([1, 3.4], gap="medium")

# =============================================================================
# 1. Configuración
# =============================================================================
with col_config.container(key="panel_configuracion"):
    # 1.1 Estructura (no se puede repetir la dimensión de filas en columnas)
    st.markdown('<div class="seccion-titulo">Estructura</div>', unsafe_allow_html=True)
    filas = st.selectbox("Filas", list(OPCIONES_FILAS), format_func=OPCIONES_FILAS.get, key="tabla_filas")

    columnas_posibles = []
    for clave in OPCIONES_COLUMNAS:
        repetida = clave == filas or (filas == "sec" and clave == "div")
        if not repetida:
            columnas_posibles.append(clave)
    columnas = st.selectbox("Columnas", columnas_posibles, index=columnas_posibles.index("fecha") if "fecha" in columnas_posibles else 0,
                            format_func=OPCIONES_COLUMNAS.get, key=f"tabla_columnas_{filas}")

    # 1.2 Valor
    st.markdown('<div class="seccion-titulo">Valor</div>', unsafe_allow_html=True)
    valor = st.selectbox("Medida", list(OPCIONES_VALOR), format_func=OPCIONES_VALOR.get, key="tabla_valor")

    # El salario sale de la masa salarial de todos los puestos: no hay salario por tipo
    tipo_bloqueado = valor == "salario" or columnas == "tipo"
    tipo = st.selectbox("Tipo de puesto", list(OPCIONES_TIPO), format_func=OPCIONES_TIPO.get,
                        disabled=tipo_bloqueado, key="tabla_tipo")
    if tipo_bloqueado:
        tipo = "ta"
        if valor == "salario":
            st.caption("El salario solo existe para el total de puestos.")
        else:
            st.caption("Los tipos de puesto ya están en las columnas.")

    calculos_posibles = list(OPCIONES_CALCULO)
    if valor == "salario":
        calculos_posibles.remove("part")
    calculo = st.selectbox("Cálculo", calculos_posibles, format_func=OPCIONES_CALCULO.get, key=f"tabla_calculo_{valor}")

    # 1.3 Filtros
    st.markdown('<div class="seccion-titulo">Filtros</div>', unsafe_allow_html=True)
    # Las variaciones anuales empiezan 12 meses después del primer dato
    es_variacion = calculo in ("vabs", "vpct")
    meses_validos = meses_disponibles
    if es_variacion:
        meses_validos = meses_disponibles[12:]

    usa_meses = filas == "fecha" or columnas == "fecha"
    if usa_meses:
        # Periodo: por omisión, los últimos 12 meses (listas del más reciente al más antiguo)
        recientes_primero = meses_validos[::-1]
        col_desde, col_hasta = st.columns(2)
        desde = col_desde.selectbox("Desde", recientes_primero, index=11, format_func=m.nombre_mes_corto,
                                    key=f"tabla_desde_{calculo}")
        hasta = col_hasta.selectbox("Hasta", recientes_primero, index=0, format_func=m.nombre_mes_corto,
                                    key=f"tabla_hasta_{calculo}")
        if desde > hasta:
            st.caption("«Desde» es posterior a «Hasta»: se intercambian.")
            desde, hasta = hasta, desde
        mes = hasta
    else:
        recientes_primero = meses_validos[::-1]
        mes = st.selectbox("Mes", recientes_primero, format_func=m.nombre_mes, key=f"tabla_mes_{calculo}")
        desde = mes
        hasta = mes

    entidades = ["Todas"] + sorted(base["Entidad"].unique(), key=m.quitar_acentos)
    entidad = st.selectbox("Entidad", entidades, key="tabla_entidad")
    divisiones = ["Todas"] + list(cfg.DIVISIONES_CORTAS.values())
    division = st.selectbox("División", divisiones, key="tabla_division")

    # Sector: los de la división elegida (o todos), en orden alfabético
    if division == "Todas":
        sectores_division = base["Sector"].unique()
    else:
        sectores_division = base.loc[base["División"] == division, "Sector"].unique()
    sectores = ["Todos"] + sorted(sectores_division, key=m.quitar_acentos)
    sector = st.selectbox("Sector", sectores, key=f"tabla_sector_{division}")

    # 1.4 Orden
    st.markdown('<div class="seccion-titulo">Orden</div>', unsafe_allow_html=True)
    orden = st.radio("Orden", list(OPCIONES_ORDEN), format_func=OPCIONES_ORDEN.get, horizontal=True,
                     label_visibility="collapsed", key="tabla_orden")

# =============================================================================
# 2. Tabla
# =============================================================================
tabla = m.tabla_dinamica(base, filas, columnas, valor, tipo, calculo, mes, desde, hasta, entidad, division, sector, orden)

# 2.1 Título y subtítulo
nombre_valor = OPCIONES_VALOR[valor]
if valor == "puestos" and tipo != "ta":
    nombre_valor = f"{nombre_valor} {OPCIONES_TIPO[tipo].lower()}"
titulo = f"{nombre_valor} por {OPCIONES_FILAS[filas].lower()}"
if columnas != "no":
    titulo = f"{titulo} y {OPCIONES_COLUMNAS[columnas].lower()}"
if calculo != "nivel":
    titulo = f"{titulo} · {OPCIONES_CALCULO[calculo].lower()}"

partes = []
if usa_meses:
    partes.append(f"{m.nombre_mes(desde)} – {m.nombre_mes(hasta)}")
else:
    partes.append(m.nombre_mes(mes))
if es_variacion:
    partes.append("contra el mismo mes del año anterior")
partes.append("todas las entidades" if entidad == "Todas" else entidad)
if sector != "Todos":
    partes.append(sector)
else:
    partes.append("todas las divisiones" if division == "Todas" else division)
if valor == "salario":
    partes.append("pesos por día")
subtitulo = " · ".join(partes)

with col_tabla.container(key="panel_tabla"):
    col_titulo, col_boton = st.columns([4, 1], vertical_alignment="bottom")
    with col_titulo:
        comp.titulo_seccion(titulo, subtitulo)

    # 2.2 Descarga a Excel (con los números sin formato, para poder seguir calculando)
    archivo = io.BytesIO()
    tabla.to_excel(archivo, sheet_name="Tabla dinámica")
    col_boton.download_button("Descargar a Excel", data=archivo.getvalue(), file_name="tabla_dinamica_empleo.xlsx",
                              mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                              key="tabla_descargar")

    # 2.3 Tabla con formato y colores
    if tabla.empty:
        st.info("No hay datos con esta combinación de filtros.")
    else:
        estilo = comp.estilo_tabla_dinamica(tabla, valor, calculo)
        alto = min(720, 35 * (len(tabla) + 1) + 3)
        st.dataframe(estilo, hide_index=True, height=alto, key="tabla_resultado")

    # 2.4 Notas
    nota = cfg.NOTA_TABLA_DINAMICA
    if tipo != "per" or columnas == "tipo":
        nota = f"{nota} {cfg.NOTA_PLATAFORMAS_TABLA}"
    comp.nota(nota)

comp.nota(cfg.FUENTE)
