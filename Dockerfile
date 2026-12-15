# Construir:  podman build -t igr-dashboard .
# Ejecutar:   podman run --rm -p 8501:8501 igr-dashboard   (y abrir http://localhost:8501)
# (también funciona igual cambiando `podman` por `docker`)

# Imagen oficial de uv con Python 3.14 ya instalado
# (nombre completo con registro para que Podman no pregunte de dónde descargarla)
FROM ghcr.io/astral-sh/uv:0.13-python3.14-trixie-slim

WORKDIR /app

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=0 \
    UV_NO_SYNC=1 \
    PATH="/app/.venv/bin:$PATH" \
    # "::" escucha en IPv4 e IPv6; con 0.0.0.0 Podman rootless corta http://localhost (::1)
    STREAMLIT_SERVER_ADDRESS=:: \
    STREAMLIT_SERVER_PORT=8501 \
    STREAMLIT_SERVER_HEADLESS=true \
    STREAMLIT_BROWSER_GATHER_USAGE_STATS=false

# 1) Dependencias (capa cacheada mientras no cambien pyproject.toml/uv.lock)
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync --locked --no-install-project --no-dev

# 2) Código del proyecto y base de datos
COPY . /app
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev

# Usuario sin privilegios; necesita escribir en test.db y en /app (diario de SQLite).
# UID fijo 1000 para poder mapear tu usuario con `--userns=keep-id:uid=1000,gid=1000`
RUN useradd --create-home --uid 1000 app && chown app:app /app /app/test.db
USER app

EXPOSE 8501

# Por defecto abre el dashboard de ventas. Para otro programa, se escribe su comando
# después del nombre de la imagen (por ejemplo `uv run consulta --web`).
CMD ["uv", "run", "dashboard"]
