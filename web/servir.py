"""Arma los paquetes del navegador y sirve la página en http://127.0.0.1:8000 (solo en este equipo).

    python web/servir.py            # abre el navegador
    python web/servir.py --sin-abrir
"""
import functools
import http.server
import sys
import webbrowser
from pathlib import Path

WEB = Path(__file__).resolve().parent
sys.path.insert(0, str(WEB))
import construir  # noqa: E402


class Manejador(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, ".js": "text/javascript",
                      ".wasm": "application/wasm"}


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    man = construir.construir()
    print("Paquetes:", ", ".join(f"{n} {a['bytes'] // 1024} KB" for n, a in man["archivos"].items()))
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8000), functools.partial(Manejador, directory=str(WEB)))
    url = "http://127.0.0.1:8000/index.html"
    print(f"Nómina Clara en {url}  (Ctrl+C para salir). No es asesoría jurídica.")
    if "--sin-abrir" not in sys.argv:
        webbrowser.open(url)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
