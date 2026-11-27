"""
Genera la base del tablero de empleo formal.

Lee los archivos asegurados_AAAA-MM-DD.parquet del IMSS y arma una sola base con
puestos de trabajo por mes × entidad × sector (sector_economico_2).

Uso:
    En terminal:  python gen_base_tablero.py
    En notebook:  %run gen_base_tablero.py
    Desde el orquestador: python ejecutar.py (lo corre solo si hay un mes nuevo)

Cada mes: copia el archivo nuevo a la carpeta y vuelve a correr. No hay que editar nada.
Las rutas se ajustan en config.py.
"""
import glob
import os

import pandas as pd
import polars as pl

import config as cfg

# --- Parámetros (las rutas viven en config.py) ---
CARPETA_PARQUET = cfg.CARPETA_PARQUET
RUTA_DICCIONARIO = cfg.RUTA_DICCIONARIO
RUTA_SALIDA = cfg.RUTA_BASE

LLAVES = ["cve_entidad", "sector_economico_2"]
VALORES = ["ta", "teu", "tec", "tpu", "tpc", "masa_sal_ta"]


def leer_catalogo_sectores(ruta):
    """Regresa {código: nombre} de los grupos de actividad, desde el diccionario del IMSS."""
    # En la hoja "sector 2", el código completo está en sector_economico_2_2pos
    # (la columna sector_economico_2 de esa hoja trae solo el dígito dentro de la división)
    catalogo = pd.read_excel(ruta, sheet_name="sector 2", header=1, dtype=str)
    catalogo = catalogo.set_index("sector_economico_2_2pos")["descripción sector_economico_2"]

    nombres_sectores = catalogo.to_dict()

    return nombres_sectores


def leer_catalogo_entidades(ruta):
    """Regresa {clave: nombre} de las entidades ("01": "Aguascalientes"), desde el diccionario del IMSS."""
    # La hoja "entidad-municipio" repite la entidad en cada municipio; dejamos una fila por entidad
    catalogo = pd.read_excel(ruta, sheet_name="entidad-municipio", header=1, dtype=str)
    catalogo = catalogo[["cve_entidad", "descripción entidad"]].drop_duplicates()
    catalogo = catalogo.set_index("cve_entidad")["descripción entidad"]

    nombres_entidades = catalogo.to_dict()

    return nombres_entidades


def listar_archivos(carpeta):
    """Regresa una tabla con cada archivo y el mes que le corresponde."""
    # 1. Buscamos todos los archivos de la carpeta
    rutas = sorted(glob.glob(f"{carpeta}/asegurados_*.parquet"))
    assert len(rutas) > 0, f"No encontré archivos en {carpeta}"
    archivos = pd.DataFrame({"ruta": rutas})

    # 2. El mes sale del nombre del archivo. Ignoramos el día, así los archivos
    #    mal nombrados (2010-02-29, 2011-02-29) no necesitan parche
    archivos["mes"] = archivos["ruta"].str.extract(r"(\d{4}-\d{2})-\d{2}")[0]

    # 3. Revisamos que no haya meses repetidos ni faltantes
    assert archivos["mes"].duplicated().sum() == 0, "Hay dos archivos para el mismo mes"
    esperados = pd.period_range(archivos["mes"].min(), archivos["mes"].max(), freq="M").astype(str)
    faltan = sorted(set(esperados) - set(archivos["mes"]))
    assert len(faltan) == 0, f"Faltan meses: {faltan}"

    print(f"Archivos encontrados: {len(archivos)} ({archivos['mes'].min()} a {archivos['mes'].max()})")

    return archivos


def leer_archivo(ruta, mes):
    """Lee un archivo mensual y lo agrupa por entidad y sector."""
    # Plataformas digitales (ptpd = 1): la columna existe desde julio 2025.
    # Guardamos sus puestos aparte (ta_ptpd) para poder quitar el salto que
    # generan en el total. En archivos anteriores no existe y vale 0.
    columnas = pl.read_parquet_schema(ruta).keys()
    if "ptpd" in columnas:
        ptpd = pl.col("ptpd").fill_null(0)
    else:
        ptpd = pl.lit(0)

    agregado = (
        pl.scan_parquet(ruta)
        .select(LLAVES + VALORES + [ptpd.alias("ptpd")])
        .with_columns((pl.col("ta") * pl.col("ptpd")).alias("ta_ptpd"))
        .with_columns([
            # cve_entidad: '1.0' -> '1' -> '01'
            pl.col("cve_entidad")
              .cast(pl.Float64, strict=False)
              .cast(pl.Int64, strict=False)
              .cast(pl.String)
              .fill_null("99")                 # 99 = entidad no identificada
              .str.zfill(2),

            # sector_economico_2: '1.0' -> '1'
            # Nulos a "0" y no a "99", porque "99" SÍ es un sector
            # (Servicios de Organizaciones Internacionales)
            pl.col("sector_economico_2")
              .cast(pl.Float64, strict=False)
              .cast(pl.Int64, strict=False)
              .cast(pl.String)
              .fill_null("0"),

            # Valores a Float32 para ahorrar RAM al leer
            pl.col(VALORES + ["ta_ptpd"]).cast(pl.Float32)
        ])
        .group_by(LLAVES)
        # Sumamos en Float64: en Float32 la masa salarial pierde precisión al acumularse
        .agg(pl.col(VALORES + ["ta_ptpd"]).cast(pl.Float64).sum())
        .collect()
    )

    base_mes = agregado.to_pandas()
    base_mes["date"] = pd.to_datetime(mes)          # primer día del mes

    return base_mes


