"""Deterministic synthetic data generator for Kestrelloom Market.

Generates 24 months (2024-12-01 through 2026-11-30) of two-sided handmade-goods
marketplace data into seeds/*.csv (~100k rows total) using random.Random(seed).
"""

from __future__ import annotations

import argparse
import calendar
import csv
import random
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path

REGIONS = ("northeast", "midwest", "south", "west")

CATEGORIES = (
    "ceramics",
    "textiles",
    "woodwork",
    "jewelry",
    "leathercraft",
    "paper_goods",
    "glassware",
    "home_decor",
)

ACQUISITION_CHANNELS = ("organic", "instagram", "pinterest", "referral", "newsletter")
ACQUISITION_WEIGHTS = (0.34, 0.24, 0.20, 0.12, 0.10)

CARRIERS = ("usps", "ups", "fedex", "regional_parcel")

# Category config: (min_cents, max_cents, order_weight, base_refund_rate)
CATEGORY_CONFIG: dict[str, tuple[int, int, float, float]] = {
    "ceramics": (3800, 14500, 1.35, 0.042),
    "textiles": (3200, 13000, 1.05, 0.036),
    "woodwork": (5500, 22000, 0.95, 0.032),
    "jewelry": (4500, 19500, 1.15, 0.038),
    "leathercraft": (4800, 18500, 0.90, 0.030),
    "paper_goods": (1400, 4500, 1.05, 0.028),
    "glassware": (4000, 16000, 0.85, 0.045),
    "home_decor": (3500, 15500, 1.00, 0.035),
}

# Effective-dated fee schedule: two non-overlapping intervals per category
FEE_SCHEDULE_ROWS: list[tuple[str, str, str, str, str]] = [
    ("FEE-001", "ceramics", "0.1200", "2024-01-01", "2025-12-31"),
    ("FEE-002", "ceramics", "0.1300", "2026-01-01", ""),
    ("FEE-003", "textiles", "0.1000", "2024-01-01", "2025-12-31"),
    ("FEE-004", "textiles", "0.1100", "2026-01-01", ""),
    ("FEE-005", "woodwork", "0.1100", "2024-01-01", "2026-06-30"),
    ("FEE-006", "woodwork", "0.1150", "2026-07-01", ""),
    ("FEE-007", "jewelry", "0.1400", "2024-01-01", "2025-06-30"),
    ("FEE-008", "jewelry", "0.1500", "2025-07-01", ""),
    ("FEE-009", "leathercraft", "0.1150", "2024-01-01", "2025-12-31"),
    ("FEE-010", "leathercraft", "0.1250", "2026-01-01", ""),
    ("FEE-011", "paper_goods", "0.0900", "2024-01-01", "2025-09-30"),
    ("FEE-012", "paper_goods", "0.1000", "2025-10-01", ""),
    ("FEE-013", "glassware", "0.1250", "2024-01-01", "2025-12-31"),
    ("FEE-014", "glassware", "0.1350", "2026-01-01", ""),
    ("FEE-015", "home_decor", "0.1050", "2024-01-01", "2025-06-30"),
    ("FEE-016", "home_decor", "0.1150", "2025-07-01", ""),
]

SHOP_PREFIXES = (
    "Alder", "Birch", "Cedar", "Clover", "Copper", "Drift", "Ember", "Fennel",
    "Fern", "Flint", "Grove", "Harbor", "Hearth", "Hollow", "Indigo", "Juniper",
    "Kiln", "Lark", "Linen", "Loom", "Maple", "Meadow", "Moss", "Ochre",
    "Pebble", "Pine", "Quarry", "Reed", "Rowan", "Sage", "Slate", "Thistle",
)

SHOP_SUFFIXES: dict[str, tuple[str, ...]] = {
    "ceramics": ("Clayworks", "Pottery", "Stoneware", "Kiln"),
    "textiles": ("Weavery", "Loomworks", "Threads", "Textiles"),
    "woodwork": ("Joinery", "Woodcraft", "Timberworks", "Mill"),
    "jewelry": ("Metalsmith", "Bench", "Adornments", "Silverworks"),
    "leathercraft": ("Saddlery", "Tannery", "Leatherworks", "Hide"),
    "paper_goods": ("Press", "Bindery", "Stationery", "Paperworks"),
    "glassware": ("Glassworks", "Blowery", "Vitreous", "Foundry"),
    "home_decor": ("Atelier", "Homeworks", "Objects", "Studio"),
}

