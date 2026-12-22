"""Sincroniza los precios en surtidor de la Secretaría de Energía y publica una versión reducida.

Consulta el catálogo oficial (CKAN `resource_show`). Si `last_modified` cambió respecto de
docs/manifest.json, baja el CSV, lo valida y escribe en docs/:
- precios.csv: mismas columnas que usa la app, una fila por estación y combustible
  (precio diurno; el nocturno solo si no hay diurno; ante repetidos, el de vigencia más reciente).
- manifest.json: misma forma que la respuesta del catálogo, para que la app lo lea igual.

Sale con código 1 si el archivo oficial no valida: no se publica nada y la ejecución queda en rojo.
Solo biblioteca estándar.
"""
import csv
import io
import json
import os
import sys
import urllib.request

CATALOG = "https://datos.energia.gob.ar/api/3/action/resource_show?id=3805dd67-4b26-456f-8d9f-261ccd37bb4a"
PUBLIC_BASE = os.environ.get("PUBLIC_BASE", "https://franbazan11.github.io/tanque-lleno-data")
DOCS = os.path.join(os.path.dirname(__file__), "..", "docs")
COLUMNS = [
    "idempresa", "empresa", "direccion", "localidad", "provincia", "idproducto", "idtipohorario",
    "precio", "fecha_vigencia", "idempresabandera", "latitud", "longitud",
]
MIN_STATIONS = 3000
DAYTIME = "2"


def fetch(url, timeout=120):
    request = urllib.request.Request(url, headers={"User-Agent": "tanque-lleno-data-sync"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read()


def reduce_rows(text):
    reader = csv.DictReader(io.StringIO(text.lstrip("\ufeff")))
    header = [name.strip() for name in (reader.fieldnames or [])]
    missing = [c for c in COLUMNS if c not in header]
    if missing:
        raise ValueError(f"faltan columnas: {missing}")
    reader.fieldnames = header
    best = {}
    for row in reader:
        key = (row["idempresa"], row["idproducto"])
        if not row["idempresa"].isdigit() or not row["precio"]:
            continue
        current = best.get(key)
        daytime = row["idtipohorario"] == DAYTIME
        if current is None:
            best[key] = row
            continue
        current_daytime = current["idtipohorario"] == DAYTIME
        if (daytime and not current_daytime) or (
            daytime == current_daytime and row["fecha_vigencia"] > current["fecha_vigencia"]
        ):
            best[key] = row
    return [best[k] for k in sorted(best, key=lambda k: (int(k[0]), k[1]))]


def main():
    catalog = json.loads(fetch(CATALOG, timeout=60))["result"]
    version = catalog.get("last_modified") or catalog["url"]
    manifest_path = os.path.join(DOCS, "manifest.json")
    if os.path.exists(manifest_path):
        with open(manifest_path) as f:
            if json.load(f)["result"]["last_modified"] == version:
                print(f"sin cambios ({version})")
                return 0

    rows = reduce_rows(fetch(catalog["url"]).decode("utf-8"))
    stations = len({r["idempresa"] for r in rows})
    if stations < MIN_STATIONS:
        print(f"inválido: {stations} estaciones (mínimo {MIN_STATIONS})", file=sys.stderr)
        return 1

    os.makedirs(DOCS, exist_ok=True)
    with open(os.path.join(DOCS, "precios.csv"), "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    with open(manifest_path, "w") as f:
        json.dump({"result": {
            "url": f"{PUBLIC_BASE}/precios.csv?v={version}",
            "last_modified": version,
            "source_url": catalog["url"],
            "stations": stations,
            "prices": len(rows),
        }}, f, indent=2)
        f.write("\n")
    print(f"publicado {version}: {stations} estaciones, {len(rows)} precios")
    if out := os.environ.get("GITHUB_OUTPUT"):
        with open(out, "a") as f:
            f.write(f"version={version}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
