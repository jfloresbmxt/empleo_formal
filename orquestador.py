"""
Orquestador del tablero con Dagster: diagrama de flujo, avance en vivo e historial.

    python ejecutar.py --dagster

Se abre en el navegador (http://localhost:3000). Ahí:
- "Assets" > "View lineage" muestra el diagrama: archivos del IMSS → base_tablero → cifras_panorama.
- "Materialize all" corre todo; cada caja se pinta conforme avanza (en curso, listo, error).
- Cada paso guarda su bitácora, sus cifras clave y sus revisiones (verde o rojo).
- El sensor revisa cada hora si llegó un archivo del IMSS de un mes nuevo y, si llegó,
  actualiza todo solo (mientras Dagster esté abierto).

El tablero de Streamlit no va aquí: se abre aparte con `streamlit run app.py`.

Pasos (assets):
    1. base_tablero:    genera intermediate/base_tablero_empleo.parquet (gen_base_tablero.py)
    2. cifras_panorama: calcula e imprime las cifras del Panorama (revisar_metricas.py)

Revisiones de la base (asset checks):
    - meses_completos: al menos 13 meses y ninguno faltante
    - entidades_completas: las 32 entidades en el último mes
"""
import os
import sys

import dagster as dg
import pandas as pd

# Las rutas de config.py son relativas a esta carpeta: trabajamos desde aquí
CARPETA_PROYECTO = os.path.dirname(os.path.abspath(__file__))
os.chdir(CARPETA_PROYECTO)
sys.path.insert(0, CARPETA_PROYECTO)

import config as cfg                                                          # noqa: E402
import formato as f                                                           # noqa: E402
import metricas as m                                                          # noqa: E402
from gen_base_tablero import generar_base, ultimo_mes_archivos, ultimo_mes_base  # noqa: E402
from revisar_metricas import revisar_cifras                                   # noqa: E402


# =============================================================================
# 1. Pasos (assets)
# =============================================================================
@dg.asset(
    group_name="empleo_imss",
    description="Base del tablero: puestos de trabajo por mes, entidad y sector (sale de los archivos del IMSS).",
)
def base_tablero():
    # 1. Generamos la base (lee todos los archivos, revisa y guarda)
    generar_base()

    # 2. Datos para mostrar en Dagster
    base = pd.read_parquet(cfg.RUTA_BASE, columns=["date", "ta"])
    ultimo = base["date"].max()
    total_ultimo = base.loc[base["date"] == ultimo, "ta"].sum()

    resultado = dg.MaterializeResult(metadata={
        "último mes": m.nombre_mes(ultimo),
        "meses": int(base["date"].nunique()),
        "filas": len(base),
        "empleo formal (último mes)": f.fmt_numero(total_ultimo),
    })

    return resultado


@dg.asset(
    group_name="empleo_imss",
    deps=[base_tablero],
    description="Cifras del Panorama para compararlas con el reporte del IMSS.",
)
def cifras_panorama():
    # 1. Impresión completa (queda en la bitácora del paso)
    revisar_cifras()

    # 2. Cifras clave para verlas en Dagster sin abrir la bitácora
    base = m.cargar_base(cfg.RUTA_BASE)
    nombres_sec = m.nombres_sectores(cfg.RUTA_DICCIONARIO)
    nombres_ent = m.nombres_entidades(cfg.RUTA_DICCIONARIO)
    resumen = m.resumen_cambio_anual(base, m.ultimo_mes(base), nombres_sec, nombres_ent)

    sectores = resumen["sectores"]
    entidades = resumen["entidades"]

    resultado = dg.MaterializeResult(metadata={
        "mes": m.nombre_mes(resumen["fecha"]),
        "empleo formal": f.fmt_millones(resumen["total"]),
        "cambio anual": f.fmt_mil_pct(resumen["cambio"], resumen["cambio_pct"]),
        "sector con mayor creación": sectores.iloc[-1]["nombre"],
        "sector con mayor pérdida": sectores.iloc[0]["nombre"],
        "entidad con mayor creación": entidades.iloc[-1]["nombre"],
        "entidad con mayor pérdida": entidades.iloc[0]["nombre"],
    })

    return resultado


# =============================================================================
# 2. Revisiones de la base (asset checks): salen en verde o rojo en Dagster
# =============================================================================
@dg.asset_check(asset=base_tablero, description="Al menos 13 meses (para comparar contra el año anterior) y ninguno faltante.")
def meses_completos():
    fechas = pd.read_parquet(cfg.RUTA_BASE, columns=["date"])["date"].drop_duplicates()
    fechas = pd.to_datetime(fechas)

    esperados = pd.date_range(fechas.min(), fechas.max(), freq="MS")
    faltan = sorted(set(esperados) - set(fechas))
    paso = len(faltan) == 0 and len(fechas) >= 13

    resultado = dg.AssetCheckResult(passed=paso, metadata={
        "meses": len(fechas),
        "faltan": ", ".join(m.nombre_mes_corto(fecha) for fecha in faltan) or "ninguno",
    })

    return resultado


@dg.asset_check(asset=base_tablero, description="Las 32 entidades tienen datos en el último mes.")
def entidades_completas():
    base = pd.read_parquet(cfg.RUTA_BASE, columns=["date", "cve_entidad"])
    ultimo = base["date"].max()

    entidades = base.loc[base["date"] == ultimo, "cve_entidad"].unique()
    entidades = [clave for clave in entidades if clave != cfg.SIN_ENTIDAD]

    resultado = dg.AssetCheckResult(passed=len(entidades) == 32, metadata={
        "entidades": len(entidades),
    })

    return resultado


# =============================================================================
# 3. Trabajo y sensor: actualizar todo cuando llega un mes nuevo
# =============================================================================
actualizar_tablero = dg.define_asset_job(
    name="actualizar_tablero",
    selection=dg.AssetSelection.groups("empleo_imss"),
    description="Genera la base y calcula las cifras del Panorama.",
)


@dg.sensor(
    job=actualizar_tablero,
    minimum_interval_seconds=3600,                      # revisa cada hora
    default_status=dg.DefaultSensorStatus.RUNNING,      # encendido desde el inicio
    description="Corre actualizar_tablero cuando hay un archivo del IMSS de un mes más reciente que la base.",
)
def sensor_mes_nuevo():
    mes_archivos = ultimo_mes_archivos(cfg.CARPETA_PARQUET)
    mes_base = ultimo_mes_base(cfg.RUTA_BASE)

    if mes_base is not None and mes_archivos <= mes_base:
        return dg.SkipReason(f"La base está al día ({mes_base}).")

    # run_key: Dagster corre una sola vez por mes, aunque el sensor lo vuelva a ver
    peticion = dg.RunRequest(run_key=f"mes_{mes_archivos}")

    return peticion


# =============================================================================
# 4. Todo lo que Dagster debe conocer
# =============================================================================
defs = dg.Definitions(
    assets=[base_tablero, cifras_panorama],
    asset_checks=[meses_completos, entidades_completas],
    jobs=[actualizar_tablero],
    sensors=[sensor_mes_nuevo],
)
