"""
Tablero de empleo formal en México.

    streamlit run app.py

Este archivo solo arma el menú; cada página vive en la carpeta paginas/.
"""
import streamlit as st

st.set_page_config(page_title="Empleo formal en México", page_icon="📊", layout="wide")

paginas = [
    st.Page("paginas/panorama.py", title="Panorama", default=True),
    st.Page("paginas/sector.py", title="Detalle por sector", url_path="sector"),
    st.Page("paginas/regional.py", title="Vista regional", url_path="regional"),
    st.Page("paginas/tabla.py", title="Tabla dinámica", url_path="tabla"),
]

# El menú visible está en la banda guinda (componentes.encabezado); el de Streamlit se oculta
navegacion = st.navigation(paginas, position="hidden")
navegacion.run()
