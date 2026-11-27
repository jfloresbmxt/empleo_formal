"""
Cálculos del tablero de empleo formal.

Aquí no hay nada de Streamlit: cada función recibe la base y regresa una tabla,
una serie o un número. Así puedes revisar cualquier cálculo en un notebook:

    import config as cfg
    import metricas as m
    base = m.cargar_base(cfg.RUTA_BASE)
    m.comparar_meses(base, "cve_entidad", m.ultimo_mes(base))

Dos tipos de comparación anual:
- comparar_meses:            último mes vs el mismo mes del año anterior
                             (tarjetas, cambio por sector y por entidad).
- promedio_periodo_por_anio: promedio ene–M de cada año
                             (Sectores con más empleo formal).
"""
import pandas as pd

import config as cfg
from gen_base_tablero import leer_catalogo_entidades, leer_catalogo_sectores

COLUMNAS_BASE = ["date", "cve_entidad", "sector_economico_2", "ta"]
COLUMNAS_DINAMICA = COLUMNAS_BASE + ["teu", "tec", "tpu", "tpc", "masa_sal_ta"]


# =============================================================================
# 1. Carga y catálogos
# =============================================================================
def cargar_base(ruta, columnas=COLUMNAS_BASE):
    """Lee la base que genera gen_base_tablero.py y junta los sectores de SECTORES_JUNTAR."""
    base = pd.read_parquet(ruta, columns=columnas)
    base["date"] = pd.to_datetime(base["date"])

    # Bebidas (21) + tabaco (22) quedan como un solo sector
    base["sector_economico_2"] = base["sector_economico_2"].replace(cfg.SECTORES_JUNTAR)

    # Tipos de puesto: permanentes (urbanos + del campo) y eventuales (urbanos + del campo)
    if "tpu" in base.columns:
        base["per"] = base["tpu"] + base["tpc"]
        base["eve"] = base["teu"] + base["tec"]

    return base


def nombres_entidades(ruta_diccionario):
    """{clave: nombre} de las entidades, acortando los nombres largos."""
    catalogo = leer_catalogo_entidades(ruta_diccionario)

    nombres = {}
    for clave, nombre in catalogo.items():
        nombres[clave] = cfg.NOMBRES_CORTOS_ENTIDADES.get(nombre, nombre)

    return nombres


def nombres_sectores(ruta_diccionario):
    """{código: nombre} de los sectores: homologados con el SCIAN en manufacturas y recortados en el resto."""
    catalogo = leer_catalogo_sectores(ruta_diccionario)

    nombres = {}
    for codigo, nombre in catalogo.items():
        if codigo in cfg.NOMBRES_HOMOLOGADOS:
            nombres[codigo] = cfg.NOMBRES_HOMOLOGADOS[codigo]
        else:
            # "Confección de Prendas...; excepto Calzado" -> "Confección de prendas..."
            nombre = nombre.split(";")[0].split("(")[0].strip()
            nombres[codigo] = nombre[0] + nombre[1:].lower()

    return nombres


def division_de(codigo):
    """División del IMSS de un sector: '38' -> '3', '75' -> '7', '1' -> '0'. Los grupos 20–39 son la división 3."""
    numero = int(codigo)
    division = numero // 10
    if division == 2:
        division = 3

    division_texto = str(division)

    return division_texto


def sectores_por_division(base):
    """{división: [códigos]} con los sectores que aparecen en la base, en orden numérico."""
    codigos = base["sector_economico_2"].unique()
    codigos = [codigo for codigo in codigos if codigo != cfg.SIN_SECTOR]
    codigos = sorted(codigos, key=int)

    grupos = {}
    for division in cfg.DIVISIONES:
        grupos[division] = [codigo for codigo in codigos if division_de(codigo) == division]

    return grupos


# =============================================================================
# 2. Periodo
# =============================================================================
def ultimo_mes(base):
    fecha = base["date"].max()
    return fecha


def mismo_mes_anio_anterior(fecha):
    fecha_anterior = fecha - pd.DateOffset(years=1)
    return fecha_anterior


def nombre_mes(fecha):
    """2026-08-01 -> 'agosto 2026'"""
    texto = f"{cfg.MESES[fecha.month - 1]} {fecha.year}"
    return texto