ITEM_ADJECTIVES = (
    "Hand-Thrown", "Small-Batch", "Woven", "Carved", "Burnished",
    "Glazed", "Stamped", "Loom-Spun", "Wheel-Formed", "Hand-Stitched",
    "Botanical", "Heirloom", "Raw-Edge", "Speckled", "Matte", "Hammered",
)

ITEM_NOUNS: dict[str, tuple[str, ...]] = {
    "ceramics": ("Pour-Over Mug", "Serving Bowl", "Pitcher", "Bud Vase", "Dinner Plate", "Tea Tumbler"),
    "textiles": ("Throw Blanket", "Table Runner", "Linen Apron", "Cushion Cover", "Woven Scarf", "Wall Hanging"),
    "woodwork": ("Cutting Board", "Serving Tray", "Spice Mill", "Bookends", "Salad Bowl", "Candle Holder"),
    "jewelry": ("Signet Ring", "Drop Earrings", "Cuff Bracelet", "Pendant Necklace", "Hoop Earrings", "Bar Pin"),
    "leathercraft": ("Card Wallet", "Journal Cover", "Tote Bag", "Key Fob", "Belt", "Valet Tray"),
    "paper_goods": ("Letterpress Set", "Linen Notebook", "Botanical Print", "Desk Calendar", "Greeting Pack", "Bookmark"),
    "glassware": ("Tumbler Pair", "Carafe", "Oil Cruet", "Votive Holder", "Stemless Glass", "Decanter"),
    "home_decor": ("Brass Sconce", "Incense Burner", "Planter Pot", "Woven Basket", "Mirror Frame", "Bookstand"),
}

REPORTING_START = date(2024, 12, 1)
REPORTING_END = date(2026, 11, 30)
REPORTING_END_TS = datetime(2026, 11, 30, 23, 59, 59)
STORY_START = datetime(2026, 9, 1, 0, 0, 0)


@dataclass
class SellerRecord:
    seller_id: str
    shop_name: str
    region: str
    primary_category: str
    current_tier: str
    avg_response_hours: float
    joined_at: datetime
    tier_updated_at: datetime
    is_story_seller: bool


@dataclass
class ListingRecord:
    listing_id: str
    seller_id: str
    category: str
    title: str
    unit_price_cents: int
    created_at: datetime
    is_active: bool


@dataclass
class BuyerRecord:
    buyer_id: str
    region: str
    acquisition_channel: str
    created_at: datetime


