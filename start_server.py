import os
from waitress import serve
from app import app, ensure_ready


def main():
    ensure_ready()
    host = os.environ.get("AURORA_HOST", "127.0.0.1")
    port = int(os.environ.get("AURORA_PORT", "5080"))
    print("=" * 66)
    print("  AuroraPet v2.0 — Ecossistema de Resgate, ONGs e Adoção Afetiva")
    print(f"  Acesse no navegador: http://{host}:{port}")
    print("=" * 66)
    try:
        serve(app, host=host, port=port)
    except OSError:
        app.run(host=host, port=port, debug=False, use_reloader=False)


if __name__ == "__main__":
    main()
