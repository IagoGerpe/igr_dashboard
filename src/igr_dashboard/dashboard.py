"""Dashboard de ventas de la tienda (práctica de Big Data Aplicado).

Página de Streamlit para el dueño de la tienda con gráficas sacadas de la base
de datos SQLite ``test.db``. Debajo de cada gráfica se muestra la consulta SQL
que la genera y, plegados, los datos que devuelve:

1. Pedidos con la fecha a NULL frente a pedidos con fecha correcta (barras).
2. Unidades vendidas de cada producto en cada día del último mes con datos (barras).
3. Reparto de las unidades vendidas por categoría en todo el histórico (tarta).

Se abre con ``uv run dashboard`` o con
``uv run streamlit run src/igr_dashboard/dashboard.py``.
"""

import sqlite3
from contextlib import closing
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

AUTOR = "Iago Gerpe Rodríguez"

# test.db está en la raíz del proyecto, dos carpetas por encima de este archivo
# (igual que en consulta.py): así funciona desde cualquier carpeta y en el contenedor.
RUTA_BD = Path(__file__).resolve().parents[2] / "test.db"

MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
         "agosto", "septiembre", "octubre", "noviembre", "diciembre"]

# Colores comprobados con un validador de daltonismo: cada color se distingue de
# su vecino también para quien confunde el rojo y el verde.
AZUL = "#257de0"  # dato correcto
ROJO = "#dc3c3d"  # dato con problema (fecha nula)
GRIS = "#b0b0b0"  # dato desconocido (producto fuera del catálogo)
PALETA = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17",
          "#6a4ce2", "#ec4647", "#1757ac", "#8a9a1b", "#a23b8f", "#9c5b2e"]
TEXTO = "#191919"
TEXTO_SECUNDARIO = "#666666"
REJILLA = "#e7e7e7"
LINEA_BASE = "#c2c2c2"

# Barra de herramientas de Plotly sin el logotipo; la cámara descarga la gráfica en PNG.
CONFIG_GRAFICAS = {"displaylogo": False}


# --- Consultas SQL ------------------------------------------------------------

SQL_FECHAS = """
-- Cada fila de sales_uuid es un pedido: se cuentan según tengan la fecha a NULL o no.
SELECT
    CASE WHEN transaction_date IS NULL THEN 'Fecha nula'
         ELSE 'Fecha correcta'
    END      AS estado_fecha,
    COUNT(*) AS num_pedidos
FROM sales_uuid
GROUP BY estado_fecha
ORDER BY num_pedidos DESC;
"""

SQL_ULTIMO_MES = """
-- El último mes disponible es el de la fecha más reciente de los datos, no el mes
-- actual. LEFT JOIN para no perder ventas de productos que no están en el catálogo.
WITH ultimo_mes AS (
    SELECT strftime('%Y-%m', MAX(transaction_date)) AS mes
    FROM sales_uuid
)
SELECT
    date(s.transaction_date)                           AS dia,
    COALESCE(p.product_name, 'Producto no registrado') AS producto,
    SUM(s.quantity)                                    AS unidades
FROM sales_uuid AS s
LEFT JOIN products_uuid AS p ON p.product_id = s.product_id
WHERE strftime('%Y-%m', s.transaction_date) = (SELECT mes FROM ultimo_mes)
GROUP BY dia, producto
ORDER BY dia, unidades DESC;
"""

SQL_CATEGORIAS = """
-- Sin filtro de fecha: entran también los pedidos con la fecha a NULL.
-- LEFT JOIN para no perder ventas de productos que no están en el catálogo.
SELECT
    COALESCE(p.category, 'Sin categoría') AS categoria,
    SUM(s.quantity)                       AS unidades,
    ROUND(100.0 * SUM(s.quantity) / (SELECT SUM(quantity) FROM sales_uuid), 1)
                                          AS porcentaje
FROM sales_uuid AS s
LEFT JOIN products_uuid AS p ON p.product_id = s.product_id
GROUP BY categoria
ORDER BY unidades DESC;
"""


# --- Utilidades ---------------------------------------------------------------

@st.cache_data(ttl=60)
def consultar(sql: str) -> pd.DataFrame:
    """Ejecuta una consulta en modo solo lectura y devuelve el resultado.

    ``st.cache_data`` guarda el resultado un minuto para no repetir la consulta
    cada vez que Streamlit vuelve a dibujar la página.
    """
    uri = f"{RUTA_BD.as_uri()}?mode=ro"  # ?mode=ro: el panel nunca modifica la base
    with closing(sqlite3.connect(uri, uri=True)) as conexion:
        return pd.read_sql_query(sql, conexion)


