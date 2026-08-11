"""
Descarga el dataset público de e-commerce brasileño de Olist
(~100.000 pedidos reales, 2016-2018, anonimizados).

Fuente original: https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce
(licencia CC BY-NC-SA 4.0). Se descarga desde un espejo público en GitHub
para que el pipeline sea reproducible sin credenciales de Kaggle.

Uso:
    python src/descargar_datos.py
"""

import sys

# La consola de Windows usa cp1252 y rompe con acentos y flechas
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from pathlib import Path

import requests

BASE = "https://raw.githubusercontent.com/komaljadhav1409/Olist/main"
ARCHIVOS = [
    "olist_orders_dataset.csv",       # pedidos: fechas de compra, despacho y entrega
    "olist_order_items_dataset.csv",  # ítems: vendedor, precio, flete
    "olist_customers_dataset.csv",    # clientes: ciudad y estado
    "olist_sellers_dataset.csv",      # vendedores: ciudad y estado
]


def descargar(destino: str = "data") -> None:
    carpeta = Path(destino)
    carpeta.mkdir(exist_ok=True)
    for nombre in ARCHIVOS:
        ruta = carpeta / nombre
        if ruta.exists():
            print(f"  {nombre} ya existe, se omite")
            continue
        print(f"  descargando {nombre}...")
        r = requests.get(f"{BASE}/{nombre}", timeout=300)
        r.raise_for_status()
        ruta.write_bytes(r.content)
        print(f"    {ruta} ({len(r.content) / 1e6:.1f} MB)")
    print("Listo.")


if __name__ == "__main__":
    try:
        descargar()
    except requests.RequestException as exc:
        sys.exit(f"Error de descarga: {exc}")
