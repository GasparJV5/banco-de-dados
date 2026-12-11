import argparse
from db_engine import resolve_db_path, seed_demo_data


def main():
    parser = argparse.ArgumentParser(description="Inicializa e popula o banco local do AuroraPet.")
    parser.add_argument("--reset", action="store_true", help="Recria os dados de demonstração do zero.")
    args = parser.parse_args()

    path = resolve_db_path()
    changed = seed_demo_data(path, force=args.reset)
    if changed:
        print(f"[AuroraPet] Banco populado com sucesso em: {path}")
    else:
        print(f"[AuroraPet] Banco já estava populado em: {path} (use --reset para recriar).")


if __name__ == "__main__":
    main()
