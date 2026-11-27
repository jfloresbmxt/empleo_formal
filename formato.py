"""
Formato de números para todo el tablero.

Todas las páginas usan estas funciones, para que una cifra se vea igual en
cualquier parte. Las caídas usan el signo menos tipográfico (−).
"""


def signo(valor):
    if valor < 0:
        return "−"
    return "+"


def fmt_numero(valor):
    """1234.4 -> '1,234'"""
    texto = f"{abs(valor):,.0f}"
    if valor < 0:
        texto = "−" + texto
    return texto


def fmt_cambio(valor):
    """-1234 -> '−1,234' ; 1234 -> '+1,234'"""
    texto = signo(valor) + f"{abs(valor):,.0f}"
    return texto


def fmt_mil(valor):
    """-35145 -> '−35.1 mil'. Si el cambio es menor a mil, se muestra completo: -298 -> '−298'"""
    if abs(valor) < 1000:
        texto = fmt_cambio(valor)
    else:
        texto = signo(valor) + f"{abs(valor) / 1000:,.1f} mil"
    return texto


def fmt_millones(valor):
    """22798473 -> '22.8 millones'"""
    texto = f"{valor / 1_000_000:,.1f} millones"
    return texto


def fmt_pct(valor):
    """-7.08 -> '−7.1%'. Sin dato (NaN) -> 'n.d.'"""
    if valor != valor:
        return "n.d."
    texto = signo(valor) + f"{abs(valor):.1f}%"
    return texto


def fmt_mil_pct(valor, pct):
    """(-35145, -7.08) -> '−35.1 mil (−7.1%)'. Sin variación % (NaN), solo la absoluta."""
    if pct != pct:
        return fmt_mil(valor)
    texto = f"{fmt_mil(valor)} ({fmt_pct(pct)})"
    return texto


def fmt_celda(valor, medida, calculo):
    """
    Formato de una celda de la tabla dinámica.
    medida: "puestos" o "salario"; calculo: "nivel", "vabs", "vpct" o "part".
    """
    if calculo == "vpct":
        return fmt_pct(valor)
    if calculo == "part":
        return f"{valor:.1f}%"
    if medida == "salario" and calculo == "vabs":
        return signo(valor) + f"${abs(valor):,.2f}"
    if medida == "salario":
        return f"${valor:,.2f}"
    if calculo == "vabs":
        return fmt_cambio(valor)
    return fmt_numero(valor)
