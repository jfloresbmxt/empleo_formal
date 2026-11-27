"""
Gráficas del tablero (Plotly).

Cada función recibe datos ya calculados y regresa una figura. Las páginas solo
hacen st.plotly_chart(fig). Todas usan aplicar_estilo, para que se vean igual.
"""
import plotly.graph_objects as go
from plotly.colors import sample_colorscale
from plotly.subplots import make_subplots

import config as cfg
import formato as f
import metricas as m

CONFIG_PLOTLY = {"displayModeBar": False, "locale": "es"}   # pásalo en st.plotly_chart(..., config=CONFIG_PLOTLY)


def aplicar_estilo(fig, alto):
    """Fondo blanco, cuadrícula tenue, sin leyenda y márgenes chicos."""
    fig.update_layout(
        height=alto,
        margin=dict(l=8, r=8, t=8, b=8),
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(family="Noto Sans, system-ui, sans-serif", size=12, color=cfg.NEGRO),
        showlegend=False,
        hoverlabel=dict(bgcolor="#FFFFFF", bordercolor=cfg.GRIS_LINEA, font_color=cfg.NEGRO),
        separators=".,",
    )
    fig.update_xaxes(showgrid=False, linecolor="#B9B3AE", ticks="outside", tickcolor="#B9B3AE", fixedrange=True)
    fig.update_yaxes(gridcolor="#EFECE8", zeroline=False, fixedrange=True)

    return fig


def grafica_evolucion(serie, vista, comparacion=None, nombre="", nombre_comparacion="Nacional"):
    """
    Evolución mensual de una serie (índice = fecha).
    vista = "Niveles" (puestos, eje en miles) o "Variación anual %".
    comparacion: otra serie (por ejemplo, la nacional) que se dibuja punteada en gris, con leyenda.
    """
    fig = go.Figure()

    # 1. Línea de comparación (abajo, en gris)
    if comparacion is not None:
        textos = [f"{nombre_comparacion}: {f.fmt_pct(valor)}" for valor in comparacion]
        fig.add_trace(go.Scatter(
            x=comparacion.index, y=comparacion, mode="lines", name=nombre_comparacion,
            line=dict(color="#8C8689", width=1.5, dash="dash"),
            customdata=textos, hovertemplate="%{customdata}<extra></extra>",
        ))

    # 2. Texto del cursor: mes en español y valor
    meses = [m.nombre_mes(fecha) for fecha in serie.index]
    if vista == "Niveles":
        y = serie / 1000
        valores = [f"{f.fmt_numero(valor)} puestos" for valor in serie]
        titulo_eje = "Miles de puestos"
    else:
        y = serie
        valores = [f"{f.fmt_pct(valor)} anual" for valor in serie]
        titulo_eje = "Variación anual (%)"
    if nombre != "":
        valores = [f"{nombre}: {valor}" for valor in valores]

    # 3. Línea principal
    fig.add_trace(go.Scatter(
        x=serie.index, y=y, mode="lines", name=nombre,
        line=dict(color=cfg.GUINDA, width=2),
        customdata=list(zip(meses, valores)),
        hovertemplate="<b>%{customdata[0]}</b><br>%{customdata[1]}<extra></extra>",
    ))

    # 4. En variación anual, una línea en cero
    if vista != "Niveles":
        fig.add_hline(y=0, line=dict(color="#8C8689", width=1))

    fig = aplicar_estilo(fig, alto=340)
    fig.update_layout(hovermode="x")
    if comparacion is not None:
        fig.update_layout(showlegend=True, legend=dict(orientation="h", x=0, y=1.08, font=dict(size=12)),
                          margin=dict(l=8, r=8, t=30, b=8))
    fig.update_xaxes(tickformat="%Y", hoverformat=" ", showspikes=True, spikemode="across",
                     spikecolor="#B9B3AE", spikethickness=1, spikedash="solid")
    fig.update_yaxes(title_text=titulo_eje, tickformat=",.0f" if vista == "Niveles" else ".0f")

    return fig


def grafica_barras_anios(valores):
    """Barras por año (índice = año). El último año va en guinda y cada barra lleva su valor encima."""
    # 1. Unidad: millones si algún año pasa del millón, si no, miles
    if valores.max() >= 1_000_000:
        etiquetas = [f"{valor / 1_000_000:.2f}" for valor in valores]
    else:
        etiquetas = [f"{valor / 1000:,.0f}" for valor in valores]

    # 2. Colores: gris los años anteriores, guinda el último
    colores = [cfg.GRIS_BARRA] * (len(valores) - 1) + [cfg.GUINDA]

    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=[str(anio) for anio in valores.index], y=valores,
        marker=dict(color=colores, cornerradius=4),
        text=etiquetas, textposition="outside", cliponaxis=False,
        textfont=dict(size=11, color=cfg.NEGRO),
        customdata=[f.fmt_numero(valor) for valor in valores],
        hovertemplate="%{x}: %{customdata} puestos<extra></extra>",
    ))

    fig = aplicar_estilo(fig, alto=220)
    fig.update_layout(margin=dict(l=4, r=4, t=22, b=4), bargap=0.25)
    fig.update_xaxes(type="category")
    fig.update_yaxes(visible=False, range=[0, valores.max() * 1.15])

    return fig


