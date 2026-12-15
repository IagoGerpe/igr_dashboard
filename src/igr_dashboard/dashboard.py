"""Dashboard de ventas de la tienda (práctica de Big Data Aplicado).

Página de Streamlit para el dueño de la tienda con gráficas sacadas de la base
de datos SQLite ``test.db``. Debajo de cada gráfica se muestra la consulta SQL
que la genera y, plegados, los datos que devuelve:

1. Pedidos con la fecha a NULL frente a pedidos con fecha correcta (barras).

Se abre con ``uv run streamlit run src/igr_dashboard/dashboard.py``.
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

# Colores comprobados con un validador de daltonismo: cada color se distingue de
# su vecino también para quien confunde el rojo y el verde.
AZUL = "#257de0"  # dato correcto
ROJO = "#dc3c3d"  # dato con problema (fecha nula)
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


def mostrar_sql(sql: str, datos: pd.DataFrame) -> None:
    """Muestra la consulta SQL usada y, plegados, los datos que devuelve."""
    st.markdown("**Consulta SQL utilizada**")
    st.code(sql.strip(), language="sql")
    with st.expander("Ver los datos que devuelve la consulta"):
        st.dataframe(datos, hide_index=True)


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

    st.divider()
    st.caption(f"Autor: **{AUTOR}** · Big Data Aplicado · Datos: `test.db` (SQLite)")


if __name__ == "__main__":
    app()
