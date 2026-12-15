# 📊 Dashboard de ventas · igr_dashboard

[![Podman](https://github.com/IagoGerpe/igr_dashboard/actions/workflows/podman.yml/badge.svg)](https://github.com/IagoGerpe/igr_dashboard/actions/workflows/podman.yml)
![Python 3.14](https://img.shields.io/badge/Python-3.14-3776AB?logo=python&logoColor=white)
![Streamlit 1.67](https://img.shields.io/badge/Streamlit-1.67-FF4B4B?logo=streamlit&logoColor=white)
![uv](https://img.shields.io/badge/uv-0.13-DE5FE9?logo=uv&logoColor=white)

Página web hecha con **Streamlit** que consulta con **SQL** la base de datos de una tienda
(`test.db`, SQLite) y dibuja tres gráficas con **Plotly**. Práctica del primer trimestre de
*Big Data Aplicado*, de **Iago Gerpe Rodríguez**.

![Parte de arriba del dashboard: título con el nombre completo, métricas de pedidos y la primera gráfica](docs/captura.png)

## Índice

- [Project Description](#project-description)
- [How to install](#how-to-install)
- [How to execute](#how-to-execute)
- [Datos de `test.db`](#datos-de-testdb)
- [Estructura del proyecto](#estructura-del-proyecto)
- [Flujo de trabajo con Git](#flujo-de-trabajo-con-git)
- [Autor](#autor)

## Project Description

El dashboard responde a tres preguntas sobre las ventas de la tienda. Cada una tiene su
sección con un subtítulo, una explicación, la gráfica (ordenada y con los ejes con nombre),
**la consulta SQL que la genera** y, en un desplegable, los datos que devuelve esa consulta.

| # | Pregunta | Gráfica |
|---|---|---|
| 1 | ¿Cuántos pedidos tienen la fecha a `NULL` y cuántos una fecha correcta? | Barras horizontales de mayor a menor, con tres métricas encima: 201 pedidos, 107 sin fecha (53,2 %). |
| 2 | ¿Cuántas unidades se vendieron de cada producto cada día del **último mes con datos**? | Barras agrupadas por producto, con todos los días del mes en el eje X. |
| 3 | ¿Qué parte de todas las unidades vendidas corresponde a cada categoría? | Tarta con el porcentaje de cada categoría, de mayor a menor, incluidos los pedidos sin fecha. |

Al final de la página, unas notas explican las rarezas de los datos que se ven en las gráficas:

- Más de la mitad de los pedidos no tienen fecha: cuentan en la tarta, pero no en la gráfica por día.
- Todas las fechas son de 2024 menos una, de enero de 2026. Por eso el último mes con datos es
  enero de 2026 y tiene una sola venta. Ese pedido aparece dos veces en la tabla (una de ellas sin fecha).
- Algunas ventas son de productos que no están en el catálogo. Se conservan con un `LEFT JOIN`
  y salen como «Producto no registrado» o «Sin categoría».

**Tecnologías:** Python 3.14 · [uv](https://docs.astral.sh/uv/) · [Streamlit](https://streamlit.io) ·
[pandas](https://pandas.pydata.org) · [Plotly](https://plotly.com/python/) · SQLite ·
[Podman](https://podman.io)

## How to install

**Requisitos:** [uv](https://docs.astral.sh/uv/getting-started/installation/) **o**
[Podman](https://podman.io/docs/installation); con uno de los dos basta. No hace falta instalar
Python: uv descarga Python 3.14 y las dependencias, y la imagen de Podman ya las lleva dentro.

1. Descarga el repositorio (sin Git, también sirve **Code → Download ZIP** en GitHub):

   ```bash
   git clone https://github.com/IagoGerpe/igr_dashboard.git
   cd igr_dashboard
   ```

2. Instala las dependencias con la herramienta que vayas a usar:

   - **uv:** crea el entorno `.venv` con Python 3.14 y las versiones exactas de `uv.lock`.
     Es opcional, porque `uv run` lo hace solo la primera vez.

     ```bash
     uv sync
     ```

   - **Podman:** construye la imagen definida en el `Dockerfile`.

     ```bash
     podman build -t igr-dashboard .
     ```

## How to execute

Todos los comandos se ejecutan desde la carpeta `igr_dashboard`.

### Con uv

```bash
uv run dashboard
```

Streamlit abre la página en el navegador; si no se abre sola, entra en <http://localhost:8501>.
Para pararlo, pulsa `Ctrl+C` en la terminal.

- Es lo mismo que `uv run streamlit run src/igr_dashboard/dashboard.py`.
- Si el puerto 8501 está ocupado: `uv run dashboard --server.port 8502`.

### Con Podman

```bash
podman build -t igr-dashboard .              # construye la imagen (solo la primera vez)
podman run --rm -p 8501:8501 igr-dashboard   # arranca el dashboard
```

Entra en <http://localhost:8501>. `Ctrl+C` lo para y `--rm` borra el contenedor al salir.

- `-p 8501:8501` une el puerto 8501 de tu equipo con el del contenedor. Si el tuyo está ocupado,
  cambia el primer número: con `-p 8080:8501`, la página está en <http://localhost:8080>.
- Con Docker funciona igual cambiando `podman` por `docker`.

> [!TIP]
> En Windows y macOS, Podman trabaja dentro de una máquina virtual que tiene que estar en marcha:
> `podman machine init` (solo la primera vez) y `podman machine start`.

### Consultas SQL (herramienta extra)

El proyecto trae también un programa para lanzar consultas SQL sobre `test.db`:

```bash
uv run consulta "SELECT * FROM stores_uuid LIMIT 5"   # una consulta
uv run consulta                                       # modo interactivo
uv run consulta --web                                 # en el navegador (http://localhost:8501)
```

Y lo mismo con Podman:

```bash
podman run --rm igr-dashboard uv run consulta "SELECT * FROM stores_uuid LIMIT 5"
podman run --rm -it igr-dashboard uv run consulta
podman run --rm -p 8501:8501 igr-dashboard uv run consulta --web
```

- En el modo interactivo, cada consulta termina en `;` y puede ocupar varias líneas;
  `tablas` lista las tablas y `salir` (o `Ctrl+D`) termina.
- En el navegador, las tablas y sus columnas están a la izquierda, y **Descargar CSV** guarda el resultado.
- Para usar otra base de datos: `uv run consulta --db otra.db "SELECT ..."`.
- La primera app de prueba de Streamlit sigue disponible: `uv run streamlit run src/igr_dashboard/test.py`.

> [!WARNING]
> `INSERT`, `UPDATE` y `DELETE` también funcionan y modifican `test.db`. En el contenedor, los
> cambios se pierden al cerrarlo. Para trabajar sobre el `test.db` de tu carpeta, móntalo como volumen:
>
> ```bash
> podman run --rm -it --userns=keep-id:uid=1000,gid=1000 -v "$(pwd)/test.db:/app/test.db:Z" igr-dashboard uv run consulta
> ```
>
> `--userns=keep-id…` hace que el usuario del contenedor seas tú, para que pueda escribir en tu
> `test.db`, y `:Z` hace falta en sistemas con SELinux (Fedora, RHEL). En Docker no se usa `--userns`.

## Datos de `test.db`

| Tabla | Columnas |
|---|---|
| `sales_uuid` | transaction_id, store_id, product_id, quantity, price, transaction_date |
| `products_uuid` | product_id, product_name, category |
| `stores_uuid` | store_id, store_name, location |
| `products_fancy` (vista) | product_id, price: ventas con price > 10 |
| `products_fancy_table` | product_id, price |

El dashboard abre la base de datos en **solo lectura** (`?mode=ro`), así que nunca la modifica.

## Estructura del proyecto

```text
igr_dashboard/
├── .github/workflows/podman.yml  # GitHub Actions: construye y prueba la imagen con Podman
├── .streamlit/config.toml        # configuración de Streamlit (tema claro, sin pedir el email)
├── docs/captura.png              # captura de este README
├── src/igr_dashboard/
│   ├── __init__.py               # comando `uv run dashboard`
│   ├── dashboard.py              # el dashboard: consultas SQL y gráficas
│   ├── consulta.py               # consultas SQL en la terminal (`uv run consulta`)
│   ├── consulta_web.py           # consultas SQL en el navegador (`uv run consulta --web`)
│   └── test.py                   # primera app de prueba de Streamlit
├── Dockerfile                    # imagen para Podman (y Docker)
├── .dockerignore                 # lo que no se copia a la imagen
├── pyproject.toml                # proyecto de uv: dependencias y comandos
├── uv.lock                       # versiones exactas de las dependencias
├── .python-version               # versión de Python (3.14)
└── test.db                       # base de datos SQLite de la tienda
```

## Flujo de trabajo con Git

Cada desarrollo se hizo en su propia rama y entró en `main` con una pull request. Los commits
siguen el formato [Conventional Commits](https://www.conventionalcommits.org/es/v1.0.0/)
(`feat:`, `build:`, `ci:`, `docs:`…) y explican qué cambia y por qué.

| Pull request | Rama | Qué añade |
|---|---|---|
| [#1](https://github.com/IagoGerpe/igr_dashboard/pull/1) | `dev` | Consultas SQLite por terminal y navegador |
| [#2](https://github.com/IagoGerpe/igr_dashboard/pull/2) | `feature/dashboard` | Dashboard con las tres gráficas y el comando `uv run dashboard` |
| [#3](https://github.com/IagoGerpe/igr_dashboard/pull/3) | `feature/dockerfile` | Dockerfile, `.dockerignore` y la comprobación automática con Podman |
| [#4](https://github.com/IagoGerpe/igr_dashboard/pull/4) | `docs/readme` | Este README y la captura del dashboard |

En cada pull request y en cada push a `main`, GitHub Actions construye la imagen con Podman,
arranca el contenedor y comprueba que el dashboard se dibuja sin errores. Su resultado es la
insignia «Podman» del principio de este README.

## Autor

**Iago Gerpe Rodríguez** · [@IagoGerpe](https://github.com/IagoGerpe) · Big Data Aplicado