def nombre_mes_corto(fecha):
    """2026-08-01 -> 'ago-26'"""
    texto = f"{cfg.MESES[fecha.month - 1][:3]}-{str(fecha.year)[2:]}"
    return texto


def nombre_periodo(fecha):
    """2026-08-01 -> 'ene–ago'"""
    if fecha.month == 1:
        return "enero"
    texto = f"ene–{cfg.MESES[fecha.month - 1][:3]}"
    return texto


# =============================================================================
# 3. Series mensuales
# =============================================================================
# medida: "ta" (todos los puestos), "per" (permanentes) o "eve" (eventuales)
def total_por_mes(base, medida="ta"):
    """Empleo formal total por mes (incluye registros sin sector y sin entidad)."""
    serie = base.groupby("date")[medida].sum()
    return serie


def series_por_sector(base, medida="ta"):
    """Puestos por mes: una fila por mes y una columna por sector."""
    tabla = base.pivot_table(index="date", columns="sector_economico_2", values=medida, aggfunc="sum")
    tabla = tabla.fillna(0)
    tabla.columns.name = None

    return tabla


def variacion_anual(serie):
    """Variación % contra el mismo mes del año anterior."""
    variacion = (serie / serie.shift(12) - 1) * 100
    # Sin puestos el año anterior no hay variación
    variacion = variacion.replace([float("inf"), float("-inf")], float("nan"))
    return variacion


# =============================================================================
# 4. Comparaciones anuales
# =============================================================================
def comparar_meses(base_, columna, fecha, medida="ta", fecha_anterior=None):
    """
    Un mes contra otro, por sector o por entidad (columna).
    Si no se da fecha_anterior, se compara contra el mismo mes del año anterior.
    """
    base = base_.copy()
    if fecha_anterior is None:
        fecha_anterior = mismo_mes_anio_anterior(fecha)

    # 1. Nos quedamos solo con los dos meses
    base = base[base["date"].isin([fecha_anterior, fecha])]

    # 2. Una fila por sector (o entidad) y una columna por mes
    tabla = base.pivot_table(index=columna, columns="date", values=medida, aggfunc="sum").fillna(0)
    tabla = tabla.reindex(columns=[fecha_anterior, fecha], fill_value=0)
    tabla = tabla.rename(columns={fecha_anterior: "anterior", fecha: "actual"})
    tabla.columns.name = None

    # 3. Variaciones (sin puestos el año anterior no hay variación %)
    tabla["variacion_abs"] = tabla["actual"] - tabla["anterior"]
    tabla["variacion_pct"] = tabla["variacion_abs"] / tabla["anterior"] * 100
    tabla["variacion_pct"] = tabla["variacion_pct"].replace([float("inf"), float("-inf")], float("nan"))

    tabla = tabla.sort_values("variacion_abs")

    return tabla


def promedio_periodo_por_anio(base_, mes_fin, anio_inicio, medida="ta"):
    """Promedio ene–mes_fin de cada año, por sector: una fila por sector y una columna por año."""
    base = base_.copy()
    base = base[(base["date"].dt.month <= mes_fin) & (base["date"].dt.year >= anio_inicio)]

    # 1. Sumamos cada mes por sector
    mensual = base.groupby(["sector_economico_2", "date"])[medida].sum().reset_index()
    mensual["anio"] = mensual["date"].dt.year

    # 2. Promediamos los meses de cada año
    promedios = mensual.pivot_table(index="sector_economico_2", columns="anio", values=medida, aggfunc="mean")
    promedios.columns.name = None

    return promedios


