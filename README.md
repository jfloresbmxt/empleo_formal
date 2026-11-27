# Empleo formal en México

Tablero en Streamlit sobre el empleo formal en México, a partir de los puestos de trabajo afiliados
al IMSS. Muestra el nivel y el cambio anual del empleo por sector y por entidad federativa.

Elaborado por la Dirección de Estudios Económicos de Nafin-Bancomext.

---

## Contenido

1. [Inicio rápido](#inicio-rápido)
2. [Páginas del tablero](#páginas-del-tablero)
3. [Estructura del repositorio](#estructura-del-repositorio)
4. [Cómo fluyen los datos](#cómo-fluyen-los-datos)
5. [Instalación](#instalación)
6. [Uso y actualización mensual](#uso-y-actualización-mensual)
7. [Datos](#datos)
8. [Criterios metodológicos](#criterios-metodológicos)
9. [Convenciones de código](#convenciones-de-código)
10. [Avance](#avance)

---

## Inicio rápido

Si es la primera vez que usas el proyecto:

**1. Consigue los archivos del IMSS**, que no vienen en el repositorio: los archivos mensuales de asegurados
(`asegurados_AAAA-MM-DD.parquet`), de enero de 2000 al último mes disponible, todos en una misma carpeta.
Solo hacen falta para actualizar la base: el repositorio ya trae la base más reciente y el diccionario,
así que el tablero se puede abrir sin ellos.

**2. Instala los paquetes** (solo la primera vez):

```bash
pip install -r requirements-dagster.txt   # o requirements.txt si no usarás Dagster
```

**3. Indica dónde están los datos** (solo la primera vez): ajusta `CARPETA_PARQUET` al
inicio de `config.py`. Es la única línea que hay que cambiar (el diccionario ya viene en `data/`).

**4. Corre el orquestador:**

```bash
python ejecutar.py
```

Eso es todo. El orquestador hace los pasos en orden y avisa si algo falta:

| Paso | Qué hace | Cuándo |
|---|---|---|
| 1. Revisar requisitos | Confirma que los paquetes estén instalados y que existan las rutas de `config.py` | Siempre |
| 2. Actualizar la base | Corre `gen_base_tablero.py` | Solo si la base no existe o si hay un archivo del IMSS de un mes más reciente |
| 3. Revisar cifras | Imprime las cifras del Panorama para compararlas con el reporte del IMSS | Siempre |
| 4. Abrir el tablero | `streamlit run app.py` (se cierra con Ctrl + C) | Siempre, salvo con `--sin-tablero` |

Opciones:

```bash
python ejecutar.py --sin-tablero   # actualiza y revisa, pero no abre el tablero
python ejecutar.py --forzar        # vuelve a generar la base aunque no haya mes nuevo
                                   # (por ejemplo, si el IMSS corrigió un archivo anterior)
```

La primera vez, el paso 2 tarda unos minutos porque lee todos los archivos del IMSS.

### Con diagrama de flujo (Dagster)

```bash
python ejecutar.py --dagster
```

Abre Dagster en `http://localhost:3000` (la interfaz de Dagster está en inglés):

- **Lineage** muestra el diagrama `base_tablero → cifras_panorama`. Con **Materialize all** se corre
  todo y cada caja cambia de color conforme avanza.
- Cada paso guarda su bitácora, sus cifras clave (último mes, empleo formal, cambio anual, sectores y
  entidades con mayor creación y pérdida) y su historial.
- La base tiene dos revisiones que salen en verde o rojo: **meses_completos** (al menos 13 meses y
  ninguno faltante) y **entidades_completas** (las 32 entidades en el último mes).
- El sensor **sensor_mes_nuevo** revisa cada hora si llegó un archivo del IMSS de un mes nuevo y, si
  llegó, actualiza todo solo. Funciona mientras Dagster esté abierto.

El historial se guarda en la carpeta `.dagster/` del proyecto (no se sube al repositorio). El tablero
de Streamlit se sigue abriendo aparte con `streamlit run app.py`.

Cada paso también se puede correr por separado (`python gen_base_tablero.py`,
`python revisar_metricas.py`, `streamlit run app.py`). Los demás archivos (`metricas.py`,
`datos.py`, `graficas.py`, `componentes.py`, `formato.py` y `paginas/`) no se ejecutan
directamente: los usa el tablero.

---

## Páginas del tablero

| Página | Contenido | Estado |
|---|---|---|
| **Panorama** | Filtro de tipo de puesto (total, permanentes, eventuales) que cambia toda la página; tarjetas de empleo formal, sectores y entidades; evolución mensual desde 2000 con filtro por división y sector; los diez sectores con más empleo; cambio anual por sector y por entidad | Lista |
| **Detalle por sector** | Sector por división; tarjetas (empleo, participación, cambio anual, entidades con pérdida, entidades con mayor creación y pérdida); evolución mensual; el sector por entidad en mapa y barras, en niveles, variación absoluta o variación % | Lista |
| **Vista regional** | Cambio anual de las 32 entidades en gráfica o tabla, ordenado por variación absoluta o % (un clic elige la entidad); análisis por entidad: tarjetas con especialización, evolución mensual frente al nacional, mapa de árbol de la composición por sector y tabla de sus sectores | Lista |
| **Tabla dinámica** | Datos mensuales desde 2000. Filas (entidad, sector, división o mes), columnas (mes, división o tipo de puesto), medida (puestos o salario diario promedio), cálculo (nivel, variación anual absoluta o % contra el mismo mes del año anterior, participación %), filtros (periodo o mes, entidad, división y sector) y descarga a Excel | Lista |

---

## Estructura del repositorio

```
tablero_empleo/
├── app.py                      Punto de entrada: arma el menú de páginas
├── paginas/
│   ├── panorama.py             Página 1
│   ├── sector.py               Página 2
│   ├── regional.py             Página 3
│   └── tabla.py                Página 4: tabla dinámica
│
├── config.py                   Rutas, nombres de sectores, divisiones, colores y textos de notas
├── metricas.py                 Cálculos con pandas (no usa Streamlit)
├── datos.py                    Carga y cálculos con caché de Streamlit
├── graficas.py                 Gráficas de Plotly reutilizables
├── componentes.py              Encabezado, tarjetas, selector de sector y notas
├── formato.py                  Formato de números para todo el tablero
│
├── ejecutar.py                 Orquestador: corre todo en orden (empieza aquí)
├── orquestador.py              Los mismos pasos en Dagster: diagrama, historial y sensor de mes nuevo
├── gen_base_tablero.py         Genera la base del tablero a partir de los archivos del IMSS
├── revisar_metricas.py         Imprime las cifras del Panorama para revisarlas sin abrir el tablero
│
├── data/
│   └── diccionario_de_datos_1_0525.xlsx   Diccionario del IMSS (sectores y entidades)
├── geo/
│   └── estados.geojson         Contornos de las 32 entidades (para los mapas)
├── .streamlit/
│   └── config.toml             Colores y tipografía del tablero
├── intermediate/
│   └── base_tablero_empleo.parquet   Base generada (sí se sube: la usa el tablero en la nube)
├── requirements.txt            Paquetes del tablero, con versión fija
├── requirements-dagster.txt    Los anteriores más Dagster (solo para el orquestador)
├── .gitignore
└── README.md
```

### Qué hace cada archivo

| Archivo | Responsabilidad | Ejemplos |
|---|---|---|
| `ejecutar.py` | Orquestador. Revisa requisitos, actualiza la base solo si hay mes nuevo, revisa cifras y abre el tablero. | `python ejecutar.py` |
| `orquestador.py` | Define los pasos para Dagster (assets), las revisiones de la base, el trabajo y el sensor de mes nuevo. | `python ejecutar.py --dagster` |
| `app.py` | Configura la página y el menú superior. No calcula nada. | `st.navigation` |
| `paginas/*.py` | Ordenan la pantalla: llaman a `datos`, eligen filtros y dibujan. No hacen cálculos pesados. | Secciones numeradas 1, 2, 3… |
| `config.py` | Concentra las rutas y las decisiones del análisis. Si cambia una ruta, un nombre, un color o una nota, se cambia aquí. | `CARPETA_PARQUET`, `NOMBRES_HOMOLOGADOS`, `DIVISIONES` |
| `metricas.py` | Funciones que reciben la base y regresan tablas o series. Se pueden probar en un notebook. | `comparar_meses`, `resumen_cambio_anual`, `sectores_con_mas_empleo` |
| `datos.py` | Único punto de carga. Guarda resultados en caché para que la página abra rápido. | `cargar_datos`, `datos_panorama` |
| `graficas.py` | Una función por tipo de gráfica, con el mismo estilo para todas. | `grafica_evolucion`, `grafica_barras_anios`, `grafica_cambio` |
| `componentes.py` | Piezas de pantalla que se repiten entre páginas y los estilos del diseño (banda guinda con el menú, paneles blancos, letra Noto Sans). | `encabezado`, `titulo_seccion`, `tarjeta_valor`, `selector_sector` |
| `formato.py` | Formato de cifras en un solo lugar (signo menos tipográfico, miles, millones, porcentajes). | `fmt_mil`, `fmt_pct`, `fmt_millones` |
| `gen_base_tablero.py` | Lee los archivos mensuales del IMSS, los agrupa y valida. Lo llama el orquestador cuando hay mes nuevo. | `generar_base`, `listar_archivos`, `revisar_base` |
| `revisar_metricas.py` | Imprime las cifras del Panorama sin abrir el tablero. | `revisar_cifras` |

---

## Cómo fluyen los datos

```mermaid
flowchart LR
    O["ejecutar.py<br/>orquestador"] -.-> B
    A["Archivos mensuales del IMSS<br/>asegurados_AAAA-MM-DD.parquet"] --> B["gen_base_tablero.py"]
    D["Diccionario de datos del IMSS<br/>(sectores y entidades)"] --> B
    B --> C["intermediate/<br/>base_tablero_empleo.parquet"]
    C --> M["metricas.py<br/>cálculos"]
    D --> M
    M --> S["datos.py<br/>caché"]
    S --> P["paginas/*.py"]
    G["graficas.py · componentes.py · formato.py"] --> P
    K["config.py"] -.-> M
    K -.-> G
```

Dependencias entre módulos (de arriba hacia abajo; ningún módulo importa a uno que esté arriba de él):

```
paginas/*.py
   ├── datos.py ──────── metricas.py ──── config.py
   │                          └────────── gen_base_tablero.py (catálogos)
   ├── graficas.py ───── formato.py, metricas.py, config.py
   └── componentes.py ── metricas.py, config.py
```

---

## Instalación

Requiere Python 3.11 o posterior.

```bash
git clone <url-del-repositorio>
cd tablero_empleo
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### Archivos de datos

Las rutas están en `config.py`. Los archivos mensuales del IMSS no se suben al repositorio; la base del
tablero y el diccionario sí, porque los necesita la versión en la nube.

| Archivo | Ruta por omisión |
|---|---|
| Archivos mensuales del IMSS (`CARPETA_PARQUET`) | `../../Data/parquet/asegurados_AAAA-MM-DD.parquet` |
| Diccionario de datos del IMSS (`RUTA_DICCIONARIO`) | `data/diccionario_de_datos_1_0525.xlsx` |
| Base del tablero, se genera (`RUTA_BASE`) | `intermediate/base_tablero_empleo.parquet` |

Todas las rutas se cuentan desde la carpeta del proyecto, así que el tablero y el orquestador funcionan
aunque se abran desde otra carpeta.

---

## Publicar en Streamlit Community Cloud

1. En [share.streamlit.io](https://share.streamlit.io), **Create app** → elegir este repositorio, rama `main`
   y archivo `app.py`.
2. En *Advanced settings*, elegir **Python 3.12**.
3. Streamlit instala `requirements.txt` y abre el tablero. La base y el diccionario vienen en el repositorio
   (`intermediate/` y `data/`), así que no hay que configurar nada más.

Cada vez que se sube una base nueva con `git push`, la aplicación en la nube se actualiza sola.

---

## Uso y actualización mensual

Cada mes:

1. Copiar el archivo nuevo del IMSS a la carpeta de archivos mensuales.
2. Correr `python ejecutar.py`. Detecta el mes nuevo y actualiza la base. `gen_base_tablero.py` detiene
   la ejecución si falta un mes, si hay meses repetidos o si aparecen claves que no están en el diccionario.
3. Comparar el total nacional y las cifras que se imprimen con el reporte mensual del IMSS.
4. Subir la base nueva para que se actualice la versión en la nube:
   `git add intermediate/base_tablero_empleo.parquet` → `git commit -m "Datos de <mes>"` → `git push`.
5. Revisar el tablero, que se abre al final. Si ya estaba abierto, basta recargar la página: la caché se
   renueva sola porque depende de la fecha de modificación de la base.

No hay que editar código: el último mes, los periodos de comparación y los textos de fechas se
calculan a partir de la base.

---

## Datos

**Fuente:** datos abiertos del IMSS, archivos mensuales de asegurados (enero de 2000 en adelante).

**Base del tablero** (`base_tablero_empleo.parquet`): una fila por mes × entidad × grupo de actividad.

| Columna | Tipo | Descripción |
|---|---|---|
| `date` | fecha | Primer día del mes (sale del nombre del archivo) |
| `cve_entidad` | texto | Clave de entidad "01"–"32"; "99" = sin entidad |
| `sector_economico_2` | texto | Grupo de actividad del IMSS ("1", "38", "75"…); "0" = sin sector |
| `ta` | decimal | Puestos de trabajo afiliados |
| `teu`, `tec`, `tpu`, `tpc` | decimal | Componentes de `ta` (eventuales y permanentes, urbanos y del campo) |
| `masa_sal_ta` | decimal | Masa salarial |
| `ta_ptpd` | decimal | Puestos de personas trabajadoras de plataformas digitales (desde que el IMSS publica la columna) |

---

## Criterios metodológicos

- **Indicador:** puestos de trabajo afiliados al IMSS (`ta`).
- **Cambio anual:** las tarjetas y el cambio por sector y por entidad comparan el último mes con el
  mismo mes del año anterior.
- **Sectores con más empleo:** promedio de enero al último mes disponible de cada año, desde 2018,
  para no mezclar meses con distinta estacionalidad.
- **Clasificación de sectores:** una sola, la de grupos de actividad del IMSS. En manufacturas se usan
  nombres homologados con el SCIAN (la correspondencia es aproximada). Bebidas (21) y tabaco (22) se
  presentan juntos, como en el SCIAN (312).
- **Registros sin sector o sin entidad:** cuentan en el total nacional, pero no en las comparaciones
  por sector o por entidad.
- **Plataformas digitales:** desde julio de 2025 el IMSS incorpora a personas trabajadoras de
  plataformas digitales (sectores 71 y 75). Los datos abiertos solo las identifican desde mayo de 2026,
  por lo que no es posible construir un total sin plataformas para todo el periodo. Las notas del
  tablero lo señalan donde corresponde.
- **Tipos de puesto:** permanentes = permanentes urbanos + del campo (`tpu + tpc`); eventuales = eventuales
  urbanos + del campo (`teu + tec`). Las personas trabajadoras de plataformas digitales están registradas como
  eventuales urbanos.
- **Especialización de una entidad:** la división que más puntos pesa por encima de su peso nacional, y el
  sector de mayor peso entre los que pesan al menos 1.5 veces más que en el país y tienen al menos 1% del
  empleo estatal.
- **Mapas:** se dibujan con los contornos de `geo/estados.geojson` (versión simplificada de un GeoJSON público),
  sin conexión a internet. Para publicaciones conviene usar el Marco Geoestadístico del INEGI.
- **No se incluyen** promedios móviles ni atribución de causas a los cambios.

---

## Convenciones de código

- Funciones simples, con pasos numerados en comentarios (`# 1.`, `# 2.`…).
- El resultado se guarda en una variable con nombre antes del `return`.
- Las funciones que modifican un DataFrame trabajan sobre una copia (`base_` como argumento y
  `base = base_.copy()`).
- `metricas.py` no importa Streamlit: todo cálculo se puede revisar en un notebook.
- Las páginas no calculan: piden los resultados a `datos.py`.
- Los widgets llevan `key` con el nombre de la página (`panorama_desde`, `panorama_vista`…).
- Las secciones con filtros van dentro de una función con `@st.fragment`: al mover un filtro solo se
  vuelve a dibujar esa sección, no toda la página.
- El menú de la banda usa `st.page_link`: cambia de página sin recargar el navegador.
- Las cifras siempre pasan por `formato.py`, para que se vean igual en todo el tablero.
- Las decisiones del análisis (nombres, colores, notas, número de sectores) viven en `config.py`.

---

## Avance

- [x] Generación y validación de la base
- [x] Estructura del proyecto y componentes compartidos
- [x] Página Panorama
- [x] Página Tabla dinámica
- [x] Orquestador (`ejecutar.py`) y versión en Dagster (`orquestador.py`)
- [x] Página Detalle por sector
- [x] Página Vista regional
- [ ] Cambiar `geo/estados.geojson` por la geometría estatal del Marco Geoestadístico del INEGI
