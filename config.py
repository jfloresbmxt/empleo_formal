"""
Configuración del tablero de empleo formal.

Aquí van las decisiones del análisis (cómo se llaman los sectores, qué sectores
se juntan, colores, textos de las notas) y las rutas. Los nombres oficiales de
sectores y entidades salen del diccionario del IMSS.
"""
import os

# =============================================================================
# Rutas
# =============================================================================
# Todas se cuentan desde la carpeta del proyecto (donde está este archivo), así el tablero
# encuentra sus datos aunque se abra desde otra carpeta o desde Streamlit Community Cloud.
CARPETA_PROYECTO = os.path.dirname(os.path.abspath(__file__))


def ruta(relativa):
    """'intermediate/base.parquet' -> ruta completa dentro de la carpeta del proyecto."""
    completa = os.path.normpath(os.path.join(CARPETA_PROYECTO, relativa))
    return completa


# Archivos mensuales del IMSS: solo los usa gen_base_tablero.py (no se suben al repositorio).
# Es la única línea que hay que ajustar al instalar el proyecto en otra computadora.
CARPETA_PARQUET = ruta("../../Data/parquet")

# Lo que usa el tablero: viene en el repositorio, para que funcione en la nube
RUTA_DICCIONARIO = ruta("data/diccionario_de_datos_1_0525.xlsx")   # diccionario oficial del IMSS
RUTA_BASE = ruta("intermediate/base_tablero_empleo.parquet")       # la genera gen_base_tablero.py
RUTA_MAPA = ruta("geo/estados.geojson")                            # contornos de las 32 entidades

# =============================================================================
# Claves especiales de la base
# =============================================================================
SIN_SECTOR = "0"       # registros sin sector (se quedan en el total nacional)
SIN_ENTIDAD = "99"     # registros sin entidad (se quedan en el total nacional)

# =============================================================================
# Sectores
# =============================================================================
# Grupos que se juntan en uno solo: bebidas (21) + tabaco (22) = SCIAN 312
SECTORES_JUNTAR = {"22": "21"}

# Nombres homologados con el SCIAN (manufacturas). El resto de los sectores usa
# el nombre del diccionario del IMSS, recortado.
NOMBRES_HOMOLOGADOS = {
    "20": "Industria alimentaria",
    "21": "Industria de las bebidas y del tabaco",
    "23": "Industria textil",
    "24": "Fabricación de prendas de vestir",
    "25": "Curtido y productos de cuero y piel",
    "26": "Industria de la madera",
    "27": "Fabricación de muebles",
    "28": "Industria del papel",
    "29": "Impresión e industrias conexas",
    "30": "Industria química",
    "31": "Derivados del petróleo y del carbón",
    "32": "Industria del plástico y del hule",
    "33": "Productos a base de minerales no metálicos",
    "34": "Industrias metálicas básicas",
    "35": "Fabricación de productos metálicos",
    "36": "Fabricación de maquinaria y equipo",
    "37": "Equipo electrónico y eléctrico",
    "38": "Fabricación de equipo de transporte",
    "39": "Otras industrias manufactureras",
}

# Divisiones del IMSS (primer dígito del sector; los grupos 20–39 son la división 3)
DIVISIONES = {
    "0": "Agricultura, ganadería, silvicultura, pesca y caza",
    "1": "Industrias extractivas",
    "3": "Industrias de la transformación",
    "4": "Industria de la construcción",
    "5": "Electricidad y agua",
    "6": "Comercio",
    "7": "Transportes y comunicaciones",
    "8": "Servicios para empresas, personas y el hogar",
    "9": "Servicios sociales y comunales",
}

# Nombres cortos de las divisiones, para columnas de tablas
DIVISIONES_CORTAS = {
    "0": "Agropecuario",
    "1": "Industrias extractivas",
    "3": "Industrias de la transformación",
    "4": "Construcción",
    "5": "Electricidad y agua",
    "6": "Comercio",
    "7": "Transportes y comunicaciones",
    "8": "Servicios para empresas y personas",
    "9": "Servicios sociales y comunales",
}

