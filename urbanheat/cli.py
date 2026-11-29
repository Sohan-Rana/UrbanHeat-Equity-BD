"""Command line interface: python -m urbanheat.cli <command>."""
import argparse


def main():
    ap = argparse.ArgumentParser(prog="urbanheat", description="UrbanHeat-Equity-BD pipeline")
    ap.add_argument("command", choices=["gee-export", "gee-check-pop", "osm", "process", "figures", "validate", "all-local"])
    cmd = ap.parse_args().command
    if cmd == "gee-export":
        from .gee_export import export_all; export_all()
    elif cmd == "gee-check-pop":
        from .gee_export import check_population; check_population()
    elif cmd == "osm":
        from .osm_download import download; download()
    elif cmd == "process":
        from .analysis import run; run()
    elif cmd == "figures":
        from .figures import make_all; make_all()
    elif cmd == "validate":
        from .validate import run; run()
    elif cmd == "all-local":
        from .analysis import run; run()
        from .figures import make_all; make_all()


if __name__ == "__main__":
    main()
