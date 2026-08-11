"""
Torre de control logística — análisis de entregas del dataset Olist
(~100.000 pedidos de e-commerce, Brasil, 2016-2018).

KPIs: entregas a tiempo, descomposición del lead time por etapa,
performance por región y promesa vs. entrega real.

Uso:
    python src/analisis.py
"""

import sys

# La consola de Windows usa cp1252 y rompe con acentos y flechas
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import pandas as pd

# ── Estilo (paleta validada para accesibilidad) ──────────────────────────────
SURFACE = "#fcfcfb"
INK = "#0b0b0b"
INK_2 = "#52514e"
MUTED = "#898781"
GRID = "#e1e0d9"
BASELINE = "#c3c2b7"
BLUE = "#2a78d6"
ORANGE = "#eb6834"
AQUA = "#1baf7a"

plt.rcParams.update({
    "figure.facecolor": SURFACE,
    "axes.facecolor": SURFACE,
    "savefig.facecolor": SURFACE,
    "font.family": "Segoe UI",
    "text.color": INK,
    "axes.edgecolor": BASELINE,
    "axes.labelcolor": INK_2,
    "axes.titlecolor": INK,
    "axes.titleweight": "bold",
    "axes.titlesize": 12,
    "axes.labelsize": 10,
    "xtick.color": MUTED,
    "ytick.color": MUTED,
    "xtick.labelsize": 9,
    "ytick.labelsize": 9,
    "axes.grid": True,
    "grid.color": GRID,
    "grid.linewidth": 0.8,
    "axes.axisbelow": True,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.spines.left": False,
    "figure.dpi": 150,
})

FECHAS = [
    "order_purchase_timestamp", "order_approved_at",
    "order_delivered_carrier_date", "order_delivered_customer_date",
    "order_estimated_delivery_date",
]


def cargar_datos() -> pd.DataFrame:
    pedidos = pd.read_csv("data/olist_orders_dataset.csv", parse_dates=FECHAS)
    clientes = pd.read_csv("data/olist_customers_dataset.csv")

    df = pedidos.merge(clientes[["customer_id", "customer_state"]], on="customer_id")

    # Solo pedidos entregados con trazabilidad completa
    df = df[(df["order_status"] == "delivered")
            & df["order_delivered_customer_date"].notna()
            & df["order_approved_at"].notna()
            & df["order_delivered_carrier_date"].notna()].copy()

    df["mes"] = df["order_purchase_timestamp"].dt.to_period("M")

    # Etapas del lead time (días)
    df["d_aprobacion"] = (df["order_approved_at"] - df["order_purchase_timestamp"]).dt.total_seconds() / 86400
    df["d_preparacion"] = (df["order_delivered_carrier_date"] - df["order_approved_at"]).dt.total_seconds() / 86400
    df["d_transito"] = (df["order_delivered_customer_date"] - df["order_delivered_carrier_date"]).dt.total_seconds() / 86400
    df["d_total"] = (df["order_delivered_customer_date"] - df["order_purchase_timestamp"]).dt.total_seconds() / 86400
    df["d_prometido"] = (df["order_estimated_delivery_date"] - df["order_purchase_timestamp"]).dt.total_seconds() / 86400
    df["a_tiempo"] = df["order_delivered_customer_date"] <= df["order_estimated_delivery_date"]

    # Ventana con volumen estable (2016 es piloto; sep-2018 está incompleto)
    df = df[(df["mes"] >= "2017-01") & (df["mes"] <= "2018-08")]
    # Registros con etapas negativas (correcciones de sistema) quedan fuera
    df = df[(df[["d_aprobacion", "d_preparacion", "d_transito"]] >= 0).all(axis=1)]
    return df


def eje_meses(ax, meses) -> None:
    etiquetas = [str(m) if m.month in (1, 4, 7, 10) else "" for m in meses]
    ax.set_xticks(range(len(meses)), etiquetas)


def fig_entregas_a_tiempo(df: pd.DataFrame) -> None:
    serie = df.groupby("mes")["a_tiempo"].mean().mul(100)

    fig, ax = plt.subplots(figsize=(9.5, 4.2))
    ax.plot(range(len(serie)), serie.values, color=BLUE, linewidth=2,
            marker="o", markersize=5)
    ax.axhline(95, color=MUTED, linewidth=1, linestyle="--")
    ax.annotate("objetivo 95%", (0, 95), textcoords="offset points",
                xytext=(2, -11), fontsize=8.5, color=MUTED)
    ax.set_title("Entregas a tiempo por mes", loc="left", pad=12)
    ax.set_ylabel("% de pedidos entregados en fecha")
    ax.set_ylim(60, 100)
    eje_meses(ax, serie.index)

    minimo = serie.idxmin()
    pos = serie.index.get_loc(minimo)
    ax.annotate(f"{serie[minimo]:.0f}%", (pos, serie[minimo]),
                textcoords="offset points", xytext=(0, -14), ha="center",
                fontsize=9, fontweight="bold", color=INK)

    fig.tight_layout()
    fig.savefig("figures/01_entregas_a_tiempo.png", bbox_inches="tight")
    plt.close(fig)


