"""Generate the synthetic CSVs in sample_data/.

Every number here comes from invented settings and a seeded random generator.
No client file is read, sampled, scaled, or fitted. The tables share the
pipeline's output columns so the package, tests, and dashboard charts can run
without any real business data.

The tables agree with each other: product sales sum to store net sales,
quarterly KPIs roll up from weekly rows, and survey scores are whole-number
response counts divided by survey count.

Usage:  python scripts/generate_sample_data.py [--out sample_data]
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from bakery_pipeline.fiscal import FISCAL_ANCHORS  # noqa: E402

SEED = 20270115

# ── Invented store profiles ─────────────────────────────────────
STORES = {
    "0101": dict(name="Store A", short="SA", base=18500, ticket=25.5, labor=22.0, waste=24, osat=0.87, team=9),
    "0202": dict(name="Store B", short="SB", base=31000, ticket=28.0, labor=18.5, waste=52, osat=0.84, team=14),
    "0303": dict(name="Store C", short="SC", base=24000, ticket=24.0, labor=20.0, waste=33, osat=0.91, team=11),
    "0404": dict(name="Store D", short="SD", base=21000, ticket=26.5, labor=24.0, waste=29, osat=0.80, team=10),
}
WEEKS_PER_YEAR = {2024: 53, 2025: 52, 2026: 16}

# Generic retail-bakery seasonality: (calendar week, multiplier)
HOLIDAYS = {7: 1.55, 14: 1.25, 19: 1.70, 24: 1.20, 47: 1.45, 48: 1.10, 51: 1.65, 52: 1.15}

PRODUCTS = {  # name: (unit price, relative share of units)
    "Mini Cake": (6.0, 52), "Mini Cake Trio": (17.0, 9), "Cupcake": (4.0, 30),
    "Cupcake Half Dozen": (22.0, 7), "Cupcake Dozen": (40.0, 6), "6\" Round Cake": (29.0, 6),
    "8\" Round Cake": (39.0, 7), "10\" Round Cake": (52.0, 3), "8\" Decorated Cake": (49.0, 4),
    "10\" Decorated Cake": (64.0, 2), "Sheet Cake": (58.0, 1.5), "Two-Tier Cake": (96.0, 0.5),
    "Cookie": (3.0, 14), "Cookie Dozen": (28.0, 3), "Brownie": (4.5, 8), "Lemon Bar": (4.5, 5),
    "Seasonal Assortment": (34.0, 3), "Party Tray": (72.0, 0.8), "Gluten-Free Mini Cake": (7.0, 4),
    "Coffee": (3.5, 6), "Bottled Water": (2.0, 5), "Birthday Candles": (5.0, 3),
    "Sparkler Candle": (6.0, 2), "Greeting Card": (5.5, 1.5), "Cake Topper": (7.0, 1.5),
    "Gift Bag": (4.0, 1.2), "Small Balloon Set": (12.0, 0.8), "Cake Server": (14.0, 0.3),
}
RETAIL = ["Birthday Candles", "Sparkler Candle", "Greeting Card", "Cake Topper", "Gift Bag",
          "Small Balloon Set", "Cake Server"]

DISCOUNTS = {  # program: (weekly uses for an average store, average value)
    "Birthday Reward": (34, 6.0), "Loyalty $5 Off": (22, 5.0), "Employee Discount": (18, 7.5),
    "BOGO Mini Cake": (15, 6.0), "Community 10%": (7, 4.5), "Welcome Offer": (9, 6.0),
    "Online $5 Off $25": (8, 5.0), "Email Offer": (6, 5.5), "Manager Comp": (4, 14.0),
    "Donation": (2, 32.0), "Holiday Promo": (5, 8.0), "Corporate Order 10%": (1.5, 21.0),
    "Local Flyer": (3, 5.0), "Fundraiser": (0.8, 26.0),
}

SURVEY = {  # dimension: offset from the store's satisfaction level
    "Associate Understanding Needs": 0.02, "Atmosphere of Store": 0.03, "Availability of Products": -0.03,
    "Checkout Experience": 0.02, "Cleanliness of Bakery": 0.05, "Friendliness of Associates": 0.03,
    "Likelihood to Recommend": -0.02, "Likelihood to Return": 0.00, "Off-Site OSAT": -0.05,
    "Overall Satisfaction": 0.00, "Overall Satisfaction B2B": None, "Overall Value of Price": -0.17,
    "Packaging of Products": 0.04, "Problem Resolution": -0.45, "Quality of Products": 0.02,
    "Taste of Cake": 0.04,
}

NOTES = ["dropped", "broke when removing from pan", "stuck to pan", "undersized", "slipped off tray",
         "expired", "underbaked", "smudged frosting", "box crushed", "wrong flavor made", "end of batter",
         "cooler left open", "cracked on top", "over-mixed", "donated", ""]
NOTE_WEIGHTS = np.array([9, 14, 12, 7, 8, 6, 5, 6, 3, 3, 4, 1, 5, 2, 3, 12], float)


def weeks(*years):
    return [(y, w) for y in years for w in range(1, WEEKS_PER_YEAR[y] + 1)]


def fyw(y, w):
    return f"FY{y}-FW{w:02d}"


def week_start(y, w):
    return FISCAL_ANCHORS[y] + pd.Timedelta(days=7 * (w - 1))


def score(rng, n, p):
    """Percent of n respondents answering favorably, rounded like the survey export."""
    return round(100 * rng.binomial(n, float(np.clip(p, 0.02, 0.99))) / n, 1)


def base_weeks(rng):
    """Latent weekly truth for each store that every table is derived from."""
    rows, shock = [], 0.0
    for y, w in weeks(2024, 2025, 2026):
        shock = 0.5 * shock + rng.normal(0, 0.035)  # regional demand shared by all stores
        for loc, s in STORES.items():
            trend = 1 + 0.05 * (y - 2024 + w / 52)
            season = HOLIDAYS.get(w, 1.0) + 0.04 * np.sin(2 * np.pi * (w - 8) / 52)
            sales = s["base"] * trend * season * np.exp(shock + rng.normal(0, 0.07))
            ticket = s["ticket"] * (1 + 0.10 * (season - 1)) * rng.normal(1, 0.03)
            labor = s["labor"] * season ** -0.45 * rng.normal(1, 0.06)
            wage = rng.normal(16.5, 0.5)
            hours = sales * labor / 100 / wage
            rows.append(dict(loc=loc, y=y, w=w, sales=round(sales, 2), tickets=int(sales / ticket),
                             ticket=round(ticket, 2), labor=round(labor, 2), hours=hours,
                             splh=round(sales / hours, 2), season=season))
    return pd.DataFrame(rows)


def keys(loc, y, w):
    return dict(location_id=int(loc), location_name=STORES[loc]["name"], fiscal_year=f"FY{y}",
                fiscal_week=f"FW{w:02d}", fiscal_week_num=w, fiscal_year_week=fyw(y, w))


def lyw(loc, y, w):
    return f"{loc}_{fyw(y, w)}"


def make_waste(rng, base):
    ranges = {2024: ["1/1-3/31", "4/1-6/30", "7/1-9/29", "9/30-1/5"], 2025: ["1/6-4/6", "4/7-7/6", "7/7-10/5", "10/6-1/4"],
              2026: ["1/5-4/5", "4/6-7/5"]}
    out = []
    for r in base.itertuples():
        # Store D joined the leadership sheet in FY2025, and Store C has a gap.
        if (r.loc == "0404" and r.y == 2024) or (r.loc == "0303" and r.y == 2025 and 20 <= r.w <= 24):
            continue
        s = STORES[r.loc]
        missing = r.y == 2024 and rng.random() < 0.65 or rng.random() < 0.08
        waste = np.nan if missing else round(s["waste"] * r.season * rng.lognormal(0, 0.45) * (4 if rng.random() < 0.03 else 1), 2)
        n = int(rng.integers(10, 32))
        has_osat = r.y >= 2025
        qtr = min((r.w - 1) // 13, 3)
        out.append({**keys(r.loc, r.y, r.w), "week_start_date": week_start(r.y, r.w).date().isoformat(),
                    "source_tab": f"{s['short']} Scorecard {ranges[r.y][qtr]} {r.y}",
                    "addon_pct": round(float(np.clip(rng.normal(3.4, 0.7), 0.5, 7)), 1), "avg_ticket": r.ticket,
                    "samples_given": float(rng.integers(2, 13) * 5),
                    "eclub_count": float(rng.integers(5, 45)) if r.y == 2026 else np.nan,
                    "missed_batches": float(rng.choice([0, 0, 0, 1, 2])) if r.y == 2026 else np.nan,
                    "net_sales": r.sales, "osat": score(rng, n, s["osat"]) if has_osat else np.nan,
                    "osat_ltr": score(rng, n, s["osat"] - 0.02) if has_osat else np.nan,
                    "refunds": round(rng.gamma(2, 19), 2) if rng.random() < 0.4 else 0.0,
                    "retail": np.nan, "splh": r.splh, "waste_cost": waste,
                    "waste_flag": "missing" if missing else "normal", "location_year_week": lyw(r.loc, r.y, r.w)})
    return pd.DataFrame(out)


def make_discounts(rng, base):
    out = []
    for r in base[base.y >= 2025].itertuples():
        scale = r.sales / 24000
        for name, (uses, value) in DISCOUNTS.items():
            k = r.season * 2 - 1 if name == "Holiday Promo" else 1
            c = rng.poisson(max(uses * scale * k, 0.05))
            if c == 0 or (name == "Holiday Promo" and r.season < 1.1):
                continue
            out.append(dict(location_id=int(r.loc), location_name=STORES[r.loc]["name"], fiscal_year_week=fyw(r.y, r.w),
                            fiscal_week=f"FW{r.w:02d}", fiscal_week_num=r.w, **{"Discount Name": name}, discount_count=int(c),
                            discount_total=round(c * value * rng.normal(1, 0.08), 2), location_year_week=lyw(r.loc, r.y, r.w)))
    return pd.DataFrame(out)


def make_pmix(rng, base):
    names = list(PRODUCTS)
    price = np.array([PRODUCTS[n][0] for n in names])
    share = np.array([PRODUCTS[n][1] for n in names], float)
    taste = {loc: rng.lognormal(0, 0.18, len(names)) for loc in STORES}
    out = []
    for r in base[base.y >= 2025].itertuples():
        mix = share * taste[r.loc] * rng.lognormal(0, 0.12, len(names))
        units = rng.poisson(mix / (mix @ price) * r.sales)
        sales = units * price
        sales = np.round(sales * r.sales / sales.sum(), 2)  # reconcile to store net sales
        sales[0] = round(sales[0] + r.sales - sales.sum(), 2)
        for n, q, v in zip(names, units, sales):
            if q:
                out.append(dict(location_id=int(r.loc), fiscal_year_week=fyw(r.y, r.w), display_name=n, item_quantity=int(q),
                                item_sales=v, location_name=STORES[r.loc]["name"], location_year_week=lyw(r.loc, r.y, r.w)))
    return pd.DataFrame(out)


def make_performance(rng, base, waste, discounts):
    disc = discounts.groupby("location_year_week").discount_total.sum()
    ops = waste.set_index("location_year_week")
    out = []
    for r in base[base.y >= 2025].itertuples():
        # Every store except Store B lacks one of two partial weeks. QA Check 3 watches this.
        if (r.loc in ("0101", "0303") and (r.y, r.w) == (2025, 2)) or (r.loc == "0404" and (r.y, r.w) == (2026, 1)):
            continue
        k = lyw(r.loc, r.y, r.w)
        covered = k in ops.index and not (r.y == 2025 and r.w <= 3)
        partial = round(r.sales * rng.uniform(0.15, 0.35), 2)  # cash-reconciliation subset
        ticket, labor, tickets = r.ticket, r.labor, int(r.tickets)
        odd = rng.random()
        if odd < 0.008:
            ticket = 0.0
        elif odd < 0.014:
            ticket = round(rng.uniform(62, 80), 2)
        elif odd < 0.018:
            ticket = round(-rng.uniform(5, 30), 2)
        elif odd < 0.030:
            labor = round(rng.uniform(2, 4.8), 2)
        flags = [f for f, hit in [("avg_ticket_negative", ticket < 0), ("avg_ticket_zero", ticket == 0),
                                  ("avg_ticket_high", ticket > 60), ("labor_pct_low", 0 < labor < 5)] if hit]
        voids = round(rng.gamma(2.2, 21) * r.sales / 24000, 2)
        tv = int(rng.poisson(8 * r.sales / 24000))
        refunds = int(rng.random() < 0.35) * int(rng.integers(1, 4))
        n = int(rng.integers(6, 20))
        out.append({**keys(r.loc, r.y, r.w), "net_sales": r.sales if covered else partial, "ticket_count": tickets,
                    "avg_ticket": ticket, "actual_hours": int(r.hours), "labor_pct": labor, "splh": r.splh,
                    "osat": round(100 * rng.binomial(n, STORES[r.loc]["osat"]) / n, 2), "discounts": round(disc.get(k, 0.0), 2),
                    "voids": voids, "refunds": -round(rng.gamma(2, 24), 2) if rng.random() < 0.06 else 0.0, "eclub_count": np.nan,
                    "addon_sales": round(r.sales * rng.normal(0.034, 0.006), 2), "addon_pct": np.nan, "location_year_week": k,
                    "toast_refund_count": refunds or np.nan, "toast_refund_total": round(refunds * rng.uniform(9, 42), 2) if refunds else np.nan,
                    "toast_void_count": tv or np.nan, "toast_void_total": round(voids * rng.uniform(1.6, 3.4), 2) if tv else np.nan,
                    "dq_flag_count": len(flags), "dq_flags": "|".join(flags) or np.nan, "wsa_net_sales": partial,
                    "net_sales_source": "l10" if covered else "wsa_partial"})
    return pd.DataFrame(out)


def make_feedback(rng, base):
    out = []
    for r in base[base.y >= 2025].itertuples():
        if r.loc == "0404" and (r.y, r.w) == (2025, 1):  # survey program started a week late
            continue
        n = int(rng.integers(9, 40))
        mood = STORES[r.loc]["osat"] + rng.normal(0, 0.03) - 0.05 * (r.season > 1.4)
        row = keys(r.loc, r.y, r.w)
        for dim, off in SURVEY.items():
            if dim == "Off-Site OSAT":
                row[dim] = score(rng, int(rng.integers(1, 4)), mood + off) if rng.random() < 0.08 else np.nan
            elif dim == "Problem Resolution":
                m = rng.binomial(n, 0.04)
                row[dim] = score(rng, m, mood + off) if m else np.nan
            elif dim == "Overall Satisfaction B2B":
                row[dim] = round(100 * rng.binomial(n, 0.05) / n, 1)
            else:
                row[dim] = score(rng, n, mood + off)
        out.append({**row, "survey_count": n, "location_year_week": lyw(r.loc, r.y, r.w)})
    return pd.DataFrame(out)


def make_team(rng, base):
    out, member = [], 0
    for loc, s in STORES.items():
        people = []
        for _ in range(s["team"]):
            member += 1
            people.append((member, rng.lognormal(0, 0.45), float(np.clip(rng.normal(0.034, 0.012), 0.004, 0.09))))
        for r in base[(base["loc"] == loc) & (base.y == 2026)].itertuples():
            on = [p for p in people if rng.random() < 0.88]
            w = np.array([p[1] for p in on]) * rng.lognormal(0, 0.2, len(on))
            for (mid, _, addon), part in zip(on, w / w.sum()):
                sales = round(r.sales * 0.82 * part, 2)  # the rest is online, with no associate attached
                tickets = max(int(sales / (r.ticket * rng.normal(1, 0.06))), 1)
                hours = np.nan if rng.random() < 0.05 else round(max(r.hours * part * rng.normal(1, 0.1), 2), 2)
                add = round(sales * addon * rng.normal(1, 0.2), 2)
                retail = round(sales * max(rng.normal(0.03, 0.01), 0), 2)
                disc = round(sales * rng.gamma(2, 0.012), 2)
                tag = f"Team Member {mid:02d}"
                out.append({"location_id": int(loc), "bakery_name": s["name"], "Row Type": "Team Member", "Unique Employee": f"{tag} emp-{mid:02d}",
                            "team_member_name": tag, "net_sales": sales, "cake_sales": round(sales - add - retail, 2), "add_ons": add,
                            "retail_sales": retail, "add_on_pct": round(add / sales, 4), "retail_sales_pct": round(retail / sales, 4),
                            "total_discounts": disc, "total_discounts_pct": round(disc / sales, 4), "avg_ticket": round(sales / tickets, 2),
                            "ticket_count": tickets, "total_hours": hours, "net_sales_per_hour": round(sales / hours, 2) if hours == hours else np.nan,
                            "voids": round(rng.gamma(1.2, 9), 2) if rng.random() < 0.35 else 0.0,
                            "refunds": -round(rng.uniform(8, 60), 2) if rng.random() < 0.01 else 0.0, "employee_clean": tag,
                            "fiscal_year_week": fyw(2026, r.w), "fiscal_year": "FY2026", "location_name": s["name"],
                            "location_year_week": lyw(loc, 2026, r.w)})
    return pd.DataFrame(out)


def make_kpi(rng, base, discounts, pmix, feedback):
    disc = discounts.groupby("location_year_week").discount_total.sum()
    retail = pmix[pmix.display_name.isin(RETAIL)].groupby("location_year_week").item_sales.sum()
    osat = feedback.assign(fav=feedback["Overall Satisfaction"] * feedback.survey_count).set_index("location_year_week")
    labels = [("Ticket Count", "ticket_count"), ("Avg Ticket", "avg_ticket"), ("Add On", "add_on"), ("Retail", "retail"),
              ("Discount", "discount"), ("Online Sales", "online_sales"), (" Labor", "labor"), ("OSAT", "osat")]
    ly = {"ticket_count": "LY Ticket Count ", "avg_ticket": "LY Avg Ticket Count ", "add_on": "LY Add On", "retail": "LY Retail ",
          "discount": "LY Discount ", "online_sales": "LY Online Sales ", "labor": "LY Labor ", "osat": "LY OSAT "}
    ly_key = {**{k: f"ly_{k}" for _, k in labels}, "avg_ticket": "ly_avg_ticket_count"}
    addon = {loc: rng.normal(3.4, 0.4) for loc in STORES}

    def metrics(loc, y, q):
        g = base[(base["loc"] == loc) & (base.y == y) & (((base.w - 1) // 13).clip(upper=3) == q - 1)]
        ks = [lyw(loc, y, w) for w in g.w]
        o = osat.reindex(ks).dropna(subset=["fav"])
        prior = y == 2024  # no product or survey tables that far back, so draw them directly
        return {"ticket_count": float(g.tickets.sum()), "avg_ticket": round(g.sales.sum() / g.tickets.sum(), 2),
                "add_on": round(addon[loc] + rng.normal(0, 0.2), 2),
                "retail": round(g.sales.sum() * 0.045 if prior else retail.reindex(ks).sum(), 2),
                "discount": round(g.sales.sum() * 0.033 if prior else disc.reindex(ks).sum(), 2),
                "online_sales": round(g.sales.sum() * rng.normal(0.18, 0.01), 2),
                "labor": round((g.labor * g.sales).sum() / g.sales.sum(), 2),
                "osat": round(100 * STORES[loc]["osat"] + rng.normal(0, 1), 1) if prior or o.empty else round(o.fav.sum() / o.survey_count.sum(), 1)}

    cache = {}
    out = []
    for loc, s in STORES.items():
        for y, q in [(2025, 1), (2025, 2), (2025, 3), (2025, 4), (2026, 1)]:
            for variant, yy in (("CY", y), ("LY", y - 1)):
                m = cache.setdefault((loc, yy, q), metrics(loc, yy, q))
                for label, key in labels:
                    pct = key in ("add_on", "labor", "osat")
                    v = m[key]
                    out.append(dict(metric_label=label if variant == "CY" else ly[key], value_raw=round(v / 100, 4) if pct else v,
                                    metric_key=key if variant == "CY" else ly_key[key], value_num=v, store_code=int(loc), store_name=s["name"],
                                    source_file=f"FMS-{loc}-KPIResultSummary-{variant}-FQ{q}-FY{y}.csv", variant=variant, fiscal_qtr=f"FQ{q}",
                                    fiscal_year=f"FY{y}", period_key=f"FY{y}-FQ{q}", location_id=int(loc), location_name=s["name"],
                                    fiscal_year_week=np.nan, location_year_week=f"{loc}_"))
    return pd.DataFrame(out)


def make_waste_log(rng):
    # NB04 assigns waste-log weeks from its own anchor dates (see bakery_pipeline/fiscal.py).
    nb04_start = pd.Timestamp("2025-01-28")
    products = ["mini", "Mini", "mini cake", "cupcake", "Cupcake", "6in", "8in", "8in cake", "10in", "cookie", "brownie", "mni"]
    flavors = ["CHO", "VAN", "LEM", "RVL", "CAR", "STR", "cho", "Lem", "-"]
    out = []
    for loc, s in STORES.items():
        for f in range(1, 5):
            rows, start = int(rng.integers(12, 22)), nb04_start + pd.Timedelta(days=int(rng.integers(0, 300)))
            source = f"waste-log-{s['short'].lower()}-{f:02d}." + ("pdf" if f % 2 else "jpg")
            for i in range(rows):
                bad = rng.random() < 0.14
                d = start + pd.Timedelta(days=int(rng.integers(0, 28)))
                week = (d - nb04_start).days // 7 + 1
                bad = bad or week > 52
                qty = np.nan if rng.random() < 0.2 else float(rng.choice([1, 1, 1, 2, 2, 3, 4, 6]))
                cost = round(rng.uniform(0.6, 9.5), 2) if rng.random() < 0.35 else np.nan
                out.append(dict(location_id=int(loc), location_name=s["name"], date=np.nan if bad else d.strftime("%m/%d/%Y"),
                                fiscal_year_week=np.nan if bad else f"FY2025-FW{week:02d}", product=rng.choice(products), flavor=rng.choice(flavors),
                                quantity=qty, frosting=rng.choice(["YES", "NO", "NO", ""]), packaging=rng.choice(["YES", "NO", "NO", ""]), cost=cost,
                                total_cost=round(cost * qty, 2) if cost == cost and qty == qty else np.nan,
                                reason_code=rng.choice(["B", "B", "B", "D", "D", "X", "E", "F", ""]), notes=rng.choice(NOTES, p=NOTE_WEIGHTS / NOTE_WEIGHTS.sum()),
                                needs_review=bool(bad), source_file=source, page_num=f"page_{1 + i // 12}" if f % 2 else "page_1", run_ts="2026-01-15 09:00:00"))
    return pd.DataFrame(out)


def generate():
    rng = np.random.default_rng(SEED)
    base = base_weeks(rng)
    waste, discounts, pmix = make_waste(rng, base), make_discounts(rng, base), make_pmix(rng, base)
    retail = pmix[pmix.display_name.isin(RETAIL)].groupby("location_year_week").item_sales.sum()
    est = (waste.net_sales * rng.normal(0.045, 0.006, len(waste))).round(2)
    waste["retail"] = waste.location_year_week.map(retail).round(2).fillna(est)
    feedback = make_feedback(rng, base)
    return {"weekly_performance": make_performance(rng, base, waste, discounts), "weekly_waste": waste, "guest_feedback": feedback,
            "weekly_pmix": pmix, "team_performance": make_team(rng, base), "weekly_discounts": discounts,
            "kpi_summary": make_kpi(rng, base, discounts, pmix, feedback), "waste_log_raw": make_waste_log(rng)}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=Path(__file__).resolve().parent.parent / "sample_data")
    out = ap.parse_args().out
    out.mkdir(parents=True, exist_ok=True)
    for name, df in generate().items():
        df.to_csv(out / f"{name}.csv", index=False, lineterminator="\n")
        print(f"{name:20s} {len(df):>6,} rows x {df.shape[1]} cols")