# =============================================================================
# 5. Resumen del cambio anual (tarjetas)
# =============================================================================
def resumen_cambio_anual(base_, fecha, nombres_sec, nombres_ent, medida="ta"):
    """
    Cambio anual (último mes vs mismo mes del año anterior) del empleo total, por sector y por entidad.

    Sirve para las tres páginas: en el panorama recibe toda la base; en el detalle
    por sector, la base de un sector; en el análisis por entidad, la de una entidad.
    """
    fecha_anterior = mismo_mes_anio_anterior(fecha)

    # 1. Empleo total y su cambio
    total = total_por_mes(base_, medida)
    total = total.reindex([fecha_anterior, fecha], fill_value=0)
    cambio = total[fecha] - total[fecha_anterior]

    # 2. Cambio por sector, sin los registros sin sector
    sectores = comparar_meses(base_, "sector_economico_2", fecha, medida)
    sectores = sectores.drop(index=cfg.SIN_SECTOR, errors="ignore")
    sectores["nombre"] = sectores.index.map(nombres_sec)

    # 3. Cambio por entidad, sin los registros sin entidad
    entidades = comparar_meses(base_, "cve_entidad", fecha, medida)
    entidades = entidades.drop(index=cfg.SIN_ENTIDAD, errors="ignore")
    entidades["nombre"] = entidades.index.map(nombres_ent)

    resumen = {
        "fecha": fecha,
        "fecha_anterior": fecha_anterior,
        "total": total[fecha],
        "cambio": cambio,
        "cambio_pct": cambio / total[fecha_anterior] * 100,
        "sectores": sectores,       # ordenados de la mayor pérdida a la mayor creación
        "entidades": entidades,     # igual
    }

    return resumen


# =============================================================================
# 6. Panorama
# =============================================================================
def sectores_con_mas_empleo(base, fecha, n, anio_inicio, medida="ta"):
    """Los n sectores con más empleo: promedio ene–M de cada año, ordenados por el último año."""
    promedios = promedio_periodo_por_anio(base, fecha.month, anio_inicio, medida)
    promedios = promedios.drop(index=cfg.SIN_SECTOR, errors="ignore")

    top = promedios.sort_values(fecha.year, ascending=False).head(n)

    return top


def extremos(tabla, n):
    """Los n de mayor creación (de mayor a menor) y los n de mayor pérdida (de mayor a menor pérdida)."""
    creacion = tabla.tail(n).iloc[::-1]
    perdida = tabla.head(n)

    seleccion = pd.concat([creacion, perdida])

    return seleccion


# =============================================================================
# 7. Detalle por sector
# =============================================================================
def resumen_sector(base, codigo, fecha, nombres_sec, nombres_ent, claves_entidades):
    """
    Tarjetas, serie mensual y cambio por entidad de un sector.
    claves_entidades: las 32 claves, para que todas las entidades salgan en el mapa aunque no tengan empleo.
    """
    base_sector = base[base["sector_economico_2"] == codigo]
    resumen = resumen_cambio_anual(base_sector, fecha, nombres_sec, nombres_ent)

    # 1. Participación del sector en el empleo nacional
    total_nacional = total_por_mes(base)[fecha]
    resumen["participacion"] = resumen["total"] / total_nacional * 100

    # 2. Las 32 entidades (las que no tienen empleo en el sector, con cero)
    entidades = resumen["entidades"].reindex(claves_entidades)
    entidades[["anterior", "actual", "variacion_abs"]] = entidades[["anterior", "actual", "variacion_abs"]].fillna(0)
    entidades["nombre"] = entidades.index.map(nombres_ent)
    resumen["entidades"] = entidades.sort_values("variacion_abs")
    resumen["entidades_con_perdida"] = int((entidades["variacion_abs"] < 0).sum())

    # 3. Serie mensual del sector
    resumen["serie"] = total_por_mes(base_sector)

    return resumen


# =============================================================================
# 8. Vista regional
# =============================================================================
def lugar_por_crecimiento(entidades):
    """Lugar de cada entidad por variación % (1 = la que más crece)."""
    lugar = entidades["variacion_pct"].rank(ascending=False, method="min").astype(int)
    return lugar


def composicion_entidad(base, cve, fecha, nombres_sec, sectores_nacional, total_nacional):
    """
    Sectores de una entidad: empleo, variación y peso en la entidad y en el país.
    sectores_nacional: tabla de sectores del resumen nacional (columna "actual").
    """
    base_entidad = base[base["cve_entidad"] == cve]
    tabla = comparar_meses(base_entidad, "sector_economico_2", fecha)
    tabla = tabla.drop(index=cfg.SIN_SECTOR, errors="ignore")

    # 1. Solo sectores con empleo, del más grande al más chico
    tabla = tabla[tabla["actual"] > 0].sort_values("actual", ascending=False)
    tabla["nombre"] = tabla.index.map(nombres_sec)

    # 2. Pesos
    #    peso_entidad:         del empleo de la entidad, cuánto es de este sector
    #    peso_nacional:        del empleo del país, cuánto es de este sector (para la especialización)
    #    peso_sector_nacional: del empleo del sector en el país, cuánto está en esta entidad
    tabla["actual_nacional"] = sectores_nacional["actual"].reindex(tabla.index).fillna(0)
    tabla["peso_entidad"] = tabla["actual"] / tabla["actual"].sum() * 100
    tabla["peso_nacional"] = tabla["actual_nacional"] / total_nacional * 100
    tabla["peso_sector_nacional"] = tabla["actual"] / tabla["actual_nacional"] * 100

    return tabla


