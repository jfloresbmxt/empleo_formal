"""
Piezas de pantalla que se repiten en las tres páginas: encabezado, tarjetas,
selector de sector y notas.
"""
import pandas as pd
import streamlit as st

import config as cfg
import formato as f
import metricas as m

ESTILOS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Noto+Sans:wght@400;500;600;700&display=swap');

/* Letra del diseño en todo el tablero */
html, body, [class*="st-"], .stMarkdown, button, input {{ font-family: 'Noto Sans', system-ui, sans-serif; }}

/* Sin la barra superior de Streamlit: la banda guinda hace de encabezado */
header[data-testid="stHeader"] {{ display: none; }}
/* El bloque que trae estos estilos no debe ocupar espacio */
[data-testid="stElementContainer"]:has(style) {{ display: none; }}
.block-container {{ padding: 0 40px 40px 40px; max-width: 100%; }}

/* Banda guinda con el título y el menú: st.container(key="banda") */
.st-key-banda {{ background: {cfg.GUINDA}; margin: 0 -40px 4px -40px; padding: 18px 40px;
                 width: auto !important; max-width: none !important; align-self: stretch; justify-content: space-between; }}
.banda-chico {{ font-size: 12px; letter-spacing: .08em; text-transform: uppercase; color: #E6D3B3; }}
.banda-titulo {{ font-size: 24px; font-weight: 700; color: #FFFFFF; line-height: 1.3; }}
.st-key-banda a[data-testid="stPageLink-NavLink"] {{ padding: 8px 16px; border-radius: 6px; background: transparent; }}
.st-key-banda a[data-testid="stPageLink-NavLink"]:hover {{ background: rgba(255, 255, 255, .12); }}
.st-key-banda a[data-testid="stPageLink-NavLink"] p, .st-key-banda a[data-testid="stPageLink-NavLink"] span {{
    color: #FFFFFF; font-size: 14px; font-weight: 500; }}
.st-key-menu_activa a[data-testid="stPageLink-NavLink"] {{ background: #FFFFFF; }}
.st-key-menu_activa a[data-testid="stPageLink-NavLink"]:hover {{ background: #FFFFFF; }}
.st-key-menu_activa a[data-testid="stPageLink-NavLink"] p, .st-key-menu_activa a[data-testid="stPageLink-NavLink"] span {{
    color: {cfg.GUINDA}; font-weight: 600; }}

/* Paneles blancos: cualquier st.container(key="panel_...") */
[class*="st-key-panel"] {{ background: #FFFFFF; border: 1px solid {cfg.GRIS_LINEA}; border-radius: 10px; padding: 20px 22px; }}

/* Barras de filtros: cualquier st.container(key="barra_...") */
[class*="st-key-barra"] {{ background: #FFFFFF; border: 1px solid {cfg.GRIS_LINEA}; border-radius: 10px; padding: 10px 18px; }}
[class*="st-key-barra"] [data-testid="stRadio"] label p {{ font-size: 14px; }}
.barra-titulo {{ font-size: 14px; font-weight: 700; color: {cfg.NEGRO}; }}
.barra-ayuda {{ font-size: 12px; color: {cfg.GRIS_TEXTO}; }}

/* Títulos de sección */
.seccion-titulo {{ font-size: 17px; font-weight: 700; color: {cfg.NEGRO}; margin: 0; }}
.seccion-sub {{ font-size: 12px; color: {cfg.GRIS_TEXTO}; margin-top: 2px; }}

/* Tarjetas */
.tarjeta {{ background: #FFFFFF; border: 1px solid {cfg.GRIS_LINEA}; border-radius: 10px;
            padding: 18px 20px; min-height: 225px; display: flex; flex-direction: column; gap: 12px; }}
.t-titulo {{ font-size: 13px; color: {cfg.GRIS_TEXTO}; }}
.t-grande {{ font-size: 30px; font-weight: 700; color: {cfg.NEGRO}; line-height: 1.15; }}
.t-etiqueta {{ font-size: 12px; font-weight: 600; color: #3D393B; }}
.t-nombre {{ font-size: 15px; font-weight: 700; color: {cfg.NEGRO}; line-height: 1.3; }}
.t-chico {{ font-size: 12px; color: {cfg.GRIS_TEXTO}; }}
.t-bloque {{ display: flex; flex-direction: column; gap: 2px; }}
.sube {{ color: {cfg.AZUL}; }}
.baja {{ color: {cfg.GUINDA_OSCURO}; }}
.nota {{ font-size: 12px; color: {cfg.GRIS_TEXTO}; line-height: 1.45; }}
</style>
"""

# Páginas del menú: (archivo, nombre). Deben ser las mismas que en app.py
PAGINAS = [
    ("paginas/panorama.py", "Panorama"),
    ("paginas/sector.py", "Detalle por sector"),
    ("paginas/regional.py", "Vista regional"),
    ("paginas/tabla.py", "Tabla dinámica"),
]


def aplicar_estilos():
    st.markdown(ESTILOS, unsafe_allow_html=True)


def encabezado(fecha, pagina_activa, con_fecha=True):
    """
    Banda guinda con el título y el menú, y la fecha del último dato debajo.
    El menú usa st.page_link: cambia de página sin recargar el navegador.
    """
    with st.container(key="banda", horizontal=True, vertical_alignment="center", gap="medium"):
        # 1. Título
        st.markdown(
            '<div class="banda-chico">Nafin · Bancomext · Dirección de Estudios Económicos</div>'
            '<div class="banda-titulo">Empleo formal en México</div>',
            unsafe_allow_html=True,
        )

        # 2. Menú: la página activa va en blanco (contenedor "menu_activa")
        with st.container(key="menu", horizontal=True, width="content", gap="small"):
            for archivo, nombre in PAGINAS:
                if nombre == pagina_activa:
                    clave = "menu_activa"
                else:
                    clave = f"menu_{archivo.split('/')[-1][:-3]}"
                with st.container(key=clave, width="content"):
                    st.page_link(archivo, label=nombre)

    if con_fecha:
        st.markdown(f'<div class="nota">Puestos de trabajo afiliados al IMSS · último dato: {m.nombre_mes(fecha)}</div>',
                    unsafe_allow_html=True)


def titulo_seccion(titulo, subtitulo=""):
    """Título de 17 px y subtítulo gris, como en el diseño."""
    html = f'<div class="seccion-titulo">{titulo}</div>'
    if subtitulo != "":
        html = html + f'<div class="seccion-sub">{subtitulo}</div>'
    st.markdown(html, unsafe_allow_html=True)


def clase_color(valor):
    if valor < 0:
        return "baja"
    return "sube"


def tarjeta_valor(titulo, valor, detalle, etiqueta, texto, color_etiqueta=""):
    """Tarjeta con una cifra grande y un dato abajo (Empleo formal, Cambio anual)."""
    html = f"""
    <div class="tarjeta">
      <div class="t-titulo">{titulo}</div>
      <div class="t-bloque">
        <div class="t-grande">{valor}</div>
        <div class="t-chico">{detalle}</div>
      </div>
      <div class="t-bloque">
        <div class="t-etiqueta {color_etiqueta}">{etiqueta}</div>
        <div class="t-chico">{texto}</div>
      </div>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)


def tarjeta_extremos(titulo, nombre_sube, texto_sube, nombre_baja, texto_baja):
    """Tarjeta con mayor creación y mayor pérdida de empleo (Sectores, Entidades)."""
    html = f"""
    <div class="tarjeta">
      <div class="t-titulo">{titulo}</div>
      <div class="t-bloque">
        <div class="t-etiqueta sube">▲ Mayor creación de empleo</div>
        <div class="t-nombre">{nombre_sube}</div>
        <div class="t-chico">{texto_sube}</div>
      </div>
      <div class="t-bloque">
        <div class="t-etiqueta baja">▼ Mayor pérdida de empleo</div>
        <div class="t-nombre">{nombre_baja}</div>
        <div class="t-chico">{texto_baja}</div>
      </div>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)


def tarjeta_especializacion(division, texto_division, sector, texto_sector):
    """Tarjeta de especialización de una entidad: la división y el sector que la distinguen."""
    html = f"""
    <div class="tarjeta">
      <div class="t-titulo">Especialización</div>
      <div class="t-bloque">
        <div class="t-etiqueta">División</div>
        <div class="t-nombre">{division}</div>
        <div class="t-chico">{texto_division}</div>
      </div>
      <div class="t-bloque">
        <div class="t-etiqueta">Sector</div>
        <div class="t-nombre">{sector}</div>
        <div class="t-chico">{texto_sector}</div>
      </div>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)


def leyenda_color(gradiente, minimo, medio, maximo, izquierda, derecha):
    """Barra de color con sus valores y lo que significa cada extremo (para mapas y mapa de árbol)."""
    html = f"""
    <div style="display: flex; flex-direction: column; gap: 4px; font-size: 12px; color: #3D393B; max-width: 360px">
      <div style="height: 10px; border-radius: 2px; background: {gradiente}"></div>
      <div style="display: flex; justify-content: space-between"><span>{minimo}</span><span>{medio}</span><span>{maximo}</span></div>
      <div style="display: flex; justify-content: space-between; color: {cfg.GRIS_TEXTO}"><span>{izquierda}</span><span>{derecha}</span></div>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)


def selector_sector(grupos, nombres_sec, clave, con_total, lugar_division, lugar_sector,
                    con_toda_division=True, sector_inicial=None):
    """
    Dos listas: división y sector. Regresa (códigos de sector, nombre).
    lugar_division y lugar_sector: columnas (st.columns) donde va cada lista.
    Si con_total=True, la primera opción es el total nacional y regresa (None, "Total nacional").
    Si con_toda_division=False, solo se pueden elegir sectores (Detalle por sector).
    sector_inicial: código del sector con el que abre la página.
    clave: texto único por página, para que Streamlit no confunda los filtros.
    """
    # 1. División (las etiquetas son lo que se ve en la lista)
    etiquetas_division = {}
    if con_total:
        etiquetas_division["total"] = "Total nacional"
    for division, nombre in cfg.DIVISIONES.items():
        etiquetas_division[division] = nombre

    opciones_division = list(etiquetas_division)
    posicion_division = 0
    if sector_inicial is not None:
        posicion_division = opciones_division.index(m.division_de(sector_inicial))
    division = lugar_division.selectbox("División", opciones_division, index=posicion_division,
                                        format_func=etiquetas_division.get, key=f"{clave}_division")

    if division == "total":
        lugar_sector.selectbox("Sector", ["Todos los sectores"], disabled=True, key=f"{clave}_sector_total")
        return None, "Total nacional"

    # 2. Sector dentro de la división
    etiquetas_sector = {}
    if con_toda_division:
        etiquetas_sector["todos"] = "Toda la división"
    for codigo in grupos[division]:
        etiquetas_sector[codigo] = nombres_sec[codigo]

    opciones_sector = list(etiquetas_sector)
    posicion_sector = 0
    if sector_inicial in opciones_sector:
        posicion_sector = opciones_sector.index(sector_inicial)
    codigo = lugar_sector.selectbox("Sector", opciones_sector, index=posicion_sector,
                                    format_func=etiquetas_sector.get, key=f"{clave}_sector_{division}")

    if codigo == "todos":
        codigos = grupos[division]
        nombre = cfg.DIVISIONES[division]
    else:
        codigos = [codigo]
        nombre = nombres_sec[codigo]

    return codigos, nombre


def nota(texto):
    st.markdown(f'<div class="nota">{texto}</div>', unsafe_allow_html=True)


# =============================================================================
# Tabla dinámica: formato y colores
# =============================================================================
def mezclar_color(color, intensidad):
    """Mezcla blanco con un color: intensidad 0 = blanco, 1 = el color."""
    rojo = int(color[1:3], 16)
    verde = int(color[3:5], 16)
    azul = int(color[5:7], 16)
    mezcla = (round(255 + (rojo - 255) * intensidad),
              round(255 + (verde - 255) * intensidad),
              round(255 + (azul - 255) * intensidad))
    texto = f"rgb{mezcla}"
    return texto


def color_celda(valor, escala, calculo):
    """Fondo de una celda: azul/guinda en variaciones, guinda tenue en participación, sin color en niveles."""
    if valor != valor or calculo == "nivel":      # valor != valor: es NaN
        return ""
    intensidad = min(1, (abs(valor) / escala) ** 0.5) * 0.55
    if calculo == "part":
        return f"background-color: {mezclar_color(cfg.GUINDA, intensidad * 0.6)}"
    if valor < 0:
        return f"background-color: {mezclar_color(cfg.GUINDA_OSCURO, intensidad)}; color: {cfg.GUINDA_OSCURO}"
    return f"background-color: {mezclar_color(cfg.AZUL, intensidad)}; color: {cfg.AZUL}"


def resaltar_totales(tabla):
    """Renglón y columna de total en negritas y con fondo gris claro."""
    estilos = pd.DataFrame("", index=tabla.index, columns=tabla.columns)
    estilo_total = f"font-weight: 700; background-color: {cfg.FONDO_TOTAL}"
    if "Total" in tabla.columns:
        estilos["Total"] = estilo_total
    renglones_total = tabla.iloc[:, 0] == "Total"
    estilos.loc[renglones_total, :] = estilo_total

    return estilos


def estilo_tabla_dinamica(tabla_, medida, calculo):
    """Convierte la tabla en un Styler: formato de cada celda, colores y totales."""
    tabla = tabla_.reset_index()
    columnas_valor = list(tabla.columns[1:])

    # 1. Escala de colores: percentil 95 del cuerpo (sin totales), para que un extremo no apague a los demás
    cuerpo = tabla.loc[tabla.iloc[:, 0] != "Total", [c for c in columnas_valor if c != "Total"]]
    valores = cuerpo.abs().stack().dropna()
    escala = 1
    if len(valores) > 0 and valores.quantile(0.95) > 0:
        escala = valores.quantile(0.95)

    # 2. Formato, colores y totales
    estilo = tabla.style.format(fmt_celda_tabla(medida, calculo), subset=columnas_valor, na_rep="n.d.")
    estilo = estilo.map(color_celda, subset=columnas_valor, escala=escala, calculo=calculo)
    estilo = estilo.apply(resaltar_totales, axis=None)

    return estilo


def fmt_celda_tabla(medida, calculo):
    """Función de formato para Styler.format, que solo recibe el valor."""
    def formatear(valor):
        return f.fmt_celda(valor, medida, calculo)

    return formatear


# =============================================================================
# Vista regional: tablas
# =============================================================================
def color_signo(valor):
    """Texto azul si crece, guinda si cae (para columnas de variación)."""
    if valor != valor:
        return ""
    if valor < 0:
        return f"color: {cfg.GUINDA_OSCURO}; font-weight: 600"
    return f"color: {cfg.AZUL}; font-weight: 600"


def resaltar_nacional(tabla):
    """El renglón "Nacional" en negritas y con fondo gris claro."""
    estilos = pd.DataFrame("", index=tabla.index, columns=tabla.columns)
    estilos.loc[tabla["Entidad"] == "Nacional", :] = f"font-weight: 700; background-color: {cfg.FONDO_TOTAL}"
    return estilos


def estilo_tabla_variaciones(tabla):
    """Tabla de variaciones por entidad: números con formato, variaciones en color y renglón nacional."""
    columnas_empleo = [columna for columna in tabla.columns if columna.startswith("Empleo")]
    formatos = {"Lugar": "{:.0f}", "Variación absoluta": f.fmt_cambio, "Variación %": f.fmt_pct}
    for columna in columnas_empleo:
        formatos[columna] = f.fmt_numero

    estilo = tabla.style.format(formatos, na_rep="")
    estilo = estilo.map(color_signo, subset=["Variación absoluta", "Variación %"])
    estilo = estilo.apply(resaltar_nacional, axis=None)

    return estilo


def estilo_tabla_sectores(tabla):
    """Tabla de sectores de una entidad: empleo, variaciones en color y pesos en %."""
    formatos = {
        "Empleo": f.fmt_numero,
        "Variación anual": f.fmt_mil,
        "Variación %": f.fmt_pct,
        "Peso en la entidad": "{:.1f}%",
        "Peso nacional": "{:.1f}%",
    }
    estilo = tabla.style.format(formatos, na_rep="n.d.")
    estilo = estilo.map(color_signo, subset=["Variación anual", "Variación %"])

    return estilo