def process_all_files(archivos_):
    """Lee todos los archivos y los junta en una sola base."""
    archivos = archivos_.copy()
    partes = []
    errores = []

    for i, fila in archivos.iterrows():
        try:
            base_mes = leer_archivo(fila["ruta"], fila["mes"])
            partes.append(base_mes)
        except Exception as e:
            print(f"Error en {fila['mes']}: {e}")
            errores.append(fila["mes"])

        # Avance cada 5 años de archivos
        if (i + 1) % 60 == 0:
            print(f"  ... {i + 1} de {len(archivos)}")

    # Si un archivo falló, mejor detenernos que tener un mes faltante en la base
    assert len(errores) == 0, f"No se pudieron leer: {errores}"

    base = pd.concat(partes, ignore_index=True)
    base = base[["date"] + LLAVES + VALORES + ["ta_ptpd"]]

    return base


def revisar_base(df_, catalogo_sectores, catalogo_entidades):
    """Revisiones antes de guardar. Se detiene si algo está mal."""
    df = df_.copy()

    # 1. Una sola fila por mes, entidad y sector
    duplicados = df.duplicated(["date"] + LLAVES).sum()
    assert duplicados == 0, f"Hay {duplicados} filas duplicadas"

    # 2. No debe haber puestos negativos
    assert (df["ta"] >= 0).all(), "Hay valores negativos en ta"

    # 3. Total nacional de los últimos 3 meses (comparar con gen_base.ipynb)
    #    y cuánto corresponde a plataformas digitales
    print("\nTotal nacional (ta) | plataformas digitales (ta_ptpd):")
    total = df.groupby("date")[["ta", "ta_ptpd"]].sum().tail(3)
    for fecha, fila in total.iterrows():
        print(f"  {fecha:%Y-%m}: {fila['ta']:,.0f} | {fila['ta_ptpd']:,.0f}")

    # 4. Lo que queda sin entidad o sin sector en el último mes
    ultimo = df[df["date"] == df["date"].max()]
    sin_entidad = ultimo.loc[ultimo["cve_entidad"] == "99", "ta"].sum()
    sin_sector = ultimo.loc[ultimo["sector_economico_2"] == "0", "ta"].sum()
    print(f"\nSin entidad: {sin_entidad:,.0f} | Sin sector: {sin_sector:,.0f}")

    # 5. Todos los códigos deben estar en el diccionario ("0" = sin sector, "99" = sin entidad)
    codigos = set(df["sector_economico_2"]) - {"0"}
    fuera = sorted(codigos - set(catalogo_sectores))
    assert len(fuera) == 0, f"Códigos de sector que no están en el diccionario: {fuera}"

    claves = set(df["cve_entidad"]) - {"99"}
    fuera = sorted(claves - set(catalogo_entidades))
    assert len(fuera) == 0, f"Claves de entidad que no están en el diccionario: {fuera}"
    print(f"\nEntidades en la base: {len(claves)} de {len(catalogo_entidades)}")

    # 6. Los 10 sectores con más puestos en el último mes
    print("\nSectores con más puestos (último mes):")
    sectores = ultimo.groupby("sector_economico_2")["ta"].sum().sort_values(ascending=False).head(10)
    for codigo, valor in sectores.items():
        nombre = catalogo_sectores.get(codigo, "Sin sector")
        print(f"  {codigo:>2} {nombre[:50]:<50} {valor:>12,.0f}")


def guardar_base(df, ruta):
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    df.to_parquet(ruta, index=False)
    print(f"\nGuardado: {ruta} ({len(df):,} filas)")


def ultimo_mes_archivos(carpeta):
    """Mes del archivo del IMSS más reciente, como texto: '2026-08'."""
    archivos = listar_archivos(carpeta)
    mes = archivos["mes"].max()

    return mes


def ultimo_mes_base(ruta):
    """Último mes de la base del tablero, como texto: '2026-08'. None si la base no existe."""
    if not os.path.isfile(ruta):
        return None

    fechas = pd.read_parquet(ruta, columns=["date"])["date"]
    mes = pd.to_datetime(fechas).max().strftime("%Y-%m")

    return mes


def generar_base():
    """Todo el proceso: catálogos, lectura de archivos, revisiones y guardado."""
    catalogo_sectores = leer_catalogo_sectores(RUTA_DICCIONARIO)
    catalogo_entidades = leer_catalogo_entidades(RUTA_DICCIONARIO)
    archivos = listar_archivos(CARPETA_PARQUET)
    base_sector_entidad = process_all_files(archivos)
    revisar_base(base_sector_entidad, catalogo_sectores, catalogo_entidades)
    guardar_base(base_sector_entidad, RUTA_SALIDA)


# --- Ejecución ---
# Este bloque solo corre si ejecutas el archivo (python o %run), no si lo importas
if __name__ == "__main__":
    generar_base()
