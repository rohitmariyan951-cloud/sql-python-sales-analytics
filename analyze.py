"""Run SQL analytics queries against data/sales.db and generate REPORT.md + dashboard.html."""

from __future__ import annotations

import html
import sqlite3
from pathlib import Path

from generate_data import DB_PATH, generate_orders, save_outputs

BASE_DIR = Path(__file__).resolve().parent
REPORT_PATH = BASE_DIR / "REPORT.md"
DASHBOARD_PATH = BASE_DIR / "dashboard.html"


def ensure_db() -> None:
    if not DB_PATH.exists():
        save_outputs(generate_orders(count=500, seed=42))


def fmt_inr(value: float) -> str:
    return f"INR {value:,.2f}"


def svg_bar_chart(title: str, rows: list[tuple[str, float]], color: str = "#2f7fd4") -> str:
    max_val = max((v for _, v in rows), default=1.0)
    items = []
    for label, value in rows:
        pct = 0 if max_val == 0 else (value / max_val) * 100
        items.append(
            f"""
            <div class="bar-row">
              <span class="bar-label">{html.escape(label)}</span>
              <div class="bar-track"><div class="bar-fill" style="width:{pct:.1f}%;background:{color};"></div></div>
              <span class="bar-val">{fmt_inr(value)}</span>
            </div>"""
        )
    return f'<section class="card"><h2>{html.escape(title)}</h2>{"".join(items)}</section>'