def especializacion(composicion):
    """
    División y sector que distinguen a la entidad.
    - División: la que más puntos pesa por encima de su peso nacional.
    - Sector: el de mayor peso entre los que pesan al menos 1.5 veces más que en el país
      y tienen al menos 1% del empleo estatal.
    """
    tabla = composicion.copy()

    # 1. División
    tabla["division"] = [division_de(codigo) for codigo in tabla.index]
    divisiones = tabla.groupby("division")[["peso_entidad", "peso_nacional"]].sum()
    diferencia = divisiones["peso_entidad"] - divisiones["peso_nacional"]
    division = diferencia.idxmax()

    # 2. Sector
    candidatos = tabla[(tabla["peso_entidad"] >= 1) & (tabla["peso_entidad"] >= 1.5 * tabla["peso_nacional"])]
    if len(candidatos) == 0:
        diferencia_sector = tabla["peso_entidad"] - tabla["peso_nacional"]
        candidatos = tabla.loc[[diferencia_sector.idxmax()]]
    sector = candidatos["peso_entidad"].idxmax()

    resultado = {
        "division": cfg.DIVISIONES[division],
        "division_peso": divisiones.loc[division, "peso_entidad"],
        "division_peso_nacional": divisiones.loc[division, "peso_nacional"],
        "sector": tabla.loc[sector, "nombre"],
        "sector_peso": tabla.loc[sector, "peso_entidad"],
        "sector_peso_nacional": tabla.loc[sector, "peso_nacional"],
    }

    return resultado


def piezas_arbol(composicion, n):
    """Los n sectores más grandes y uno más que junta al resto ("Otros N sectores"), para el mapa de árbol."""
    columnas = ["nombre", "actual", "anterior", "actual_nacional", "variacion_pct", "peso_entidad", "peso_sector_nacional"]
    grandes = composicion.head(n)[columnas].copy()
    resto = composicion.iloc[n:]

    if len(resto) > 0:
        actual = resto["actual"].sum()
        anterior = resto["anterior"].sum()
        actual_nacional = resto["actual_nacional"].sum()
        otros = pd.DataFrame([{
            "nombre": f"Otros {len(resto)} sectores",
            "actual": actual,
            "anterior": anterior,
            "actual_nacional": actual_nacional,
            "variacion_pct": (actual / anterior - 1) * 100 if anterior > 0 else float("nan"),
            "peso_entidad": resto["peso_entidad"].sum(),
            "peso_sector_nacional": actual / actual_nacional * 100,
        }])
        grandes = pd.concat([grandes, otros], ignore_index=True)

    return grandes


# =============================================================================
# 9. Tabla dinámica (mensual)
# =============================================================================
# Nombre de la columna de la base para cada dimensión que se puede elegir
COLUMNA_DIMENSION = {"ent": "Entidad", "sec": "Sector", "div": "División", "fecha": "Mes"}
COLUMNA_TIPO = {"ta": "ta", "per": "per", "eve": "eve"}
NOMBRE_TIPO = {"per": "Permanentes", "eve": "Eventuales", "ta": "Total"}


def preparar_base_dinamica(base_, nombres_sec, nombres_ent):
    """Base con nombres en lugar de claves, fecha y tipos de puesto. Sin registros sin sector o sin entidad."""
    base = base_.copy()
    base = base[(base["sector_economico_2"] != cfg.SIN_SECTOR) & (base["cve_entidad"] != cfg.SIN_ENTIDAD)]

    # 1. Nombres (la división se calcula una vez por sector, no por renglón)
    divisiones = {}
    for codigo in base["sector_economico_2"].unique():
        divisiones[codigo] = cfg.DIVISIONES_CORTAS[division_de(codigo)]
    base["Entidad"] = base["cve_entidad"].map(nombres_ent)
    base["Sector"] = base["sector_economico_2"].map(nombres_sec)
    base["División"] = base["sector_economico_2"].map(divisiones)

    # 2. Tipos de puesto
    base["per"] = base["tpu"] + base["tpc"]
    base["eve"] = base["teu"] + base["tec"]

    base = base.rename(columns={"date": "Mes"})
    base = base[["Mes", "Entidad", "Sector", "División", "per", "eve", "ta", "masa_sal_ta"]]

    return base


