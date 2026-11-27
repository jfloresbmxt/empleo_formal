"""
Revisión rápida de los cálculos del Panorama, con la base real y sin Streamlit.

    python revisar_metricas.py      (o %run revisar_metricas.py en un notebook)
    Desde el orquestador: python ejecutar.py
"""
import pandas as pd

import config as cfg
import formato as f
import metricas as m

pd.set_option("display.width", 200)


def revisar_cifras():
    """Imprime las cifras del Panorama para compararlas con el reporte del IMSS."""
    # 1. Datos
    base = m.cargar_base(cfg.RUTA_BASE)
    nombres_sec = m.nombres_sectores(cfg.RUTA_DICCIONARIO)
    nombres_ent = m.nombres_entidades(cfg.RUTA_DICCIONARIO)
    fecha = m.ultimo_mes(base)
    print("Último mes:", m.nombre_mes(fecha), "| filas:", len(base))

    # 2. Tarjetas
    resumen = m.resumen_cambio_anual(base, fecha, nombres_sec, nombres_ent)
    print("\nTARJETAS")
    print(" Empleo formal:", f.fmt_millones(resumen["total"]), f"({f.fmt_numero(resumen['total'])})")
    print(" Cambio anual:", f.fmt_mil_pct(resumen["cambio"], resumen["cambio_pct"]), "vs", m.nombre_mes(resumen["fecha_anterior"]))
    for nombre, tabla in [("Sector", resumen["sectores"]), ("Entidad", resumen["entidades"])]:
        sube = tabla.iloc[-1]
        baja = tabla.iloc[0]
        print(f" {nombre} con mayor creación:", sube["nombre"], f.fmt_mil_pct(sube["variacion_abs"], sube["variacion_pct"]))
        print(f" {nombre} con mayor pérdida:", baja["nombre"], f.fmt_mil_pct(baja["variacion_abs"], baja["variacion_pct"]))

    # 3. Sectores con más empleo
    mas_empleo = m.sectores_con_mas_empleo(base, fecha, cfg.N_SECTORES_MAS_EMPLEO, cfg.ANIO_INICIO_BARRAS)
    mas_empleo.index = mas_empleo.index.map(nombres_sec)
    print("\nSECTORES CON MÁS EMPLEO (miles, promedio", m.nombre_periodo(fecha) + ")")
    print((mas_empleo / 1000).round(1).to_string())

    # 4. Cambio por sector
    print("\nCAMBIO POR SECTOR (16 + 16)")
    print(m.extremos(resumen["sectores"], cfg.N_SECTORES_CAMBIO)[["nombre", "variacion_abs", "variacion_pct"]].round(1).to_string())


if __name__ == "__main__":
    revisar_cifras()