def run_analysis() -> None:
    ensure_db()
    with sqlite3.connect(DB_PATH) as conn:
        kpi = conn.execute(
            """
            SELECT
                COUNT(*),
                SUM(CASE WHEN status = 'Completed' THEN 1 ELSE 0 END),
                ROUND(SUM(CASE WHEN status = 'Completed' THEN total_amount ELSE 0 END), 2),
                ROUND(AVG(CASE WHEN status = 'Completed' THEN total_amount END), 2),
                ROUND(100.0 * SUM(CASE WHEN status = 'Returned' THEN 1 ELSE 0 END) / COUNT(*), 2)
            FROM orders
            """
        ).fetchone()

        categories = conn.execute(
            """
            SELECT category, COUNT(*), SUM(quantity), ROUND(SUM(total_amount), 2)
            FROM orders WHERE status = 'Completed'
            GROUP BY category ORDER BY 4 DESC
            """
        ).fetchall()

        monthly = conn.execute(
            """
            SELECT SUBSTR(order_date, 1, 7), ROUND(SUM(total_amount), 2)
            FROM orders WHERE status = 'Completed'
            GROUP BY 1 ORDER BY 1
            """
        ).fetchall()

        cities = conn.execute(
            """
            SELECT city, ROUND(SUM(total_amount), 2)
            FROM orders WHERE status = 'Completed'
            GROUP BY city ORDER BY 2 DESC
            """
        ).fetchall()

        top_customers = conn.execute(
            """
            SELECT customer_id, COUNT(*), ROUND(SUM(total_amount), 2)
            FROM orders WHERE status = 'Completed'
            GROUP BY customer_id ORDER BY 3 DESC LIMIT 5
            """
        ).fetchall()

    total_orders, completed_orders, net_rev, aov, return_rate = kpi

    md_lines = [
        "# Retail Sales Analytics Report (Synthetic Demo Data)",
        "",
        "> Generated automatically by `python3 analyze.py` from `data/sales.db`.",
        "",
        "## Executive KPIs",
        f"- **Total Orders:** {total_orders}",
        f"- **Completed Orders:** {completed_orders}",
        f"- **Net Revenue:** {fmt_inr(net_rev)}",
        f"- **Average Order Value:** {fmt_inr(aov)}",
        f"- **Return Rate:** {return_rate}%",
        "",
        "## Revenue by Category",
        "| Category | Orders | Units | Revenue |",
        "| :--- | ---: | ---: | ---: |",
    ]
    for cat, orders, units, rev in categories:
        md_lines.append(f"| {cat} | {orders} | {units} | {fmt_inr(rev)} |")

    md_lines += [
        "",
        "## Top 5 Customers",
        "| Customer ID | Completed Orders | Total Spend |",
        "| :--- | ---: | ---: |",
    ]
    for cid, cnt, spend in top_customers:
        md_lines.append(f"| {cid} | {cnt} | {fmt_inr(spend)} |")

    md_lines += [
        "",
        "## Key Takeaways",
        f"- **{categories[0][0]}** generated the highest completed revenue ({fmt_inr(categories[0][3])}).",
        f"- **{cities[0][0]}** led city-level revenue ({fmt_inr(cities[0][1])}).",
        f"- Return rate sits at **{return_rate}%** across {total_orders} orders — tracking reasons by category is the next analytical step.",
    ]
    REPORT_PATH.write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    cat_chart = svg_bar_chart("Revenue by Category", [(c, r) for c, _, _, r in categories], "#2f7fd4")
    city_chart = svg_bar_chart("Revenue by City", [(c, r) for c, r in cities], "#0f9f7a")
    month_chart = svg_bar_chart("Monthly Revenue Trend (2026)", [(m, r) for m, r in monthly], "#475569")

    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Retail Sales Analytics Dashboard — Rohit Marian</title>
  <style>
    body {{ margin:0; font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif; background:#f8fafc; color:#0f172a; padding:2rem 1rem; }}
    .wrap {{ max-width:960px; margin:0 auto; }}
    h1 {{ margin:0 0 0.3rem; font-size:1.7rem; letter-spacing:-0.02em; }}
    .sub {{ margin:0 0 1.5rem; color:#64748b; font-size:0.9rem; }}
    .kpis {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(170px,1fr)); gap:0.85rem; margin-bottom:1.25rem; }}
    .kpi {{ background:#fff; border:1px solid #e2e8f0; border-radius:12px; padding:1rem; }}
    .kpi small {{ color:#64748b; text-transform:uppercase; letter-spacing:0.06em; font-size:0.7rem; }}
    .kpi strong {{ display:block; font-size:1.2rem; margin-top:0.25rem; }}
    .card {{ background:#fff; border:1px solid #e2e8f0; border-radius:12px; padding:1.2rem; margin-bottom:1rem; }}
    .card h2 {{ margin:0 0 0.9rem; font-size:1rem; }}
    .bar-row {{ display:grid; grid-template-columns:135px 1fr 125px; gap:0.7rem; align-items:center; margin-bottom:0.55rem; font-size:0.85rem; }}
    .bar-track {{ height:10px; background:#e2e8f0; border-radius:999px; overflow:hidden; }}
    .bar-fill {{ height:100%; border-radius:999px; }}
    .bar-val {{ text-align:right; font-variant-numeric:tabular-nums; color:#334155; }}
    .foot {{ color:#64748b; font-size:0.78rem; margin-top:1rem; }}
  </style>
</head>
<body>
  <div class="wrap">
    <h1>Retail Sales Analytics Dashboard</h1>
    <p class="sub">Synthetic demo dataset (500 orders) · SQLite + Python · Built by Rohit Marian</p>
    <div class="kpis">
      <div class="kpi"><small>Total Orders</small><strong>{total_orders}</strong></div>
      <div class="kpi"><small>Completed</small><strong>{completed_orders}</strong></div>
      <div class="kpi"><small>Net Revenue</small><strong>{fmt_inr(net_rev)}</strong></div>
      <div class="kpi"><small>Avg Order Value</small><strong>{fmt_inr(aov)}</strong></div>
      <div class="kpi"><small>Return Rate</small><strong>{return_rate}%</strong></div>
    </div>
    {cat_chart}
    {city_chart}
    {month_chart}
    <p class="foot">Zero external dependencies · Regenerate anytime with <code>python3 analyze.py</code>.</p>
  </div>
</body>
</html>
"""
    DASHBOARD_PATH.write_text(html_doc, encoding="utf-8")
    print(f"Report written -> {REPORT_PATH.name}")
    print(f"Dashboard written -> {DASHBOARD_PATH.name}")
    print(f"Net Revenue: {fmt_inr(net_rev)} | Completed: {completed_orders}/{total_orders} | Return Rate: {return_rate}%")


if __name__ == "__main__":
    run_analysis()