# Sectores donde el IMSS registra a las personas trabajadoras de plataformas digitales
SECTORES_PLATAFORMAS = ["71", "75"]

# =============================================================================
# Entidades
# =============================================================================
NOMBRES_CORTOS_ENTIDADES = {
    "Coahuila de Zaragoza": "Coahuila",
    "Veracruz de Ignacio de la Llave": "Veracruz",
    "Michoacán de Ocampo": "Michoacán",
    "Estado México": "Estado de México",
}

# =============================================================================
# Parámetros de las vistas
# =============================================================================
ANIO_INICIO_SERIES = 2000      # primer año del deslizador "Desde"
ANIO_INICIO_BARRAS = 2018      # primer año de "Sectores con más empleo formal"
N_SECTORES_MAS_EMPLEO = 10     # sectores en "Sectores con más empleo formal"
N_SECTORES_CAMBIO = 16         # sectores con mayor creación y con mayor pérdida
N_SECTORES_ARBOL = 14          # sectores en el mapa de árbol (el resto se junta en "Otros")
SECTOR_INICIAL = "38"          # sector con el que abre el Detalle por sector (equipo de transporte)
ENTIDAD_INICIAL = "05"         # entidad con la que abre el Análisis por entidad (Coahuila)

# Tipos de puesto
TIPOS_PUESTO = {"ta": "Total", "per": "Permanentes", "eve": "Eventuales"}

# =============================================================================
# Textos
# =============================================================================
FUENTE = "Fuente: elaborado por Nafin-Bancomext con datos del IMSS."

NOTA_TARJETAS = (
    "Las tarjetas comparan {mes} contra {mes_anterior} para {universo}; "
    "sectores y entidades se ordenan por número de empleos."
)
NOTA_TARJETAS_PLATAFORMAS = (
    " *Incluye a personas trabajadoras de plataformas digitales, que el IMSS incorpora desde julio de 2025 "
    "como eventuales urbanos."
)
NOTA_TIPOS = (
    "Permanentes: puestos permanentes urbanos y del campo; eventuales: puestos eventuales urbanos y del campo."
)
NOTA_HOMOLOGACION = (
    "Nombres de las manufacturas homologados con el SCIAN; la equivalencia con los grupos de actividad del IMSS "
    "es aproximada."
)

NOTA_PLATAFORMAS_SERIE = (
    "Desde julio de 2025 la serie incluye puestos de personas trabajadoras de plataformas digitales "
    "(registrados como eventuales urbanos, en transporte terrestre y servicios relacionados); "
    "los datos abiertos solo los identifican desde mayo de 2026."
)

NOTA_PLATAFORMAS_BARRAS = (
    "Incluye a personas trabajadoras de plataformas digitales desde julio de 2025, "
    "por lo que el aumento frente a {anio_anterior} está sobrestimado."
)

NOTA_TABLA_DINAMICA = (
    "n.d.: sin dato o sin puestos el año anterior. Salario diario promedio = masa salarial entre puestos de "
    "trabajo; solo existe para el total de puestos. No incluye registros sin sector ni sin entidad."
)

NOTA_PLATAFORMAS_TABLA = "Desde julio de 2025 incluye puestos de plataformas digitales (eventuales urbanos)."

# =============================================================================
# Estilo
# =============================================================================
GUINDA = "#691C32"             # color principal y año más reciente
GUINDA_OSCURO = "#8A1C38"      # pérdida de empleo
AZUL = "#2E6FA3"               # creación de empleo
GRIS_BARRA = "#D9CFC9"         # años anteriores
GRIS_TEXTO = "#5E5A5C"
GRIS_LINEA = "#E7E3DE"
FONDO_TOTAL = "#F7F6F3"           # renglón y columna de total
NEGRO = "#1F1D1E"

GRADIENTE_DIVERGENTE = "linear-gradient(90deg, #7A1832, #F1EFEC 50%, #2B6699)"
GRADIENTE_NIVELES = "linear-gradient(90deg, #F1EFEC, #691C32)"
GRADIENTE_ARBOL = "linear-gradient(90deg, #7A1832, #EAE6E1 50%, #2B6699)"

MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio",
         "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
