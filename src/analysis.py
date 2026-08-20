"""
Delivery performance analysis over the Olist e-commerce dataset
(about 95,000 delivered orders, Brazil, 2017-2018).

Covers on-time delivery, lead time broken down by stage, regional spread
and how the promised date compares with the actual one.

Usage:
    python src/analysis.py
"""

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

SURFACE = "#fcfcfb"
INK = "#0b0b0b"
INK_2 = "#52514e"
MUTED = "#898781"
GRID = "#e1e0d9"
BASELINE = "#c3c2b7"
BLUE = "#2a78d6"
ORANGE = "#eb6834"
AQUA = "#1baf7a"

SECONDS_PER_DAY = 86400
SERVICE_TARGET = 95
WINDOW_START = "2017-01"
WINDOW_END = "2018-08"

DATE_COLUMNS = [
    "order_purchase_timestamp", "order_approved_at",
    "order_delivered_carrier_date", "order_delivered_customer_date",
    "order_estimated_delivery_date",
]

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


def elapsed_days(later: pd.Series, earlier: pd.Series) -> pd.Series:
    return (later - earlier).dt.total_seconds() / SECONDS_PER_DAY


def load_data() -> pd.DataFrame:
    """
    Load delivered orders with a complete timestamp trail.

    Orders missing any milestone are dropped: without the carrier handover
    there is no way to separate seller preparation from carrier transit.
    The window skips 2016, when volume was negligible, and the final partial
    month, whose percentages would be noise.
    """
    orders = pd.read_csv("data/olist_orders_dataset.csv", parse_dates=DATE_COLUMNS)
    customers = pd.read_csv("data/olist_customers_dataset.csv")

    df = orders.merge(customers[["customer_id", "customer_state"]], on="customer_id")
    df = df[(df["order_status"] == "delivered")
            & df["order_delivered_customer_date"].notna()
            & df["order_approved_at"].notna()
            & df["order_delivered_carrier_date"].notna()].copy()

    df["month"] = df["order_purchase_timestamp"].dt.to_period("M")

    df["payment_days"] = elapsed_days(df["order_approved_at"],
                                      df["order_purchase_timestamp"])
    df["seller_days"] = elapsed_days(df["order_delivered_carrier_date"],
                                     df["order_approved_at"])
    df["transit_days"] = elapsed_days(df["order_delivered_customer_date"],
                                      df["order_delivered_carrier_date"])
    df["total_days"] = elapsed_days(df["order_delivered_customer_date"],
                                    df["order_purchase_timestamp"])
    df["promised_days"] = elapsed_days(df["order_estimated_delivery_date"],
                                       df["order_purchase_timestamp"])
    df["on_time"] = (df["order_delivered_customer_date"]
                     <= df["order_estimated_delivery_date"])

    df = df[(df["month"] >= WINDOW_START) & (df["month"] <= WINDOW_END)]
    stages = ["payment_days", "seller_days", "transit_days"]
    return df[(df[stages] >= 0).all(axis=1)]


def label_months(ax, months) -> None:
    """Label one tick per quarter so the axis stays readable."""
    labels = [str(m) if m.month in (1, 4, 7, 10) else "" for m in months]
    ax.set_xticks(range(len(months)), labels)


def plot_on_time_delivery(df: pd.DataFrame) -> None:
    series = df.groupby("month")["on_time"].mean().mul(100)

    fig, ax = plt.subplots(figsize=(9.5, 4.2))
    ax.plot(range(len(series)), series.values, color=BLUE, linewidth=2,
            marker="o", markersize=5)
    ax.axhline(SERVICE_TARGET, color=MUTED, linewidth=1, linestyle="--")
    ax.annotate(f"objetivo {SERVICE_TARGET}%", (0, SERVICE_TARGET),
                textcoords="offset points", xytext=(2, -11),
                fontsize=8.5, color=MUTED)
    ax.set_title("Entregas a tiempo por mes", loc="left", pad=12)
    ax.set_ylabel("% de pedidos entregados en fecha")
    ax.set_ylim(60, 100)
    label_months(ax, series.index)

    worst = series.idxmin()
    ax.annotate(f"{series[worst]:.0f}%",
                (series.index.get_loc(worst), series[worst]),
                textcoords="offset points", xytext=(0, -14), ha="center",
                fontsize=9, fontweight="bold", color=INK)

    fig.tight_layout()
    fig.savefig("figures/01_entregas_a_tiempo.png", bbox_inches="tight")
    plt.close(fig)