def tabla_por_mes(base, fila, columna, valor, tipo, calculo, nivel_total):
    """
    Una fila por cada combinación (fila, columna) y una columna por mes, con el cálculo ya hecho.
    nivel_total: dimensión sobre la que se suma para la participación %.
    """
    # 1. Sumas por grupo y mes
    sumas = base.groupby([fila, columna, "Mes"])[["per", "eve", "ta", "masa_sal_ta"]].sum()

    # 2. Medida: puestos del tipo elegido o salario diario promedio
    if valor == "salario":
        medida = sumas["masa_sal_ta"] / sumas["ta"]
    else:
        medida = sumas[COLUMNA_TIPO[tipo]]
    tabla = medida.unstack("Mes")

    # Todos los meses, aunque a un grupo le falte alguno: así, 12 columnas atrás es el mismo mes del año anterior
    meses = pd.date_range(base["Mes"].min(), base["Mes"].max(), freq="MS")
    tabla = tabla.reindex(columns=meses)

    # 3. Cálculo
    anterior = tabla.shift(12, axis=1)
    if calculo == "vabs":
        tabla = tabla - anterior
    if calculo == "vpct":
        tabla = (tabla / anterior - 1) * 100
    if calculo == "part":
        total = tabla.groupby(level=nivel_total).transform("sum")
        tabla = tabla / total * 100

    # Sin puestos el año anterior no hay variación
    tabla = tabla.replace([float("inf"), float("-inf")], float("nan"))

    return tabla


def ordenar_filas(tabla_, orden):
    """'valor': de mayor a menor según la última columna; 'nombre': alfabético (sin tomar en cuenta acentos)."""
    tabla = tabla_.copy()
    if orden == "nombre":
        claves = tabla.index.map(quitar_acentos)
        tabla = tabla.iloc[claves.argsort()]
    else:
        tabla = tabla.sort_values(tabla.columns[-1], ascending=False, na_position="last")

    return tabla


def quitar_acentos(texto):
    """'México' -> 'mexico' (para ordenar alfabéticamente)."""
    import unicodedata
    sin_acentos = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode("ascii").lower()
    return sin_acentos


def tabla_dinamica(base_, filas, columnas, valor, tipo, calculo, mes, desde, hasta, entidad, division, sector, orden):
    """
    Tabla dinámica mensual.
        filas:    "ent", "sec", "div" o "fecha"
        columnas: "no", "fecha", "div" o "tipo"
        valor:    "puestos" o "salario"
        tipo:     "ta", "per" o "eve"
        calculo:  "nivel", "vabs", "vpct" o "part" (las variaciones son contra el mismo mes del año anterior)
        mes:      el mes que se muestra si los meses no van en filas ni en columnas
        desde, hasta: periodo que se muestra si los meses van en filas o en columnas
    Regresa un DataFrame: una fila por categoría (más el total) y una columna por categoría de columnas.
    """
    base = base_.copy()

    # 1. Filtros
    if entidad != "Todas":
        base = base[base["Entidad"] == entidad]
    if division != "Todas":
        base = base[base["División"] == division]
    if sector != "Todos":
        base = base[base["Sector"] == sector]
    # Dimensiones de una sola categoría, para totales (una para filas y otra para columnas)
    base["Total filas"] = "Total"
    base["Total columnas"] = "Total"

    # 2. Meses que se muestran
    if filas == "fecha" or columnas == "fecha":
        meses = list(pd.date_range(desde, hasta, freq="MS"))
    else:
        meses = [mes]

    # 3. Dimensiones de la tabla
    dim_fila = "Total filas"
    if filas != "fecha":
        dim_fila = COLUMNA_DIMENSION[filas]
    dim_col = "Total columnas"
    if columnas == "div":
        dim_col = "División"
    # Participación: con meses en filas, dentro de cada mes; si no, dentro de cada columna
    nivel_total = dim_col
    if filas == "fecha":
        nivel_total = dim_fila

    # 4. Tipos de puesto que se calculan (en columnas: los tres)
    tipos = [tipo]
    if columnas == "tipo":
        tipos = ["per", "eve", "ta"]

    # 5. Meses en filas: se calcula con meses en columnas y se voltea
    if filas == "fecha":
        resultado = tabla_meses_en_filas(base, dim_col, columnas, valor, tipos, calculo, nivel_total, meses)
        resultado.index = [nombre_mes(fecha) for fecha in resultado.index]
        resultado.index.name = "Mes"
        return resultado

    # 6. Cuerpo y renglón de total
    cuerpo = armar_columnas(base, dim_fila, dim_col, columnas, valor, tipos, calculo, nivel_total, mes, meses)
    cuerpo = cuerpo.dropna(how="all")
    cuerpo = ordenar_filas(cuerpo, orden)

    total = armar_columnas(base, "Total filas", dim_col, columnas, valor, tipos, calculo, dim_col, mes, meses)
    total = total.reindex(columns=cuerpo.columns)

    resultado = pd.concat([cuerpo, total])
    resultado.index.name = COLUMNA_DIMENSION[filas]

    return resultado


