"""
Orquestador del tablero de empleo formal: corre todo en orden.

    python ejecutar.py                 Revisa, actualiza la base si hay un mes nuevo, revisa cifras y abre el tablero
    python ejecutar.py --forzar        Vuelve a generar la base aunque no haya mes nuevo
    python ejecutar.py --sin-tablero   Hace todo menos abrir el tablero (útil para actualizar y revisar)
    python ejecutar.py --dagster       Abre el orquestador de Dagster (diagrama de flujo e historial)

Pasos:
    1. Revisar requisitos: paquetes instalados y rutas de config.py
    2. Actualizar la base: solo si falta o si hay un archivo del IMSS más reciente que la base
    3. Revisar cifras: imprime las cifras del Panorama para compararlas con el IMSS
    4. Abrir el tablero: streamlit run app.py
"""
import argparse
import importlib.util
import os
import subprocess
import sys

# Las rutas de config.py son relativas a esta carpeta: trabajamos desde aquí
# aunque el orquestador se llame desde otra carpeta
CARPETA_PROYECTO = os.path.dirname(os.path.abspath(__file__))
os.chdir(CARPETA_PROYECTO)
sys.path.insert(0, CARPETA_PROYECTO)

# Los módulos del proyecto (config, gen_base_tablero…) se importan dentro de cada función
# y no aquí arriba: así, si falta un paquete, el paso 1 lo dice con un mensaje claro
# en lugar de un error de importación.
PAQUETES = ["streamlit", "plotly", "pandas", "pyarrow", "polars", "openpyxl"]
PAQUETES_DAGSTER = ["dagster", "dagster_webserver"]


def titulo(numero, texto):
    print(f"\n{'=' * 70}\nPaso {numero} de 4: {texto}\n{'=' * 70}")


# =============================================================================
# Paso 1. Requisitos
# =============================================================================
def revisar_requisitos(con_dagster=False):
    """Revisa paquetes y rutas. Si algo falta, lo dice y se detiene."""
    import config as cfg

    problemas = []

    # 1. Paquetes
    for paquete in PAQUETES:
        if importlib.util.find_spec(paquete) is None:
            problemas.append(f"Falta el paquete '{paquete}'. Corre: pip install -r requirements.txt")
    if con_dagster:
        for paquete in PAQUETES_DAGSTER:
            if importlib.util.find_spec(paquete) is None:
                problemas.append(f"Falta el paquete '{paquete}'. Corre: pip install -r requirements-dagster.txt")

    # 2. Rutas de los datos (se ajustan en config.py)
    if not os.path.isdir(cfg.CARPETA_PARQUET):
        problemas.append(f"No existe la carpeta de archivos del IMSS: {cfg.CARPETA_PARQUET} (CARPETA_PARQUET en config.py)")
    if not os.path.isfile(cfg.RUTA_DICCIONARIO):
        problemas.append(f"No existe el diccionario del IMSS: {cfg.RUTA_DICCIONARIO} (RUTA_DICCIONARIO en config.py)")

    if len(problemas) > 0:
        print("No se puede continuar:")
        for problema in problemas:
            print(f"  - {problema}")
        sys.exit(1)

    print("Paquetes y rutas en orden.")


# =============================================================================
# Paso 2. Base
# =============================================================================
def actualizar_base(forzar):
    """Genera la base si falta, si hay un mes nuevo o si se pide con --forzar."""
    from gen_base_tablero import generar_base, ultimo_mes_archivos, ultimo_mes_base
    import config as cfg

    mes_archivos = ultimo_mes_archivos(cfg.CARPETA_PARQUET)
    mes_base = ultimo_mes_base(cfg.RUTA_BASE)
    print(f"Último archivo del IMSS: {mes_archivos} | último mes en la base: {mes_base}")

    if forzar:
        print("Se pidió --forzar: se vuelve a generar la base.\n")
        generar_base()
    elif mes_base is None:
        print("La base no existe: se genera por primera vez (tarda unos minutos).\n")
        generar_base()
    elif mes_archivos > mes_base:
        print(f"Hay un mes nuevo ({mes_archivos}): se actualiza la base.\n")
        generar_base()
    else:
        print("La base está al día; no hace falta generarla.")


# =============================================================================
# Pasos 3 y 4. Cifras y tablero
# =============================================================================
def revisar():
    from revisar_metricas import revisar_cifras
    revisar_cifras()


def abrir_tablero():
    """Abre el tablero en el navegador. Se cierra con Ctrl + C."""
    print("Abriendo el tablero (Ctrl + C para cerrarlo)…")
    subprocess.run([sys.executable, "-m", "streamlit", "run", "app.py"])


def abrir_dagster():
    """
    Abre Dagster en el navegador (http://localhost:3000). Se cierra con Ctrl + C.
    El historial de ejecuciones se guarda en la carpeta .dagster/ del proyecto.
    """
    # 1. Carpeta del historial, con su archivo de configuración (sin enviar estadísticas de uso a Dagster)
    carpeta_historial = os.path.join(CARPETA_PROYECTO, ".dagster")
    os.makedirs(carpeta_historial, exist_ok=True)
    configuracion = os.path.join(carpeta_historial, "dagster.yaml")
    if not os.path.isfile(configuracion):
        with open(configuracion, "w", encoding="utf-8") as archivo:
            archivo.write("telemetry:\n  enabled: false\n")

    # 2. Variables para Dagster: dónde guardar el historial y sin el aviso de que
    #    "dagster dev" será reemplazado por "dg dev" (sigue funcionando igual)
    entorno = dict(os.environ)
    entorno["DAGSTER_HOME"] = carpeta_historial
    entorno["PYTHONWARNINGS"] = "ignore:Function `dev_command` is superseded"

    print("Abriendo Dagster en http://localhost:3000 (Ctrl + C para cerrarlo)…")
    subprocess.run([sys.executable, "-m", "dagster", "dev", "-f", "orquestador.py"], env=entorno)


# =============================================================================
# Ejecución
# =============================================================================
def main():
    parser = argparse.ArgumentParser(description="Orquestador del tablero de empleo formal")
    parser.add_argument("--forzar", action="store_true", help="vuelve a generar la base aunque no haya mes nuevo")
    parser.add_argument("--sin-tablero", action="store_true", help="no abre el tablero al terminar")
    parser.add_argument("--dagster", action="store_true", help="abre el orquestador de Dagster en lugar de correr aquí")
    opciones = parser.parse_args()

    # Con --dagster, los pasos se corren y se ven desde Dagster
    if opciones.dagster:
        revisar_requisitos(con_dagster=True)
        abrir_dagster()
        return

    titulo(1, "revisar requisitos")
    revisar_requisitos()

    titulo(2, "actualizar la base")
    actualizar_base(opciones.forzar)

    titulo(3, "revisar cifras (compáralas con el reporte del IMSS)")
    revisar()

    if opciones.sin_tablero:
        print("\nListo. No se abrió el tablero (--sin-tablero).")
    else:
        titulo(4, "abrir el tablero")
        abrir_tablero()


if __name__ == "__main__":
    main()