def recortar(texto, largo):
    """Recorta un nombre largo: 'Compraventa en tiendas de autoservicio y...' """
    if len(texto) <= largo:
        return texto
    recortado = texto[:largo].rsplit(" ", 1)[0] + "…"
    return recortado


def grafica_cambio(tabla):
    """
    Barras horizontales del cambio anual: azul si se crea empleo, guinda si se pierde.
    tabla: columnas nombre, variacion_abs, variacion_pct; se dibuja en el orden que trae (la primera fila arriba).
    """
    # 1. Colores y textos
    colores = [cfg.AZUL if valor >= 0 else cfg.GUINDA_OSCURO for valor in tabla["variacion_abs"]]
    etiquetas = [f.fmt_mil(valor) for valor in tabla["variacion_abs"]]
    detalle = [f.fmt_mil_pct(valor, pct) for valor, pct in zip(tabla["variacion_abs"], tabla["variacion_pct"])]
    nombres = [recortar(nombre, 55) for nombre in tabla["nombre"]]      # el nombre completo sale en el cursor

    fig = go.Figure()
    fig.add_trace(go.Bar(
        y=nombres, x=tabla["variacion_abs"], orientation="h",
        marker=dict(color=colores, cornerradius=3),
        text=etiquetas, textposition="outside", cliponaxis=False,
        textfont=dict(size=11, color=cfg.NEGRO),
        customdata=list(zip(tabla["nombre"], detalle)),
        hovertemplate="<b>%{customdata[0]}</b><br>%{customdata[1]}<extra></extra>",
    ))

    # 2. Alto según el número de barras (22 px por barra)
    alto = 22 * len(tabla) + 40
    fig = aplicar_estilo(fig, alto=alto)
    fig.update_layout(bargap=0.3, margin=dict(l=8, r=56, t=8, b=8))
    fig.update_yaxes(autorange="reversed", gridcolor="rgba(0,0,0,0)", ticksuffix="  ", automargin=True,
                     tickfont=dict(color=cfg.NEGRO))
    # 3. Espacio a los lados para que quepan las etiquetas
    minimo = min(tabla["variacion_abs"].min(), 0)
    maximo = max(tabla["variacion_abs"].max(), 0)
    margen = (maximo - minimo) * 0.18
    fig.update_xaxes(visible=False, range=[minimo - margen, maximo + margen])
    fig.add_vline(x=0, line=dict(color="#8C8689", width=1))

    return fig


# =============================================================================
# Mapas y gráficas por entidad
# =============================================================================
# Escalas de color: sin dato/cero en gris claro; creación en azul; pérdida y niveles en guinda
ESCALA_DIVERGENTE = [[0, "#7A1832"], [0.5, "#F1EFEC"], [1, "#2B6699"]]
ESCALA_NIVELES = [[0, "#F1EFEC"], [1, cfg.GUINDA]]


def valor_en_escala(valor, escala):
    """
    Valor entre -1 y 1 (o 0 y 1) para colorear: raíz cuadrada del valor entre la escala, recortada.
    Con la raíz, las entidades chicas no se ven todas iguales.
    """
    if valor != valor:          # NaN
        return 0
    proporcion = min(1, (abs(valor) / escala) ** 0.5)
    if valor < 0:
        proporcion = -proporcion
    return proporcion


def contornos(geometria):
    """Lista de anillos exteriores [(longitudes, latitudes), ...] de un Polygon o MultiPolygon."""
    if geometria["type"] == "Polygon":
        poligonos = [geometria["coordinates"]]
    else:
        poligonos = geometria["coordinates"]

    anillos = []
    for poligono in poligonos:
        exterior = poligono[0]
        longitudes = [punto[0] for punto in exterior]
        latitudes = [punto[1] for punto in exterior]
        anillos.append((longitudes, latitudes))

    return anillos


