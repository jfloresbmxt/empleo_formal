"""
Carga de datos del tablero, con caché de Streamlit.

Las páginas solo llaman a estas funciones. La primera vez se lee la base y se
hacen los cálculos; después Streamlit los guarda en memoria y la página abre al
instante, aunque muevas los filtros.

La caché se renueva sola cuando cambia la base: la fecha de modificación del
archivo entra como argumento, así que un archivo nuevo es una llamada nueva.
"""
import json
import os

import streamlit as st

import config as cfg
import metricas as m


def fecha_archivo_base():
    """Fecha de modificación de la base. Si no existe, detiene la página con un aviso."""
    if not os.path.exists(cfg.RUTA_BASE):
        st.error(f"No encontré la base en `{cfg.RUTA_BASE}`. Corre primero `python gen_base_tablero.py`.")
        st.stop()
    if not os.path.exists(cfg.RUTA_DICCIONARIO):
        st.error(f"No encontré el diccionario del IMSS en `{cfg.RUTA_DICCIONARIO}`. Revisa RUTA_DICCIONARIO en config.py.")
        st.stop()

    fecha = os.path.getmtime(cfg.RUTA_BASE)

    return fecha


@st.cache_data(show_spinner="Cargando la base del IMSS…")
def cargar_datos(fecha_archivo):
    """Base (con permanentes y eventuales) y catálogos. fecha_archivo solo sirve para renovar la caché."""
    base = m.cargar_base(cfg.RUTA_BASE, m.COLUMNAS_DINAMICA)
    nombres_sec = m.nombres_sectores(cfg.RUTA_DICCIONARIO)
    nombres_ent = m.nombres_entidades(cfg.RUTA_DICCIONARIO)

    # Sectores que no vengan en el diccionario: que al menos tengan nombre
    for codigo in base["sector_economico_2"].unique():
        if codigo not in nombres_sec:
            nombres_sec[codigo] = f"Sector {codigo}"

    return base, nombres_sec, nombres_ent


@st.cache_data
def cargar_mapa():
    """Contornos de las 32 entidades (GeoJSON, con la clave de entidad en properties.cve)."""
    with open(cfg.RUTA_MAPA, encoding="utf-8") as archivo:
        mapa = json.load(archivo)
    return mapa


# =============================================================================
# Panorama
# =============================================================================
@st.cache_data(show_spinner="Calculando el panorama…")
def datos_panorama(fecha_archivo, medida):
    """Todo lo que usa la página de Panorama. medida: "ta", "per" o "eve"."""
    base, nombres_sec, nombres_ent = cargar_datos(fecha_archivo)
    fecha = m.ultimo_mes(base)

    # 1. Tarjetas y cambio anual por sector y entidad
    resumen = m.resumen_cambio_anual(base, fecha, nombres_sec, nombres_ent, medida)

    # 2. Series mensuales para la evolución mensual
    total = m.total_por_mes(base, medida)
    series_sector = m.series_por_sector(base, medida)
    grupos = m.sectores_por_division(base)

    # 3. Sectores con más empleo (promedio ene–M de cada año)
    mas_empleo = m.sectores_con_mas_empleo(base, fecha, cfg.N_SECTORES_MAS_EMPLEO, cfg.ANIO_INICIO_BARRAS, medida)

    panorama = {
        "fecha": fecha,
        "resumen": resumen,
        "total": total,
        "series_sector": series_sector,
        "grupos": grupos,
        "mas_empleo": mas_empleo,
        "nombres_sec": nombres_sec,
    }

    return panorama


@st.cache_data(show_spinner=False)
def datos_comparacion(fecha_archivo, medida, fecha_base):
    """Último mes contra fecha_base, por sector y por entidad (para el cambio por sector y entidad del Panorama)."""
    base, nombres_sec, nombres_ent = cargar_datos(fecha_archivo)
    fecha = m.ultimo_mes(base)

    sectores = m.comparar_meses(base, "sector_economico_2", fecha, medida, fecha_base)
    sectores = sectores.drop(index=cfg.SIN_SECTOR, errors="ignore")
    sectores["nombre"] = sectores.index.map(nombres_sec)

    entidades = m.comparar_meses(base, "cve_entidad", fecha, medida, fecha_base)
    entidades = entidades.drop(index=cfg.SIN_ENTIDAD, errors="ignore")
    entidades["nombre"] = entidades.index.map(nombres_ent)

    return sectores, entidades


# =============================================================================
# Detalle por sector
# =============================================================================
@st.cache_data(show_spinner=False)
def datos_sector(fecha_archivo, codigo):
    """Tarjetas, serie y cambio por entidad de un sector."""
    base, nombres_sec, nombres_ent = cargar_datos(fecha_archivo)
    fecha = m.ultimo_mes(base)
    claves = claves_entidades(base)

    resumen = m.resumen_sector(base, codigo, fecha, nombres_sec, nombres_ent, claves)
    resumen["nombre"] = nombres_sec[codigo]

    return resumen


def claves_entidades(base):
    """Las 32 claves de entidad que hay en la base (sin la de registros sin entidad)."""
    claves = sorted(base["cve_entidad"].unique())
    claves = [clave for clave in claves if clave != cfg.SIN_ENTIDAD]
    return claves


# =============================================================================
# Vista regional
# =============================================================================
@st.cache_data(show_spinner="Calculando la vista regional…")
def datos_regional(fecha_archivo):
    """Cambio anual de todas las entidades, su lugar por crecimiento y la serie nacional."""
    base, nombres_sec, nombres_ent = cargar_datos(fecha_archivo)
    fecha = m.ultimo_mes(base)

    nacional = m.resumen_cambio_anual(base, fecha, nombres_sec, nombres_ent)
    entidades = nacional["entidades"].copy()
    entidades["lugar"] = m.lugar_por_crecimiento(entidades)

    regional = {
        "fecha": fecha,
        "nacional": nacional,
        "entidades": entidades,
        "serie_nacional": m.total_por_mes(base),
    }

    return regional


@st.cache_data(show_spinner=False)
def datos_entidad(fecha_archivo, cve):
    """Análisis de una entidad: tarjetas, serie, composición por sector, especialización y mapa de árbol."""
    base, nombres_sec, nombres_ent = cargar_datos(fecha_archivo)
    regional = datos_regional(fecha_archivo)
    fecha = regional["fecha"]
    nacional = regional["nacional"]

    base_entidad = base[base["cve_entidad"] == cve]
    resumen = m.resumen_cambio_anual(base_entidad, fecha, nombres_sec, nombres_ent)
    composicion = m.composicion_entidad(base, cve, fecha, nombres_sec, nacional["sectores"], nacional["total"])

    entidad = {
        "nombre": nombres_ent[cve],
        "resumen": resumen,
        "participacion": resumen["total"] / nacional["total"] * 100,
        "lugar": int(regional["entidades"].loc[cve, "lugar"]),
        "serie": m.total_por_mes(base_entidad),
        "composicion": composicion,
        "especializacion": m.especializacion(composicion),
        "arbol": m.piezas_arbol(composicion, cfg.N_SECTORES_ARBOL),
    }

    return entidad


# =============================================================================
# Tabla dinámica
# =============================================================================
@st.cache_data(show_spinner="Preparando la tabla dinámica…")
def datos_tabla_dinamica(fecha_archivo):
    """Base para la tabla dinámica: nombres en lugar de claves, año, mes y tipos de puesto."""
    base, nombres_sec, nombres_ent = cargar_datos(fecha_archivo)
    base_dinamica = m.preparar_base_dinamica(base, nombres_sec, nombres_ent)

    return base_dinamica
