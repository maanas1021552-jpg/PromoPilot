"""Run with python -m src.explore from the repository root."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .data import ROOT, KEYS, read_table, profile, causal_profile

OUT = ROOT / "reports"
GUIDE = ("https://raw.githubusercontent.com/Lanbig/CSC465-visualization-project/"
         "master/Dataset/dunnhumby%20-%20The%20Complete%20Journey%20User%20Guide.pdf")


def unmatched(left, right, keys):
    lookup = right[keys].drop_duplicates()
    joined = left[keys].merge(lookup, how="left", validate="m:1", indicator=True)
    return (joined._merge == "left_only").sum()


def summarize(t, products):
    lines = t[["product_id", "sales_value"]].merge(
        products[["product_id", "department"]], how="left", validate="m:1")
    departments = lines.groupby("department", dropna=False).sales_value.sum()
    if not np.isclose(departments.sum(), t.sales_value.sum(), atol=.005, rtol=0):
        raise ValueError("Department revenue failed to reconcile")
    visits = t.groupby("household_key").basket_id.nunique()
    weekly = t.groupby("week_no").sales_value.sum()
    return weekly, departments.sort_values(ascending=False), visits


def plots(weekly, departments, visits):
    for name, title, xlabel, ylabel in [
        ("weekly", "Weekly retailer receipts", "Study week", "Sales ($)"),
        ("departments", "Where sales came from", "Sales ($ thousands)", ""),
        ("frequency", "Shopping frequency across households", "Distinct baskets per household", "Households"),
    ]:
        fig, ax = plt.subplots(figsize=(9, 9 if name == "departments" else 4.5),
                               layout="constrained")
        color = "#087974"
        if name == "weekly":
            ax.plot(weekly.index, weekly, color=color)
            ax.set_ylim(bottom=0)
        elif name == "departments":
            ax.barh(departments.index.fillna("Unclassified").astype(str), departments / 1000, color=color)
            ax.invert_yaxis()
        else:
            ax.hist(visits, bins=np.arange(0, visits.max()+21, 20), color=color, edgecolor="white")
        ax.set(xlabel=xlabel, ylabel=ylabel)
        ax.set_title(title, loc="left", fontweight="bold", pad=14)
        ax.spines[["right", "top"]].set_visible(False)
        ax.set_axisbelow(True)
        ax.grid(axis="x" if name == "departments" else "y", alpha=.2)
        fig.savefig(OUT / f"{name}.png", dpi=150)
        plt.close(fig)


def main():
    OUT.mkdir(exist_ok=True)
    tables = {n: read_table(n) for n in KEYS if n != "causal_data"}
    t, p = tables["transaction_data"], tables["product"]
    hh, desc = tables["hh_demographic"], tables["campaign_desc"]
    assigned, coupons, redeemed = (tables[n] for n in ("campaign_table", "coupon", "coupon_redempt"))
    weekly, dept, visits = summarize(t, p)
    plots(weekly, dept, visits)
    sales = t.sales_value.sum()
    baskets = t.groupby("basket_id")[["household_key", "day", "store_id"]].nunique()
    covered = visits.index.isin(hh.household_key).sum()
    lines = [f"""# PromoPilot | Phase 1

## What did the panel buy?

Across study days {t.day.min()}–{t.day.max()} (weeks {weekly.index.min()}–{weekly.index.max()}), {len(visits):,} households
made {len(baskets):,} distinct baskets containing {t.product_id.nunique():,} distinct products.
Retailer receipts totaled **${sales:,.2f}**, averaging ${sales/len(baskets):,.2f} per basket.
Households recorded a median of {visits.median():g} baskets (mean {visits.mean():.1f}).
{dept.index[0]} led with ${dept.iloc[0]:,.2f} ({dept.iloc[0]/sales:.1%}).