def mapa_entidades(mapa, tabla, columna, modo, escala, textos):
    """
    Mapa de las 32 entidades, dibujado con sus contornos (no necesita internet).
        tabla:   una fila por entidad (índice = clave "01".."32")
        columna: la columna que se colorea
        modo:    "niv" (una escala de guinda) o "abs"/"pct" (azul creación, guinda pérdida)
        escala:  valor al que llega el color más intenso (más allá se satura)
        textos:  lista con el texto del cursor de cada entidad, en el orden de tabla
    """
    # 1. Color de cada entidad
    colores = {}
    cursor = {}
    for (clave, valor), texto in zip(tabla[columna].items(), textos):
        z = valor_en_escala(valor, escala)
        if modo == "niv":
            colores[clave] = sample_colorscale(ESCALA_NIVELES, [z])[0]
        else:
            colores[clave] = sample_colorscale(ESCALA_DIVERGENTE, [(z + 1) / 2])[0]
        cursor[clave] = texto

    # 2. Un polígono relleno por entidad (y por isla)
    fig = go.Figure()
    for estado in mapa["features"]:
        clave = estado["properties"]["cve"]
        for longitudes, latitudes in contornos(estado["geometry"]):
            fig.add_trace(go.Scatter(
                x=longitudes, y=latitudes, mode="lines", fill="toself",
                fillcolor=colores.get(clave, "#F1EFEC"), line=dict(color="#FFFFFF", width=0.8),
                hoveron="fills", text=cursor.get(clave, ""), hoverinfo="text", showlegend=False,
            ))

    # 3. Ejes ocultos; 1 grado de latitud mide ~1.09 grados de longitud a la altura de México
    fig.update_layout(height=540, margin=dict(l=0, r=0, t=0, b=0), paper_bgcolor="#FFFFFF", plot_bgcolor="#FFFFFF",
                      dragmode=False, hoverlabel=dict(bgcolor="#FFFFFF", font_color=cfg.NEGRO))
    fig.update_xaxes(visible=False, fixedrange=True)
    fig.update_yaxes(visible=False, fixedrange=True, scaleanchor="x", scaleratio=1.09)

    return fig


def grafica_barras_entidades(nombres, valores, modo, escala, etiquetas, textos):
    """
    Barras horizontales de las 32 entidades, en el orden que llegan (la primera arriba).
    modo "niv": barras guinda desde cero; "abs"/"pct": azul si sube, guinda si baja.
    Los valores se recortan a la escala, como en el mapa.
    """
    # 1. Color y largo de cada barra
    colores = []
    largos = []
    for valor in valores:
        if modo == "niv":
            colores.append(cfg.GUINDA)
        elif valor < 0:
            colores.append(cfg.GUINDA_OSCURO)
        else:
            colores.append(cfg.AZUL)
        if valor != valor:
            largos.append(0)
        else:
            largos.append(max(-escala, min(escala, valor)))

    fig = go.Figure(go.Bar(
        y=nombres, x=largos, orientation="h",
        marker=dict(color=colores, cornerradius=3),
        text=etiquetas, textposition="outside", cliponaxis=False,
        textfont=dict(size=11, color=cfg.NEGRO),
        customdata=textos, hovertemplate="%{customdata}<extra></extra>",
    ))

    fig = aplicar_estilo(fig, alto=18 * len(nombres) + 20)
    fig.update_layout(bargap=0.25, margin=dict(l=8, r=60, t=4, b=4))
    fig.update_yaxes(autorange="reversed", gridcolor="rgba(0,0,0,0)", ticksuffix="  ", automargin=True,
                     tickfont=dict(color=cfg.NEGRO, size=11))
    if modo == "niv":
        fig.update_xaxes(visible=False, range=[0, escala * 1.25])
    else:
        fig.update_xaxes(visible=False, range=[-escala * 1.35, escala * 1.35])
        fig.add_vline(x=0, line=dict(color="#8C8689", width=1))

    return fig