def dar_estilo(fig: go.Figure, alto: int) -> go.Figure:
    """Mismo aspecto para todas las gráficas: título a la izquierda, rejilla
    suave y números en formato español (coma decimal, punto de millares)."""
    fig.update_layout(
        height=alto,
        separators=",.",
        font=dict(color=TEXTO),
        title=dict(x=0, xanchor="left", font=dict(size=18)),
        legend=dict(font=dict(color=TEXTO_SECUNDARIO)),
        margin=dict(t=70, b=50, l=10, r=10),
    )
    ejes = dict(gridcolor=REJILLA, linecolor=LINEA_BASE, zeroline=False,
                tickfont=dict(color=TEXTO_SECUNDARIO),
                title=dict(font=dict(color=TEXTO_SECUNDARIO)))
    fig.update_xaxes(**ejes)
    fig.update_yaxes(**ejes)
    return fig


def mostrar_sql(sql: str, datos: pd.DataFrame, columnas: dict | None = None) -> None:
    """Muestra la consulta SQL usada y, plegados, los datos que devuelve.

    ``columnas`` permite dar formato a alguna columna de la tabla.
    """
    st.markdown("**Consulta SQL utilizada**")
    st.code(sql.strip(), language="sql")
    with st.expander("Ver los datos que devuelve la consulta"):
        st.dataframe(datos, hide_index=True, column_config=columnas)


def cantidad(n: int, singular: str, plural: str) -> str:
    """Escribe un número con su palabra en singular o plural: '1 día', '3 días'."""
    return f"{n} {singular if n == 1 else plural}"


# --- 1. Pedidos con fecha nula o correcta -------------------------------------

def seccion_fechas() -> None:
    st.header("1. Pedidos con fecha nula frente a fecha correcta", divider="gray")
    st.markdown(
        "¿Cuántos pedidos se guardaron **sin fecha**? Un pedido sin fecha no se "
        "puede situar en el calendario, así que no cuenta en las gráficas por día."
    )
    df = consultar(SQL_FECHAS)
    total = int(df["num_pedidos"].sum())
    nulos = int(df.loc[df["estado_fecha"] == "Fecha nula", "num_pedidos"].sum())

    c1, c2, c3 = st.columns(3)
    c1.metric("Pedidos registrados", total)
    c2.metric("Pedidos con fecha nula", nulos)
    c3.metric("Porcentaje sin fecha", f"{nulos / total:.1%}".replace(".", ","))

    fig = px.bar(
        df,
        x="num_pedidos",
        y="estado_fecha",
        orientation="h",
        color="estado_fecha",
        color_discrete_map={"Fecha correcta": AZUL, "Fecha nula": ROJO},
        text="num_pedidos",
        title="Número de pedidos según el estado de su fecha",
        labels={"num_pedidos": "Número de pedidos", "estado_fecha": "Estado de la fecha"},
    )
    fig.update_traces(
        textposition="outside",
        cliponaxis=False,
        marker_cornerradius=4,
        hovertemplate="<b>%{y}</b><br>%{x} pedidos<extra></extra>",
    )
    fig.update_yaxes(categoryorder="total ascending", showgrid=False)  # la mayor, arriba
    fig.update_layout(showlegend=False, bargap=0.5)
    st.plotly_chart(dar_estilo(fig, alto=280), config=CONFIG_GRAFICAS)
    mostrar_sql(SQL_FECHAS, df)


# --- 2. Unidades por producto y día del último mes con datos ------------------

def seccion_ultimo_mes() -> None:
    st.header("2. Unidades vendidas de cada producto por día (último mes con datos)",
              divider="gray")
    datos = consultar(SQL_ULTIMO_MES)
    if datos.empty:
        st.warning("No hay pedidos con fecha, así que no se puede calcular el último mes.")
        mostrar_sql(SQL_ULTIMO_MES, datos)
        return

    df = datos.copy()
    df["dia"] = pd.to_datetime(df["dia"])
    df["dia_del_mes"] = df["dia"].dt.day
    periodo = df["dia"].min().to_period("M")
    mes = f"{MESES[periodo.month - 1]} de {periodo.year}"

    # Leyenda ordenada del producto más vendido al menos vendido; cada producto
    # conserva siempre su color.
    productos = (df.groupby("producto")["unidades"].sum()
                 .sort_values(ascending=False).index.tolist())
    colores = {p: PALETA[i % len(PALETA)] for i, p in enumerate(productos)}
    colores["Producto no registrado"] = GRIS

    st.markdown(
        f"El último mes que aparece en los datos es **{mes}**: "
        f"{cantidad(int(df['unidades'].sum()), 'unidad', 'unidades')} de "
        f"{cantidad(len(productos), 'producto', 'productos')}, vendidas en "
        f"{cantidad(df['dia'].nunique(), 'día', 'días')}. Cada color es un producto y "
        "el eje X muestra todos los días del mes, también los que no tuvieron ventas."
    )
    if len(df) == 1:
        st.info("Este mes solo tiene una venta, por eso se ve una única barra: es lo "
                "que dicen los datos. Las notas del final explican de dónde sale.")

    fig = px.bar(
        df,
        x="dia_del_mes",
        y="unidades",
        color="producto",
        barmode="group",
        color_discrete_map=colores,
        category_orders={"producto": productos},
        text="unidades" if len(df) <= 15 else None,  # números solo si caben
        title=f"Cantidad total vendida de cada producto por día · {mes}",
        labels={"dia_del_mes": f"Día de {mes}", "unidades": "Unidades vendidas",
                "producto": "Producto"},
    )
    fig.update_traces(
        textposition="outside",
        cliponaxis=False,
        marker_cornerradius=4,
        hovertemplate="<b>%{fullData.name}</b><br>Día %{x}: %{y} unidades<extra></extra>",
    )
    fig.update_xaxes(range=[0.5, periodo.days_in_month + 0.5], dtick=1, showgrid=False)
    fig.update_yaxes(rangemode="tozero",
                     dtick=1 if df["unidades"].max() <= 10 else None)
    fig.update_layout(showlegend=True, bargap=0.3)
    st.plotly_chart(dar_estilo(fig, alto=440), config=CONFIG_GRAFICAS)
    mostrar_sql(SQL_ULTIMO_MES, datos)


