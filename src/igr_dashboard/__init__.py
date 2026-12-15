"""Herramientas para consultar y visualizar la base de datos de la tienda."""

import sys
from pathlib import Path


def main() -> None:
    """Abre el dashboard de ventas en el navegador (comando ``uv run dashboard``).

    Equivale a ``streamlit run src/igr_dashboard/dashboard.py``; los argumentos
    extra se pasan a Streamlit (por ejemplo ``uv run dashboard --server.port 8502``).
    """
    from streamlit.web import cli as stcli

    script = Path(__file__).with_name("dashboard.py")
    sys.argv = ["streamlit", "run", str(script), *sys.argv[1:]]
    sys.exit(stcli.main())
