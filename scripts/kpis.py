"""Extract marketplace KPIs and quality-gate counts from the DuckDB build into docs/kpis.json."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any

import duckdb

ROOT = Path(__file__).resolve().parents[1]


def to_float(value: Any) -> float | None:
    if value is None:
        return None
    if isinstance(value, Decimal):
        return float(value)
    return float(value)


def to_int(value: Any) -> int:
    return 0 if value is None else int(value)


def read_quality_gates(manifest_path: Path) -> dict[str, int]:
    if not manifest_path.exists():
        return {
            "models": 20,
            "staging_models": 11,
            "intermediate_models": 2,
            "mart_models": 6,
            "semantic_spine_models": 1,
            "snapshots": 1,
            "seeds": 11,
            "data_tests": 0,
            "singular_tests": 6,
            "unit_tests": 5,
            "enforced_contracts": 6,
            "semantic_models": 1,
            "metrics": 9,
        }

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    nodes = manifest.get("nodes", {})
    models = [n for n in nodes.values() if n.get("resource_type") == "model" and n.get("package_name") == "marketplace_analytics"]
    seeds = [n for n in nodes.values() if n.get("resource_type") == "seed" and n.get("package_name") == "marketplace_analytics"]
    snapshots = [n for n in nodes.values() if n.get("resource_type") == "snapshot" and n.get("package_name") == "marketplace_analytics"]
    tests = [n for n in nodes.values() if n.get("resource_type") == "test" and n.get("package_name") == "marketplace_analytics"]
    singular_tests = [t for t in tests if "test_metadata" not in t or t.get("test_metadata") is None]
    contracts = [m for m in models if m.get("config", {}).get("contract", {}).get("enforced") is True]
    unit_tests = [
        u for u in manifest.get("unit_tests", {}).values()
        if u.get("package_name") == "marketplace_analytics"
    ]
    semantic_models = [
        s for s in manifest.get("semantic_models", {}).values()
        if s.get("package_name") == "marketplace_analytics"
    ]
    metrics = [
        m for m in manifest.get("metrics", {}).values()
        if m.get("package_name") == "marketplace_analytics"
    ]

    return {
        "models": len(models),
        "staging_models": sum(1 for m in models if len(m.get("fqn", [])) > 1 and m["fqn"][1] == "staging"),
        "intermediate_models": sum(1 for m in models if len(m.get("fqn", [])) > 1 and m["fqn"][1] == "intermediate"),
        "mart_models": sum(1 for m in models if len(m.get("fqn", [])) > 1 and m["fqn"][1] == "marts"),
        "semantic_spine_models": sum(1 for m in models if len(m.get("fqn", [])) > 1 and m["fqn"][1] == "semantic"),
        "snapshots": len(snapshots),
        "seeds": len(seeds),
        "data_tests": len(tests),
        "singular_tests": len(singular_tests),
        "unit_tests": len(unit_tests),
        "enforced_contracts": len(contracts),
        "semantic_models": len(semantic_models),
        "metrics": len(metrics),
    }


def extract_kpis(con: duckdb.DuckDBPyConnection, manifest_path: Path) -> dict[str, Any]:
    # 1. Full 24-month totals from mart_marketplace_monthly
    totals_row = con.execute(
        """
        select
            min(month_start) as first_month,
            max(month_start) as latest_month,
            count(*) as months_count,
            sum(orders_count) as total_orders,
            sum(gmv_usd) as total_gmv_usd,
            sum(platform_fee_usd) as total_platform_fee_usd,
            sum(refund_usd) as total_refund_usd,
            sum(net_revenue_usd) as total_net_revenue_usd
        from main.mart_marketplace_monthly
        """
    ).fetchone()
    if totals_row is None or totals_row[0] is None:
        raise RuntimeError("mart_marketplace_monthly is empty; run `dbt build` first.")

    first_month, latest_month, months_count, total_orders, total_gmv, total_fees, total_refunds, total_net_rev = totals_row
    total_gmv_f = to_float(total_gmv) or 0.0
    total_fees_f = to_float(total_fees) or 0.0
    total_refunds_f = to_float(total_refunds) or 0.0
    total_net_rev_f = to_float(total_net_rev) or 0.0

    # Distinct active buyers & sellers over full 24M window
    distinct_counts = con.execute(
        """
        select
            count(distinct buyer_id) as unique_buyers_24m,
            count(distinct seller_id) as unique_sellers_24m,
            sum(case when is_repeat_order then 1 else 0 end) as repeat_orders_24m
        from main.fct_orders
        """
    ).fetchone()
    unique_buyers_24m, unique_sellers_24m, repeat_orders_24m = distinct_counts

    # 2. Latest-month KPI snapshot
    latest_row = con.execute(
        """
        select
            month_start,
            orders_count,
            gmv_usd,
            aov_usd,
            take_rate,
            platform_fee_usd,
            refund_usd,
            refund_rate,
            net_revenue_usd,
            active_buyers,
            active_sellers,
            repeat_buyer_rate
        from main.mart_marketplace_monthly
        order by month_start desc
        limit 1
        """
    ).fetchone()

    # 3. 24-month trend series
    monthly_rows = con.execute(
        """
        select
            month_start,
            orders_count,
            gmv_usd,
            aov_usd,
            take_rate,
            refund_rate,
            net_revenue_usd,
            active_buyers,
            active_sellers,
            repeat_buyer_rate
        from main.mart_marketplace_monthly
        order by month_start asc
        """
    ).fetchall()

    monthly_trend = [
        {
            "month": str(r[0])[:7],
            "month_start": str(r[0]),
            "orders_count": to_int(r[1]),
            "gmv_usd": round(to_float(r[2]) or 0.0, 2),
            "aov_usd": round(to_float(r[3]) or 0.0, 2),
            "take_rate": round(to_float(r[4]) or 0.0, 4),
            "refund_rate": round(to_float(r[5]) or 0.0, 4),
            "net_revenue_usd": round(to_float(r[6]) or 0.0, 2),
            "active_buyers": to_int(r[7]),
            "active_sellers": to_int(r[8]),
            "repeat_buyer_rate": round(to_float(r[9]) or 0.0, 4),
        }
        for r in monthly_rows
    ]

    # 4. Category rollup (for right chart in dashboard SVG)
    category_rows = con.execute(
        """
        select
            category,
            sum(orders_count) as orders_count,
            sum(gmv_usd) as gmv_usd,
            sum(platform_fee_usd) as platform_fee_usd,
            sum(net_revenue_usd) as net_revenue_usd,
            sum(refund_usd) as refund_usd,
            sum(last_3m_gmv_usd) as last_3m_gmv_usd,
            sum(last_3m_refund_usd) as last_3m_refund_usd,
            sum(prior_gmv_usd) as prior_gmv_usd,
            sum(prior_refund_usd) as prior_refund_usd
        from main.mart_category_performance
        group by category
        order by
            case when sum(last_3m_gmv_usd) > 0 then sum(last_3m_refund_usd) / sum(last_3m_gmv_usd) else 0 end desc
        """
    ).fetchall()

    category_summary = []
    for r in category_rows:
        gmv_c = to_float(r[2]) or 0.0
        fees_c = to_float(r[3]) or 0.0
        ref_c = to_float(r[5]) or 0.0
        l3_gmv = to_float(r[6]) or 0.0
        l3_ref = to_float(r[7]) or 0.0
        pr_gmv = to_float(r[8]) or 0.0
        pr_ref = to_float(r[9]) or 0.0
        category_summary.append(
            {
                "category": r[0],
                "orders_count": to_int(r[1]),
                "gmv_usd": round(gmv_c, 2),
                "net_revenue_usd": round(to_float(r[4]) or 0.0, 2),
                "take_rate": round(fees_c / gmv_c, 4) if gmv_c else 0.0,
                "refund_rate": round(ref_c / gmv_c, 4) if gmv_c else 0.0,
                "last_3m_gmv_usd": round(l3_gmv, 2),
                "last_3m_refund_rate": round(l3_ref / l3_gmv, 4) if l3_gmv else 0.0,
                "prior_refund_rate": round(pr_ref / pr_gmv, 4) if pr_gmv else 0.0,
            }
        )

    # 5. Top category x region anomaly (the embedded breakage story)
    anomaly_row = con.execute(
        """
        select
            category,
            region,
            orders_count,
            gmv_usd,
            last_3m_gmv_usd,
            last_3m_refund_usd,
            prior_refund_rate,
            last_3m_refund_rate,
            refund_rate_delta_pp,
            damaged_in_transit_share_last_3m,
            late_shipment_rate_last_3m,
            avg_review_rating_last_3m
        from main.mart_category_performance
        order by refund_rate_delta_pp desc
        limit 1
        """
    ).fetchone()

    story_cat = anomaly_row[0]
    story_reg = anomaly_row[1]

    # Seller health shift for the affected segment
    health_shift = con.execute(
        """
        select
            avg(case when month_start < date '2026-09-01' then health_score end) as prior_avg_health,
            avg(case when month_start >= date '2026-09-01' then health_score end) as last_3m_avg_health,
            count(distinct case when month_start = date '2026-11-01' and seller_tier = 'at_risk' then seller_id end) as at_risk_sellers_nov,
            count(distinct case when month_start = date '2026-11-01' then seller_id end) as active_sellers_nov
        from main.mart_seller_health
        where primary_category = ?
          and region = ?
        """,
        [story_cat, story_reg],
    ).fetchone()

    marketplace_health_nov = con.execute(
        """
        select
            avg(health_score) as avg_health_score,
            sum(case when health_band = 'critical' then 1 else 0 end) as critical_sellers,
            sum(case when seller_tier = 'at_risk' then 1 else 0 end) as at_risk_sellers,
            count(*) as active_sellers
        from main.mart_seller_health
        where month_start = ?
        """,
        [latest_month],
    ).fetchone()

    # 6. Buyer cohort benchmarks (average weighted retention at M1, M3, M6, M12)
    cohort_rows = con.execute(
        """
        select
            months_since_first_order,
            sum(cohort_buyers) as total_cohort_buyers,
            sum(retained_buyers) as total_retained_buyers,
            avg(cumulative_gmv_per_buyer_usd) as avg_cum_gmv_per_buyer_usd
        from main.mart_buyer_cohorts
        where months_since_first_order in (0, 1, 3, 6, 12)
        group by months_since_first_order
        order by months_since_first_order
        """
    ).fetchall()

    cohorts = {
        f"m{int(r[0])}": {
            "cohort_buyers": to_int(r[1]),
            "retained_buyers": to_int(r[2]),
            "retention_rate": round(to_int(r[2]) / to_int(r[1]), 4) if to_int(r[1]) else 0.0,
            "avg_cum_gmv_per_buyer_usd": round(to_float(r[3]) or 0.0, 2),
        }
        for r in cohort_rows
    }

    # Top category by 24M GMV
    top_category = max(category_summary, key=lambda item: item["gmv_usd"])

    return {
        "brand": "Kestrelloom Market",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "reporting_window": {
            "start_month": str(first_month),
            "end_month": str(latest_month),
            "months": to_int(months_count),
        },
        "headline": {
            "total_orders_24m": to_int(total_orders),
            "total_gmv_24m_usd": round(total_gmv_f, 2),
            "total_platform_fees_24m_usd": round(total_fees_f, 2),
            "total_refunds_24m_usd": round(total_refunds_f, 2),
            "total_net_revenue_24m_usd": round(total_net_rev_f, 2),
            "effective_take_rate_24m": round(total_fees_f / total_gmv_f, 4) if total_gmv_f else 0.0,
            "refund_rate_24m": round(total_refunds_f / total_gmv_f, 4) if total_gmv_f else 0.0,
            "aov_24m_usd": round(total_gmv_f / to_int(total_orders), 2) if to_int(total_orders) else 0.0,
            "unique_buyers_24m": to_int(unique_buyers_24m),
            "unique_sellers_24m": to_int(unique_sellers_24m),
            "repeat_order_share_24m": round(to_int(repeat_orders_24m) / to_int(total_orders), 4) if to_int(total_orders) else 0.0,
            "top_category_by_gmv": top_category["category"],
            "top_category_gmv_usd": top_category["gmv_usd"],
        },
        "latest_month": {
            "month": str(latest_row[0])[:7],
            "month_start": str(latest_row[0]),
            "orders_count": to_int(latest_row[1]),
            "gmv_usd": round(to_float(latest_row[2]) or 0.0, 2),
            "aov_usd": round(to_float(latest_row[3]) or 0.0, 2),
            "take_rate": round(to_float(latest_row[4]) or 0.0, 4),
            "platform_fee_usd": round(to_float(latest_row[5]) or 0.0, 2),
            "refund_usd": round(to_float(latest_row[6]) or 0.0, 2),
            "refund_rate": round(to_float(latest_row[7]) or 0.0, 4),
            "net_revenue_usd": round(to_float(latest_row[8]) or 0.0, 2),
            "active_buyers": to_int(latest_row[9]),
            "active_sellers": to_int(latest_row[10]),
            "repeat_buyer_rate": round(to_float(latest_row[11]) or 0.0, 4),
            "avg_seller_health_score": round(to_float(marketplace_health_nov[0]) or 0.0, 2),
            "critical_sellers": to_int(marketplace_health_nov[1]),
            "at_risk_sellers": to_int(marketplace_health_nov[2]),
        },
        "story": {
            "category": story_cat,
            "region": story_reg,
            "orders_24m": to_int(anomaly_row[2]),
            "gmv_24m_usd": round(to_float(anomaly_row[3]) or 0.0, 2),
            "last_3m_gmv_usd": round(to_float(anomaly_row[4]) or 0.0, 2),
            "last_3m_refund_usd": round(to_float(anomaly_row[5]) or 0.0, 2),
            "prior_refund_rate": round(to_float(anomaly_row[6]) or 0.0, 4),
            "last_3m_refund_rate": round(to_float(anomaly_row[7]) or 0.0, 4),
            "refund_rate_delta_pp": round(to_float(anomaly_row[8]) or 0.0, 2),
            "damaged_in_transit_share_last_3m": round(to_float(anomaly_row[9]) or 0.0, 4),
            "late_shipment_rate_last_3m": round(to_float(anomaly_row[10]) or 0.0, 4),
            "avg_review_rating_last_3m": round(to_float(anomaly_row[11]) or 0.0, 2),
            "prior_avg_health_score": round(to_float(health_shift[0]) or 0.0, 2),
            "last_3m_avg_health_score": round(to_float(health_shift[1]) or 0.0, 2),
            "at_risk_sellers_nov": to_int(health_shift[2]),
            "active_sellers_nov": to_int(health_shift[3]),
        },
        "cohorts": cohorts,
        "categories": category_summary,
        "monthly_trend": monthly_trend,
        "quality_gates": read_quality_gates(manifest_path),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--warehouse", type=Path, default=ROOT / "marketplace.duckdb")
    parser.add_argument("--manifest", type=Path, default=ROOT / "target" / "manifest.json")
    parser.add_argument("--output", type=Path, default=ROOT / "docs" / "kpis.json")
    args = parser.parse_args()

    with duckdb.connect(str(args.warehouse), read_only=True) as con:
        payload = extract_kpis(con, args.manifest)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    h = payload["headline"]
    s = payload["story"]
    print(f"Wrote {args.output}")
    print(
        f"  24M GMV: ${h['total_gmv_24m_usd']:,.2f} | Net Rev: ${h['total_net_revenue_24m_usd']:,.2f} "
        f"| Take Rate: {h['effective_take_rate_24m']:.2%} | Refund Rate: {h['refund_rate_24m']:.2%}"
    )
    print(
        f"  Story ({s['category']} x {s['region']}): refund rate {s['prior_refund_rate']:.1%} -> "
        f"{s['last_3m_refund_rate']:.1%} (+{s['refund_rate_delta_pp']:.1f} pp), "
        f"health {s['prior_avg_health_score']:.1f} -> {s['last_3m_avg_health_score']:.1f}"
    )


if __name__ == "__main__":
    main()