def armar_columnas(base, dim_fila, dim_col, columnas, valor, tipos, calculo, nivel_total, mes, meses):
    """Acomoda la tabla según lo que va en columnas: nada, meses, divisiones o tipos de puesto."""
    tabla = pd.DataFrame()

    if columnas == "fecha":
        por_mes = tabla_por_mes(base, dim_fila, dim_col, valor, tipos[0], calculo, nivel_total)
        tabla = por_mes[meses].droplevel(dim_col)
        tabla.columns = [nombre_mes_corto(fecha) for fecha in meses]

    if columnas == "div":
        por_mes = tabla_por_mes(base, dim_fila, dim_col, valor, tipos[0], calculo, nivel_total)
        tabla = por_mes[mes].unstack(dim_col)
        # Divisiones en su orden (no alfabético) y columna de total
        orden_div = [nombre for nombre in cfg.DIVISIONES_CORTAS.values() if nombre in tabla.columns]
        tabla = tabla[orden_div]
        total_col = tabla_por_mes(base, dim_fila, "Total columnas", valor, tipos[0], calculo, "Total columnas")
        tabla["Total"] = total_col[mes].droplevel("Total columnas")

    if columnas == "tipo":
        for t in tipos:
            por_mes = tabla_por_mes(base, dim_fila, dim_col, valor, t, calculo, nivel_total)
            tabla[NOMBRE_TIPO[t]] = por_mes[mes].droplevel(dim_col)

    if columnas == "no":
        por_mes = tabla_por_mes(base, dim_fila, dim_col, valor, tipos[0], calculo, nivel_total)
        tabla = por_mes[[mes]].droplevel(dim_col)
        tabla.columns = ["Valor"]

    return tabla


def tabla_meses_en_filas(base, dim_col, columnas, valor, tipos, calculo, nivel_total, meses):
    """Meses en filas: una fila por mes y una columna por división, tipo de puesto o una sola."""
    tabla = pd.DataFrame(index=meses)

    if columnas == "tipo":
        for t in tipos:
            por_mes = tabla_por_mes(base, "Total filas", dim_col, valor, t, calculo, nivel_total)
            tabla[NOMBRE_TIPO[t]] = por_mes[meses].iloc[0].values

    if columnas == "div":
        por_mes = tabla_por_mes(base, "Total filas", dim_col, valor, tipos[0], calculo, nivel_total)
        tabla = por_mes[meses].droplevel("Total filas").T
        orden_div = [nombre for nombre in cfg.DIVISIONES_CORTAS.values() if nombre in tabla.columns]
        tabla = tabla[orden_div]
        total_col = tabla_por_mes(base, "Total filas", "Total columnas", valor, tipos[0], calculo, "Total columnas")
        tabla["Total"] = total_col[meses].iloc[0].values

    if columnas == "no":
        por_mes = tabla_por_mes(base, "Total filas", dim_col, valor, tipos[0], calculo, nivel_total)
        tabla["Valor"] = por_mes[meses].iloc[0].values

    tabla.columns.name = None

    return tabla