def fmt_ts(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def iter_months(start: date, count: int) -> list[tuple[int, int]]:
    months: list[tuple[int, int]] = []
    year, month = start.year, start.month
    for _ in range(count):
        months.append((year, month))
        month += 1
        if month == 13:
            month = 1
            year += 1
    return months


def random_dt_between(rng: random.Random, start: datetime, end: datetime) -> datetime:
    span = max(int((end - start).total_seconds()), 1)
    return start + timedelta(seconds=rng.randint(0, span))


def write_csv(path: Path, header: list[str], rows: list[list[object]]) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        writer.writerows(rows)
    return len(rows)


def build_sellers_and_tiers(
    rng: random.Random,
) -> tuple[list[SellerRecord], list[list[object]]]:
    sellers: list[SellerRecord] = []
    tier_change_rows: list[list[object]] = []
    tier_seq = 1
    seller_seq = 1

    for region in REGIONS:
        for category in CATEGORIES:
            suffixes = SHOP_SUFFIXES[category]
            for idx in range(8):
                seller_id = f"SLR-{seller_seq:04d}"
                prefix = SHOP_PREFIXES[(seller_seq * 7 + idx * 3) % len(SHOP_PREFIXES)]
                suffix = suffixes[idx % len(suffixes)]
                shop_name = f"{prefix} {suffix} #{seller_seq:03d}"

                if rng.random() < 0.80:
                    joined_at = random_dt_between(
                        rng,
                        datetime(2024, 6, 1, 9, 0, 0),
                        datetime(2024, 11, 25, 18, 0, 0),
                    )
                else:
                    joined_at = random_dt_between(
                        rng,
                        datetime(2024, 12, 5, 9, 0, 0),
                        datetime(2025, 6, 15, 18, 0, 0),
                    )

                is_story_seller = region == "midwest" and category == "ceramics"

                # Build realistic strictly-ordered tier history
                events: list[tuple[datetime, str, str]] = [
                    (joined_at, "new", "onboarding")
                ]

                promo_ts = joined_at + timedelta(days=rng.randint(60, 115), hours=rng.randint(1, 12))
                if promo_ts < datetime(2026, 8, 15):
                    events.append((promo_ts, "standard", "quarterly_promotion"))

                    star_prob = 0.65 if is_story_seller else 0.44
                    if rng.random() < star_prob:
                        star_ts = promo_ts + timedelta(days=rng.randint(110, 230), hours=rng.randint(1, 12))
                        if star_ts < datetime(2026, 8, 25):
                            events.append((star_ts, "star", "performance_review"))

                    if is_story_seller and idx < 6:
                        # Six of eight Midwest ceramics studios downgraded during breakage spike
                        down_ts = random_dt_between(
                            rng,
                            datetime(2026, 10, 5, 10, 0, 0),
                            datetime(2026, 11, 12, 17, 0, 0),
                        )
                        events.append((down_ts, "at_risk", "refund_spike_downgrade"))
                    elif not is_story_seller and rng.random() < 0.08:
                        dip_ts = random_dt_between(
                            rng,
                            max(events[-1][0] + timedelta(days=30), datetime(2025, 6, 1)),
                            datetime(2026, 9, 20),
                        )
                        if dip_ts > events[-1][0]:
                            events.append((dip_ts, "at_risk", "sla_breach"))
                            if rng.random() < 0.55:
                                rec_ts = dip_ts + timedelta(days=rng.randint(45, 90))
                                if rec_ts <= datetime(2026, 11, 15):
                                    events.append((rec_ts, "standard", "performance_review"))

                # Guarantee strictly increasing timestamps
                cleaned_events: list[tuple[datetime, str, str]] = []
                for ts, tier, reason in sorted(events, key=lambda item: item[0]):
                    if cleaned_events and ts <= cleaned_events[-1][0]:
                        ts = cleaned_events[-1][0] + timedelta(hours=1)
                    if ts > REPORTING_END_TS:
                        ts = REPORTING_END_TS - timedelta(hours=1)
                    cleaned_events.append((ts, tier, reason))

                for ts, tier, reason in cleaned_events:
                    tier_change_rows.append(
                        [f"STC-{tier_seq:05d}", seller_id, tier, fmt_ts(ts), reason]
                    )
                    tier_seq += 1

                final_ts, final_tier, _ = cleaned_events[-1]
                if is_story_seller and idx < 6:
                    response_hours = round(rng.uniform(11.5, 17.5), 2)
                elif final_tier == "star":
                    response_hours = round(rng.uniform(1.6, 4.2), 2)
                elif final_tier == "at_risk":
                    response_hours = round(rng.uniform(9.5, 15.5), 2)
                else:
                    response_hours = round(rng.uniform(3.2, 7.8), 2)

                sellers.append(
                    SellerRecord(
                        seller_id=seller_id,
                        shop_name=shop_name,
                        region=region,
                        primary_category=category,
                        current_tier=final_tier,
                        avg_response_hours=response_hours,
                        joined_at=joined_at,
                        tier_updated_at=final_ts,
                        is_story_seller=is_story_seller,
                    )
                )
                seller_seq += 1

    return sellers, tier_change_rows


def build_listings(rng: random.Random, sellers: list[SellerRecord]) -> list[ListingRecord]:
    listings: list[ListingRecord] = []
    listing_seq = 1
    for seller in sellers:
        cat = seller.primary_category
        min_cents, max_cents, _, _ = CATEGORY_CONFIG[cat]
        nouns = ITEM_NOUNS[cat]
        for idx in range(6):
            listing_id = f"LST-{listing_seq:05d}"
            adj = ITEM_ADJECTIVES[(listing_seq * 5 + idx) % len(ITEM_ADJECTIVES)]
            noun = nouns[idx % len(nouns)]
            title = f"{adj} {noun}"
            # Round price to nearest $0.50 (50 cents) for clean marketplace pricing
            raw_price = rng.randint(min_cents // 50, max_cents // 50) * 50
            created_at = seller.joined_at + timedelta(hours=rng.randint(2, 96))
            if created_at > REPORTING_END_TS:
                created_at = seller.joined_at
            is_active = rng.random() < 0.92
            listings.append(
                ListingRecord(
                    listing_id=listing_id,
                    seller_id=seller.seller_id,
                    category=cat,
                    title=title,
                    unit_price_cents=raw_price,
                    created_at=created_at,
                    is_active=is_active,
                )
            )
            listing_seq += 1
    return listings


def build_buyers(rng: random.Random, months: list[tuple[int, int]], per_month: int = 230) -> list[BuyerRecord]:
    buyers: list[BuyerRecord] = []
    idx = 1
    # Pre-window seed buyers (480) + 230 new buyers created in each of the 24 months (= 6,000 total)
    for _ in range(480):
        created_at = random_dt_between(
            rng,
            datetime(2024, 9, 1, 8, 0, 0),
            datetime(2024, 11, 30, 20, 0, 0),
        )
        buyers.append(
            BuyerRecord(
                buyer_id=f"BYR-{idx:05d}",
                region=rng.choice(REGIONS),
                acquisition_channel=rng.choices(ACQUISITION_CHANNELS, weights=ACQUISITION_WEIGHTS, k=1)[0],
                created_at=created_at,
            )
        )
        idx += 1

    for year, month in months:
        for _ in range(per_month):
            created_at = random_dt_between(
                rng,
                datetime(year, month, 1, 6, 0, 0),
                datetime(year, month, 24, 20, 0, 0),
            )
            buyers.append(
                BuyerRecord(
                    buyer_id=f"BYR-{idx:05d}",
                    region=rng.choice(REGIONS),
                    acquisition_channel=rng.choices(ACQUISITION_CHANNELS, weights=ACQUISITION_WEIGHTS, k=1)[0],
                    created_at=created_at,
                )
            )
            idx += 1
    return buyers


def generate_dataset(seed: int, output_dir: Path) -> dict[str, int]:
    rng = random.Random(seed)

    months = iter_months(REPORTING_START, 24)

    sellers, tier_change_rows = build_sellers_and_tiers(rng)
    listings = build_listings(rng, sellers)
    buyers = build_buyers(rng, months=months, per_month=230)

    listings_by_seller: dict[str, list[ListingRecord]] = {}
    for listing in listings:
        listings_by_seller.setdefault(listing.seller_id, []).append(listing)

    order_rows: list[list[object]] = []
    order_item_rows: list[list[object]] = []
    payment_rows: list[list[object]] = []
    refund_rows: list[list[object]] = []
    shipment_rows: list[list[object]] = []
    review_rows: list[list[object]] = []

    order_seq = 1
    item_seq = 1
    payment_seq = 1
    refund_seq = 1
    shipment_seq = 1
    review_seq = 1

    # Track buyers who have already ordered so repeat orders create realistic cohorts
    prior_buyers: list[BuyerRecord] = []
    prior_buyer_ids: set[str] = set()

    for month_idx, (year, month) in enumerate(months):
        last_day = calendar.monthrange(year, month)[1]
        m_start = datetime(year, month, 1, 0, 0, 0)
        m_end = datetime(year, month, last_day, 23, 30, 0)

        # Gentle growth + Q4 holiday lift (Nov/Dec)
        seasonal = 1.20 if month in (11, 12) else (1.06 if month in (5, 10) else 0.96)
        base_orders = int((560 + month_idx * 13) * seasonal)

        eligible_sellers = [s for s in sellers if s.joined_at <= m_end - timedelta(days=5)]
        seller_weights = [
            CATEGORY_CONFIG[s.primary_category][2]
            * (1.18 if s.region == "midwest" and s.primary_category == "ceramics" else 1.0)
            for s in eligible_sellers
        ]

        eligible_new_buyers = [
            b for b in buyers
            if b.created_at <= m_end - timedelta(hours=2) and b.buyer_id not in prior_buyer_ids
        ]

        # Keep ~210-245 new-buyer first orders every month so all 24 cohorts are well-populated
        if month_idx == 0:
            repeat_share = 0.0
        else:
            target_new = min(len(eligible_new_buyers), rng.randint(205, 245))
            repeat_share = max(0.15, min(0.76, 1.0 - (target_new / max(base_orders, 1))))

        for _ in range(base_orders):
            use_repeat = bool(prior_buyers) and (
                not eligible_new_buyers or rng.random() < repeat_share
            )
            if use_repeat:
                # Slight recency bias toward buyers who ordered recently
                pool_len = len(prior_buyers)
                if rng.random() < 0.55 and pool_len > 200:
                    buyer = prior_buyers[rng.randint(pool_len - 200, pool_len - 1)]
                else:
                    buyer = rng.choice(prior_buyers)
            else:
                buyer = eligible_new_buyers.pop(rng.randrange(len(eligible_new_buyers)))
                prior_buyer_ids.add(buyer.buyer_id)
                prior_buyers.append(buyer)

            seller = rng.choices(eligible_sellers, weights=seller_weights, k=1)[0]
            earliest_ts = max(m_start, buyer.created_at + timedelta(minutes=15), seller.joined_at + timedelta(days=5))
            if earliest_ts >= m_end:
                earliest_ts = m_end - timedelta(minutes=30)
            order_created_at = random_dt_between(rng, earliest_ts, m_end)

            order_id = f"ORD-{order_seq:06d}"
            order_seq += 1

            seller_listings = listings_by_seller[seller.seller_id]
            num_items = rng.choices((1, 2, 3), weights=(0.60, 0.30, 0.10), k=1)[0]
            chosen_listings = rng.sample(seller_listings, k=min(num_items, len(seller_listings)))

            shipping_cents = rng.choice((495, 595, 695, 795, 895, 995))

            # Build line items
            this_order_items: list[tuple[str, ListingRecord, int, int]] = []
            order_gmv_cents = 0
            for listing in chosen_listings:
                qty = rng.choices((1, 2, 3), weights=(0.82, 0.14, 0.04), k=1)[0]
                item_gmv = listing.unit_price_cents * qty
                order_gmv_cents += item_gmv
                item_id = f"ITM-{item_seq:06d}"
                item_seq += 1
                this_order_items.append((item_id, listing, qty, item_gmv))
                order_item_rows.append(
                    [
                        item_id,
                        order_id,
                        listing.listing_id,
                        listing.category,
                        qty,
                        listing.unit_price_cents,
                    ]
                )

            # ~3% orders are cancelled on failed capture
            if rng.random() < 0.03:
                order_rows.append(
                    [order_id, buyer.buyer_id, seller.seller_id, fmt_ts(order_created_at), "cancelled", shipping_cents, "USD"]
                )
                payment_rows.append(
                    [
                        f"PAY-{payment_seq:06d}",
                        order_id,
                        "captured",
                        order_gmv_cents + shipping_cents,
                        "failed",
                        fmt_ts(order_created_at + timedelta(minutes=2)),
                    ]
                )
                payment_seq += 1
                continue

            # Settled captured payment
            payment_rows.append(
                [
                    f"PAY-{payment_seq:06d}",
                    order_id,
                    "captured",
                    order_gmv_cents + shipping_cents,
                    "settled",
                    fmt_ts(order_created_at + timedelta(minutes=2)),
                ]
            )
            payment_seq += 1

            # Determine story spike conditions (Midwest Ceramics in last 3 months)
            is_breakage_spike = seller.is_story_seller and order_created_at >= STORY_START

            # Shipment timing & carrier
            promised_ship_by = order_created_at + timedelta(days=3)
            late_prob = 0.24 if is_breakage_spike else (0.11 if seller.current_tier == "at_risk" else 0.05)
            is_late = rng.random() < late_prob

            if is_breakage_spike:
                carrier = rng.choices(CARRIERS, weights=(0.15, 0.15, 0.10, 0.60), k=1)[0]
            else:
                carrier = rng.choices(CARRIERS, weights=(0.40, 0.28, 0.22, 0.10), k=1)[0]

            if is_late:
                shipped_at = promised_ship_by + timedelta(hours=rng.randint(6, 72))
                delivered_at = shipped_at + timedelta(days=rng.randint(4, 8), hours=rng.randint(0, 18))
            else:
                shipped_at = order_created_at + timedelta(hours=rng.randint(8, 66))
                delivered_at = shipped_at + timedelta(days=rng.randint(2, 5), hours=rng.randint(0, 18))

            # Clamp timestamps for orders in late Nov 2026 so delivered_at stays clean
            if shipped_at > REPORTING_END_TS:
                shipped_at = max(order_created_at + timedelta(minutes=10), REPORTING_END_TS - timedelta(minutes=5))
            delivered_str = fmt_ts(delivered_at) if delivered_at <= REPORTING_END_TS else ""

            shipment_rows.append(
                [
                    f"SHP-{shipment_seq:06d}",
                    order_id,
                    carrier,
                    fmt_ts(promised_ship_by),
                    fmt_ts(shipped_at),
                    delivered_str,
                    "true" if is_late else "false",
                ]
            )
            shipment_seq += 1

            # Refund evaluation
            _, _, _, base_refund_rate = CATEGORY_CONFIG[seller.primary_category]
            if is_breakage_spike:
                order_refund_prob = 0.33
            elif is_late:
                order_refund_prob = base_refund_rate * 2.1
            else:
                order_refund_prob = base_refund_rate

            order_refund_cents = 0
            latest_refund_ts: datetime | None = None
            has_damage_refund = False

            if rng.random() < order_refund_prob:
                # Refund 1 item or all items
                if len(this_order_items) == 1 or rng.random() < 0.72:
                    items_to_refund = this_order_items
                else:
                    items_to_refund = [rng.choice(this_order_items)]

                for item_id, _, _, item_gmv in items_to_refund:
                    if is_breakage_spike:
                        reason = rng.choices(
                            ("damaged_in_transit", "late_delivery", "not_as_described", "buyer_remorse", "wrong_item"),
                            weights=(0.86, 0.06, 0.04, 0.02, 0.02),
                            k=1,
                        )[0]
                    elif is_late:
                        reason = rng.choices(
                            ("late_delivery", "damaged_in_transit", "not_as_described", "buyer_remorse", "wrong_item"),
                            weights=(0.45, 0.20, 0.15, 0.12, 0.08),
                            k=1,
                        )[0]
                    else:
                        reason = rng.choices(
                            ("not_as_described", "buyer_remorse", "damaged_in_transit", "late_delivery", "wrong_item"),
                            weights=(0.30, 0.28, 0.18, 0.12, 0.12),
                            k=1,
                        )[0]

                    if reason == "damaged_in_transit":
                        has_damage_refund = True

                    # Full item refund (85%) or 50% partial refund (15%)
                    refund_amt = item_gmv if rng.random() < 0.85 else max(item_gmv // 2, 100)
                    order_refund_cents += refund_amt

                    base_ref_ts = min(delivered_at, REPORTING_END_TS) if delivered_at <= REPORTING_END_TS else shipped_at
                    refunded_at = min(
                        base_ref_ts + timedelta(hours=rng.randint(4, 120)),
                        REPORTING_END_TS,
                    )
                    if refunded_at < order_created_at:
                        refunded_at = order_created_at + timedelta(hours=1)
                    if latest_refund_ts is None or refunded_at > latest_refund_ts:
                        latest_refund_ts = refunded_at

                    refund_rows.append(
                        [
                            f"RFD-{refund_seq:06d}",
                            order_id,
                            item_id,
                            refund_amt,
                            reason,
                            fmt_ts(refunded_at),
                        ]
                    )
                    refund_seq += 1

                payment_rows.append(
                    [
                        f"PAY-{payment_seq:06d}",
                        order_id,
                        "refunded",
                        order_refund_cents,
                        "settled",
                        fmt_ts(latest_refund_ts or order_created_at),
                    ]
                )
                payment_seq += 1

            if order_refund_cents == 0:
                status = "completed"
            elif order_refund_cents == order_gmv_cents:
                status = "refunded"
            else:
                status = "partially_refunded"

            order_rows.append(
                [order_id, buyer.buyer_id, seller.seller_id, fmt_ts(order_created_at), status, shipping_cents, "USD"]
            )

            # Buyer review (~60% of delivered orders, higher rate when damaged)
            review_prob = 0.78 if has_damage_refund else 0.58
            if delivered_at <= REPORTING_END_TS and rng.random() < review_prob:
                if has_damage_refund:
                    rating = rng.choices((1, 2, 3), weights=(0.62, 0.30, 0.08), k=1)[0]
                elif order_refund_cents > 0:
                    rating = rng.choices((1, 2, 3, 4), weights=(0.30, 0.35, 0.25, 0.10), k=1)[0]
                elif is_late:
                    rating = rng.choices((2, 3, 4, 5), weights=(0.15, 0.35, 0.35, 0.15), k=1)[0]
                else:
                    rating = rng.choices((3, 4, 5), weights=(0.06, 0.26, 0.68), k=1)[0]

                reviewed_at = min(
                    delivered_at + timedelta(hours=rng.randint(6, 168)),
                    REPORTING_END_TS,
                )
                review_rows.append(
                    [
                        f"REV-{review_seq:06d}",
                        order_id,
                        buyer.buyer_id,
                        seller.seller_id,
                        rating,
                        fmt_ts(reviewed_at),
                    ]
                )
                review_seq += 1

    # Write all 11 CSV seeds
    counts: dict[str, int] = {}
    counts["sellers"] = write_csv(
        output_dir / "sellers.csv",
        [
            "seller_id", "shop_name", "region", "primary_category",
            "current_tier", "avg_response_hours", "joined_at", "tier_updated_at",
        ],
        [
            [
                s.seller_id, s.shop_name, s.region, s.primary_category,
                s.current_tier, f"{s.avg_response_hours:.2f}",
                fmt_ts(s.joined_at), fmt_ts(s.tier_updated_at),
            ]
            for s in sellers
        ],
    )
    counts["seller_tier_changes"] = write_csv(
        output_dir / "seller_tier_changes.csv",
        ["tier_change_id", "seller_id", "tier", "effective_at", "reason"],
        tier_change_rows,
    )
    counts["buyers"] = write_csv(
        output_dir / "buyers.csv",
        ["buyer_id", "region", "acquisition_channel", "created_at"],
        [[b.buyer_id, b.region, b.acquisition_channel, fmt_ts(b.created_at)] for b in buyers],
    )
    counts["listings"] = write_csv(
        output_dir / "listings.csv",
        ["listing_id", "seller_id", "category", "title", "unit_price_cents", "created_at", "is_active"],
        [
            [
                l.listing_id, l.seller_id, l.category, l.title,
                l.unit_price_cents, fmt_ts(l.created_at), "true" if l.is_active else "false",
            ]
            for l in listings
        ],
    )
    counts["orders"] = write_csv(
        output_dir / "orders.csv",
        ["order_id", "buyer_id", "seller_id", "order_created_at", "status", "shipping_cents", "currency"],
        order_rows,
    )
    counts["order_items"] = write_csv(
        output_dir / "order_items.csv",
        ["order_item_id", "order_id", "listing_id", "category", "quantity", "unit_price_cents"],
        order_item_rows,
    )
    counts["payments"] = write_csv(
        output_dir / "payments.csv",
        ["payment_id", "order_id", "payment_type", "amount_cents", "payment_status", "processed_at"],
        payment_rows,
    )
    counts["refunds"] = write_csv(
        output_dir / "refunds.csv",
        ["refund_id", "order_id", "order_item_id", "refund_amount_cents", "reason_code", "refunded_at"],
        refund_rows,
    )
    counts["shipments"] = write_csv(
        output_dir / "shipments.csv",
        ["shipment_id", "order_id", "carrier", "promised_ship_by", "shipped_at", "delivered_at", "is_late"],
        shipment_rows,
    )
    counts["reviews"] = write_csv(
        output_dir / "reviews.csv",
        ["review_id", "order_id", "buyer_id", "seller_id", "rating", "reviewed_at"],
        review_rows,
    )
    counts["fee_schedule"] = write_csv(
        output_dir / "fee_schedule.csv",
        ["fee_schedule_id", "category", "take_rate", "effective_from", "effective_to"],
        [list(row) for row in FEE_SCHEDULE_ROWS],
    )
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=42, help="Deterministic RNG seed (default: 42)")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "seeds",
        help="Destination directory for generated CSV seeds",
    )
    args = parser.parse_args()
    counts = generate_dataset(seed=args.seed, output_dir=args.output_dir)
    total = sum(counts.values())
    for table, count in counts.items():
        print(f"  {table:<22} {count:>8,} rows")
    print(f"Generated {total:,} total rows into {args.output_dir} (seed={args.seed})")


if __name__ == "__main__":
    main()