def grafica_variaciones_entidades(tabla, cambio_pct_nacional):
    """
    Dos columnas de barras por entidad: variación absoluta y variación %.
    En la de %, una línea punteada marca el promedio nacional. tabla ya viene ordenada (la primera arriba).
    customdata = clave de la entidad, para saber cuál se eligió con un clic.
    """
    fig = make_subplots(rows=1, cols=2, shared_yaxes=True, horizontal_spacing=0.08,
                        subplot_titles=("Variación absoluta (puestos)",
                                        f"Variación %  (línea punteada: nacional {f.fmt_pct(cambio_pct_nacional)})"))

    for numero, columna in enumerate(["variacion_abs", "variacion_pct"], start=1):
        colores = [cfg.AZUL if valor >= 0 else cfg.GUINDA_OSCURO for valor in tabla[columna]]
        if columna == "variacion_abs":
            etiquetas = [f.fmt_mil(valor) for valor in tabla[columna]]
        else:
            etiquetas = [f.fmt_pct(valor) for valor in tabla[columna]]
        textos = []
        for fila in tabla.itertuples():
            textos.append(f"<b>{fila.nombre}</b><br>{f.fmt_cambio(fila.variacion_abs)} puestos "
                          f"({f.fmt_pct(fila.variacion_pct)})<br>Clic para analizarla")
        fig.add_trace(go.Bar(
            y=tabla["nombre"], x=tabla[columna], orientation="h",
            marker=dict(color=colores, cornerradius=3),
            text=etiquetas, textposition="outside", cliponaxis=False, textfont=dict(size=11, color=cfg.NEGRO),
            customdata=list(tabla.index), hovertext=textos, hovertemplate="%{hovertext}<extra></extra>",
        ), row=1, col=numero)

        # Espacio a los lados para las etiquetas
        maximo = tabla[columna].abs().max()
        fig.update_xaxes(range=[-maximo * 1.35, maximo * 1.35], row=1, col=numero)

    fig.add_vline(x=0, line=dict(color="#8C8689", width=1), row=1, col=1)
    fig.add_vline(x=0, line=dict(color="#8C8689", width=1), row=1, col=2)
    fig.add_vline(x=cambio_pct_nacional, line=dict(color="#3D393B", width=1, dash="dash"), row=1, col=2)

    fig = aplicar_estilo(fig, alto=24 * len(tabla) + 60)
    fig.update_layout(bargap=0.3, margin=dict(l=8, r=40, t=36, b=4), clickmode="event+select")
    fig.update_annotations(font=dict(size=12, color="#3D393B"))
    fig.update_xaxes(visible=False)
    fig.update_yaxes(autorange="reversed", gridcolor="rgba(0,0,0,0)", ticksuffix="  ", automargin=True,
                     tickfont=dict(color=cfg.NEGRO, size=11))

    return fig


def color_cambio(pct):
    """Color de un sector en el mapa de árbol según su cambio anual (escala de ±10%)."""
    if pct != pct:              # NaN: sin dato
        return "#B4B2A9"
    intensidad = min(1, abs(pct) / 10)
    if pct < 0:
        inicio, fin = (234, 230, 225), (122, 24, 50)
    else:
        inicio, fin = (234, 230, 225), (43, 102, 153)
    rgb = [round(a + (b - a) * intensidad) for a, b in zip(inicio, fin)]
    color = f"rgb({rgb[0]},{rgb[1]},{rgb[2]})"
    return color


def arbol_composicion(piezas):
    """
    Mapa de árbol: el tamaño es el empleo de cada sector y el color su cambio anual.
    piezas: salida de metricas.piezas_arbol.
    """
    # 1. Color, texto de la caja y texto del cursor
    colores = []
    colores_texto = []
    textos_caja = []
    textos_cursor = []
    for fila in piezas.itertuples(index=False):
        es_otros = fila.nombre.startswith("Otros")
        colores.append("#B4B2A9" if es_otros else color_cambio(fila.variacion_pct))
        # Letra blanca sobre los colores intensos
        intenso = not es_otros and fila.variacion_pct == fila.variacion_pct and abs(fila.variacion_pct) > 5
        colores_texto.append("#FFFFFF" if intenso else cfg.NEGRO)
        cambio = "" if fila.variacion_pct != fila.variacion_pct else f" · {f.fmt_pct(fila.variacion_pct)}"
        # Nombre recortado en la caja (el completo sale con el cursor)
        textos_caja.append(f"<b>{recortar(fila.nombre, 30)}</b><br>{fila.peso_entidad:.1f}%{cambio}")
        textos_cursor.append(f"<b>{fila.nombre}</b><br>{f.fmt_numero(fila.actual)} puestos<br>"
                             f"{fila.peso_entidad:.1f}% del empleo de la entidad<br>"
                             f"{fila.peso_sector_nacional:.1f}% del empleo nacional del sector<br>cambio anual{cambio or ' n.d.'}")

    fig = go.Figure(go.Treemap(
        labels=list(piezas["nombre"]), parents=[""] * len(piezas), values=list(piezas["actual"]),
        marker=dict(colors=colores, line=dict(color="#FFFFFF", width=2)),
        text=textos_caja, texttemplate="%{text}", textfont=dict(size=12, color=colores_texto),
        customdata=textos_cursor, hovertemplate="%{customdata}<extra></extra>",
        tiling=dict(pad=2), sort=False,          # en el orden que llegan: "Otros" al final
    ))
    # Las cajas donde el texto no cabe a 10 px se quedan sin texto (el detalle sale con el cursor)
    fig.update_layout(height=420, margin=dict(l=0, r=0, t=0, b=0), paper_bgcolor="#FFFFFF",
                      hoverlabel=dict(bgcolor="#FFFFFF", font_color=cfg.NEGRO),
                      uniformtext=dict(minsize=10, mode="hide"))

    return fig