def plot_lead_time_stages(df: pd.DataFrame) -> None:
    """
    Average lead time split into its three stages.

    The stages add up to the total, so the chart shows where the time is
    spent rather than three unrelated metrics.
    """
    stages = df.groupby("month")[["payment_days", "seller_days", "transit_days"]].mean()
    names = ["Aprobación del pago", "Preparación del vendedor", "Tránsito del correo"]
    colors = [AQUA, ORANGE, BLUE]

    fig, ax = plt.subplots(figsize=(9.5, 4.4))
    positions = range(len(stages))
    bottom = pd.Series(0.0, index=stages.index)
    for column, name, color in zip(stages.columns, names, colors):
        ax.bar(positions, stages[column], bottom=bottom, color=color, label=name,
               width=0.72, edgecolor=SURFACE, linewidth=1.2)
        bottom += stages[column]

    ax.set_title("Lead time promedio por etapa", loc="left", pad=12)
    ax.set_ylabel("días")
    ax.grid(axis="x", visible=False)
    label_months(ax, stages.index)
    ax.legend(frameon=False, fontsize=9, labelcolor=INK_2, loc="upper right")

    fig.tight_layout()
    fig.savefig("figures/02_lead_time_etapas.png", bbox_inches="tight")
    plt.close(fig)


def plot_delivery_time_by_state(df: pd.DataFrame) -> None:
    top_states = df["customer_state"].value_counts().head(10).index
    grouped = (df[df["customer_state"].isin(top_states)]
               .groupby("customer_state")
               .agg(days=("total_days", "mean"), orders=("order_id", "count"))
               .sort_values("days"))

    fig, ax = plt.subplots(figsize=(9, 5))
    bars = ax.barh(grouped.index, grouped["days"], color=BLUE, height=0.62)
    ax.set_title("Tiempo de entrega promedio — 10 estados con más pedidos",
                 loc="left", pad=14)
    ax.set_xlabel("días desde la compra hasta la entrega")
    ax.grid(axis="y", visible=False)
    for bar, (days, orders) in zip(bars, grouped.itertuples(index=False)):
        ax.annotate(f"{days:.1f} d  ·  {orders:,} pedidos",
                    (bar.get_width(), bar.get_y() + bar.get_height() / 2),
                    textcoords="offset points", xytext=(5, 0),
                    va="center", fontsize=8.5, color=INK_2)
    ax.set_xlim(0, grouped["days"].max() * 1.28)

    fig.tight_layout()
    fig.savefig("figures/03_tiempo_por_estado.png", bbox_inches="tight")
    plt.close(fig)


def plot_promise_vs_actual(df: pd.DataFrame) -> None:
    series = df.groupby("month")[["promised_days", "total_days"]].mean()

    fig, ax = plt.subplots(figsize=(9.5, 4.4))
    positions = range(len(series))
    ax.plot(positions, series["promised_days"], color=ORANGE, linewidth=2,
            marker="o", markersize=4, label="Fecha prometida")
    ax.plot(positions, series["total_days"], color=BLUE, linewidth=2,
            marker="o", markersize=4, label="Entrega real")
    ax.fill_between(positions, series["total_days"], series["promised_days"],
                    color=ORANGE, alpha=0.08)

    ax.set_title("Promesa de entrega vs. entrega real", loc="left", pad=12)
    ax.set_ylabel("días promedio desde la compra")
    ax.set_ylim(bottom=0)
    label_months(ax, series.index)
    ax.legend(frameon=False, fontsize=9, labelcolor=INK_2)

    fig.tight_layout()
    fig.savefig("figures/04_promesa_vs_real.png", bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    Path("figures").mkdir(exist_ok=True)
    df = load_data()
    print(f"Orders analysed: {len(df):,} | "
          f"window: {df['month'].min()} to {df['month'].max()} | "
          f"on time: {df['on_time'].mean():.1%} | "
          f"mean lead time: {df['total_days'].mean():.1f} days")

    plot_on_time_delivery(df)
    plot_lead_time_stages(df)
    plot_delivery_time_by_state(df)
    plot_promise_vs_actual(df)
    print("Figures written to figures/")


if __name__ == "__main__":
    main()