Following the [dunnhumby user guide]({GUIDE}#page=4), sum SALES_VALUE once per receipt line.
Manufacturer reimbursement can make receipts differ from shopper spending. These figures
measure neither profit nor incremental promotion effects. Weekly totals reflect panel activity.
The first and last weeks include {t.loc[t.week_no==weekly.index[0],'day'].nunique()} and {t.loc[t.week_no==weekly.index[-1],'day'].nunique()} observed days respectively.

![Weekly sales](weekly.png)
![Department receipts](departments.png)
![Household basket counts](frequency.png)

## Transaction checks

- {t.quantity.le(0).sum():,} nonpositive quantities, maximum quantity {t.quantity.max():,}. Check units before comparing products.
- {t.sales_value.eq(0).sum():,} zero and {t.sales_value.lt(0).sum():,} negative sales lines.
- {(~t.trans_time.between(0,2359) | (t.trans_time%100 >= 60)).sum():,} times outside strict HHMM.
- {(baskets.gt(1).any(axis=1)).sum():,} baskets span multiple households, days or stores.
- Exact repeat lines beyond the first account for ${t.loc[t.duplicated(),'sales_value'].sum():,.2f}. Retain all lines because no receipt line identifier establishes accidental duplication.

| Signed discount | Nonzero lines | Positive lines | Sum ($) |
|---|---:|---:|---:|"""]
    for field in ["retail_disc", "coupon_disc", "coupon_match_disc"]:
        s = t[field]
        lines.append(f"| {field} | {s.ne(0).sum():,} | {s.gt(0).sum():,} | {s.sum():,.2f} |")
    lines.append("""
## File audit

Counts beyond the first occurrence. Candidate keys test uniqueness. Empty fields and single spaces count as missing.

| Table | Rows | Exact repeats | Candidate key | Key repeats | Missing by field |
|---|---:|---:|---|---:|---|""")
    schema = []
    for name, keys in KEYS.items():
        if name == "causal_data":
            stats = causal_profile(p.product_id, t.store_id.unique())
            frame = read_table(name, chunksize=10000)
            with frame:
                sample = next(frame)
        else:
            sample = tables[name]
            stats = profile(name, sample)
        missing = ", ".join(f"{c} {stats[c]:,}" for c in sample if stats[c]) or "0"
        lines.append(f"| {name} | {stats['rows']:,} | {stats['repeats']:,} | {', '.join(keys)} | {stats['repeated_keys']:,} | {missing} |")
        schema.append(f"- **{name}** " + ", ".join(f"`{c}` {d}" for c,d in sample.dtypes.items()))
    lines.append(f"""
## Join checks

Only {covered:,} of {len(visits):,} purchasing households ({covered/len(visits):.1%}) have demographics.
An inner join would exclude the rest and could bias segment comparisons.
Multiple display or mailer records can match one product/store/week. Aggregate exposure
indicators to that grain before joining to avoid multiplying sales.

Unmatched source rows (store and household checks measure panel overlap)

- Promotion rows without products {stats['unknown_products']:,}, with stores absent from transactions {stats['unseen_stores']:,}""")
    for source, target, keys in [
        ("transaction_data","product",["product_id"]),
        ("coupon","product",["product_id"]),
        ("coupon","campaign_desc",["campaign"]),
        ("campaign_table","campaign_desc",["campaign","description"]),
        ("campaign_table","transaction_data",["household_key"]),
        ("hh_demographic","transaction_data",["household_key"]),
        ("coupon_redempt","coupon",["campaign","coupon_upc"]),
        ("coupon_redempt","campaign_table",["household_key","campaign"]),
    ]:
        count = unmatched(tables[source], tables[target], keys)
        lines.append(f"- {source} → {target} ({', '.join(keys)}) {count:,}")
    dates = redeemed.merge(desc, on="campaign", how="left", validate="m:1")
    lines.append(f"- Redemptions outside inclusive campaign dates or missing dates {(~dates.day.between(dates.start_day, dates.end_day)).sum():,}")
    lines += ["\n## Pandas schema (first batch for causal_data)\n", *schema]
    (OUT / "quality.md").write_text("\n".join(lines)+"\n", encoding="utf-8")


if __name__ == "__main__":
    main()