# --- 3. Categorías en todo el histórico ---------------------------------------

def seccion_categorias() -> None:
    st.header("3. Categorías vendidas desde el inicio del histórico", divider="gray")
    st.markdown(
        "Qué parte de **todas las unidades vendidas** corresponde a cada categoría, "
        "incluidos los pedidos con la fecha a NULL. «Sin categoría» agrupa las ventas "
        "de productos que no están en el catálogo."
    )
    df = consultar(SQL_CATEGORIAS)
    categorias = [c for c in df["categoria"] if c != "Sin categoría"]
    colores = {c: PALETA[i % len(PALETA)] for i, c in enumerate(categorias)}
    colores["Sin categoría"] = GRIS

    fig = px.pie(
        df,
        names="categoria",
        values="unidades",
        color="categoria",
        color_discrete_map=colores,
        title="Reparto de las unidades vendidas por categoría (incluye pedidos con fecha nula)",
        labels={"categoria": "Categoría", "unidades": "Unidades vendidas"},
    )
    fig.update_traces(
        sort=False,  # se respeta el orden de la consulta: de mayor a menor
        direction="clockwise",  # empieza a las 12 y avanza como las agujas del reloj
        texttemplate="%{label}<br>%{percent:.1%}",
        textposition="auto",  # dentro si cabe; si no, fuera de la porción
        insidetextorientation="horizontal",
        marker=dict(line=dict(color="#ffffff", width=2)),
        hovertemplate="<b>%{label}</b><br>%{value} unidades · %{percent:.1%}<extra></extra>",
    )
    dar_estilo(fig, alto=620)
    # Margen superior amplio y título fijado arriba: las etiquetas de las porciones
    # pequeñas van fuera de la tarta y así no se montan sobre el título.
    fig.update_layout(legend_title_text="Categoría", margin=dict(t=130),
                      title=dict(y=0.97, yanchor="top"))
    st.plotly_chart(fig, config=CONFIG_GRAFICAS)
    mostrar_sql(SQL_CATEGORIAS, df, columnas={
        "porcentaje": st.column_config.ProgressColumn(
            "porcentaje", format="%.1f %%", min_value=0, max_value=100),
    })


# --- Notas sobre los datos ----------------------------------------------------

def notas_sobre_los_datos() -> None:
    with st.expander("ℹ️ Notas sobre los datos de test.db"):
        st.markdown(
            "- **Fechas nulas.** Más de la mitad de los pedidos tienen "
            "`transaction_date` a NULL. Cuentan en la tarta, pero no en la gráfica "
            "por día, porque no se sabe qué día se hicieron.\n"
            "- **El último mes.** Todas las fechas son de 2024 menos una, "
            "`2026-01-29 16:21:06`, que además es la única con hora. Por eso el "
            "último mes con datos es enero de 2026 y tiene una sola venta. Ese pedido "
            "(`6c8c4850…`) aparece dos veces en la tabla: una sin fecha y otra con "
            "esa fecha, así que conviene revisarlo.\n"
            "- **Productos fuera del catálogo.** Algunas ventas son de productos que "
            "no están en `products_uuid`. Se conservan con un `LEFT JOIN` y salen "
            "como «Producto no registrado» o «Sin categoría»."
        )


# --- Página completa ----------------------------------------------------------

def app() -> None:
    st.set_page_config(
        page_title=f"Ventas de la tienda · {AUTOR}",
        page_icon="📊",
        layout="wide",
    )
    st.title(f"📊 Dashboard de ventas · {AUTOR}")
    st.caption("Big Data Aplicado · Datos de la tienda consultados con SQL "
               "y dibujados con Streamlit y Plotly")

    if not RUTA_BD.exists():
        st.error(f"No se encuentra la base de datos: {RUTA_BD}")
        st.stop()

    seccion_fechas()
    seccion_ultimo_mes()
    seccion_categorias()
    notas_sobre_los_datos()

    st.divider()
    st.caption(f"Autor: **{AUTOR}** · Big Data Aplicado · Datos: `test.db` (SQLite)")


if __name__ == "__main__":
    app()