def fig_lead_time_etapas(df: pd.DataFrame) -> None:
    etapas = df.groupby("mes")[["d_aprobacion", "d_preparacion", "d_transito"]].mean()
    nombres = ["Aprobación del pago", "Preparación del vendedor", "Tránsito del correo"]
    colores = [AQUA, ORANGE, BLUE]

    fig, ax = plt.subplots(figsize=(9.5, 4.4))
    x = range(len(etapas))
    base = pd.Series(0.0, index=etapas.index)
    for col, nombre, color in zip(etapas.columns, nombres, colores):
        ax.bar(x, etapas[col], bottom=base, color=color, label=nombre,
               width=0.72, edgecolor=SURFACE, linewidth=1.2)
        base += etapas[col]

    ax.set_title("Lead time promedio por etapa", loc="left", pad=12)
    ax.set_ylabel("días")
    ax.grid(axis="x", visible=False)
    eje_meses(ax, etapas.index)
    ax.legend(frameon=False, fontsize=9, labelcolor=INK_2, loc="upper right")

    fig.tight_layout()
    fig.savefig("figures/02_lead_time_etapas.png", bbox_inches="tight")
    plt.close(fig)


def fig_tiempo_por_estado(df: pd.DataFrame) -> None:
    top = df["customer_state"].value_counts().head(10).index
    grupo = (df[df["customer_state"].isin(top)]
             .groupby("customer_state")
             .agg(dias=("d_total", "mean"), pedidos=("order_id", "count"))
             .sort_values("dias"))

    fig, ax = plt.subplots(figsize=(9, 5))
    barras = ax.barh(grupo.index, grupo["dias"], color=BLUE, height=0.62)
    ax.set_title("Tiempo de entrega promedio — 10 estados con más pedidos",
                 loc="left", pad=14)
    ax.set_xlabel("días desde la compra hasta la entrega")
    ax.grid(axis="y", visible=False)
    for barra, (dias, pedidos) in zip(barras, grupo.itertuples(index=False)):
        ax.annotate(f"{dias:.1f} d  ·  {pedidos:,} pedidos",
                    (barra.get_width(), barra.get_y() + barra.get_height() / 2),
                    textcoords="offset points", xytext=(5, 0),
                    va="center", fontsize=8.5, color=INK_2)
    ax.set_xlim(0, grupo["dias"].max() * 1.28)

    fig.tight_layout()
    fig.savefig("figures/03_tiempo_por_estado.png", bbox_inches="tight")
    plt.close(fig)


def fig_promesa_vs_real(df: pd.DataFrame) -> None:
    serie = df.groupby("mes")[["d_prometido", "d_total"]].mean()

    fig, ax = plt.subplots(figsize=(9.5, 4.4))
    x = range(len(serie))
    ax.plot(x, serie["d_prometido"], color=ORANGE, linewidth=2,
            marker="o", markersize=4, label="Fecha prometida")
    ax.plot(x, serie["d_total"], color=BLUE, linewidth=2,
            marker="o", markersize=4, label="Entrega real")
    ax.fill_between(x, serie["d_total"], serie["d_prometido"],
                    color=ORANGE, alpha=0.08)

    ax.set_title("Promesa de entrega vs. entrega real", loc="left", pad=12)
    ax.set_ylabel("días promedio desde la compra")
    ax.set_ylim(bottom=0)
    eje_meses(ax, serie.index)
    ax.legend(frameon=False, fontsize=9, labelcolor=INK_2)

    fig.tight_layout()
    fig.savefig("figures/04_promesa_vs_real.png", bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    df = cargar_datos()
    print(f"Pedidos analizados: {len(df):,} | "
          f"ventana: {df['mes'].min()} → {df['mes'].max()} | "
          f"a tiempo: {df['a_tiempo'].mean():.1%} | "
          f"lead time medio: {df['d_total'].mean():.1f} días")

    fig_entregas_a_tiempo(df)
    fig_lead_time_etapas(df)
    fig_tiempo_por_estado(df)
    fig_promesa_vs_real(df)
    print("Figuras generadas en figures/")


if __name__ == "__main__":
    main()
