"""Core analytics for the SkyCity channel-profitability project.
Shared by run_analysis.py (report numbers/figures) and app.py (Streamlit)."""
import pandas as pd
import numpy as np
from pathlib import Path

HERE = Path(__file__).resolve().parent
FILE_NAME = "SkyCity_Auckland_Restaurants___Bars.csv"
DATA = HERE / "data" / FILE_NAME
CHANNELS = ["In-Store", "Uber Eats", "DoorDash", "Self-Delivery"]
_MAP = {  # channel -> (orders col, revenue col, net-profit col)
    "In-Store": ("InStoreOrders", "InStoreRevenue", "InStoreNetProfit"),
    "Uber Eats": ("UberEatsOrders", "UberEatsRevenue", "UberEatsNetProfit"),
    "DoorDash": ("DoorDashOrders", "DoorDashRevenue", "DoorDashNetProfit"),
    "Self-Delivery": ("SelfDeliveryOrders", "SelfDeliveryRevenue", "SelfDeliveryNetProfit"),
}


def find_data():
    """Look for the CSV in the usual places so the project works wherever it was unzipped."""
    for p in [HERE / "data" / FILE_NAME, HERE / FILE_NAME, Path.cwd() / "data" / FILE_NAME, Path.cwd() / FILE_NAME]:
        if p.exists():
            return p
    hits = list(HERE.rglob("SkyCity*.csv"))
    if hits:
        return hits[0]
    raise FileNotFoundError(f"Cannot find {FILE_NAME}. Put it inside the folder: {HERE / 'data'}")


def load_data(path=None):
    return pd.read_csv(path if path else find_data())


def validate_profits(df):
    """Re-compute the four net-profit formulas and report max absolute error."""
    k = 1 - df.COGSRate - df.OPEXRate
    out = {}
    out["In-Store"] = (df.InStoreRevenue * k - df.InStoreNetProfit).abs().max()
    out["Uber Eats"] = (df.UberEatsRevenue * (k - df.CommissionRate) - df.UberEatsNetProfit).abs().max()
    out["DoorDash"] = (df.DoorDashRevenue * (k - df.CommissionRate) - df.DoorDashNetProfit).abs().max()
    out["Self-Delivery"] = (df.SelfDeliveryRevenue * k - df.SD_DeliveryTotalCost - df.SelfDeliveryNetProfit).abs().max()
    return pd.Series(out, name="max_abs_error_$")


def build_channel_table(df, commission_delta=0.0, delivery_cost_mult=1.0):
    """Long table: one row per restaurant x channel, with what-if levers.
    commission_delta: added to every restaurant's CommissionRate (e.g. -0.05)
    delivery_cost_mult: multiplier on DeliveryCostPerOrder."""
    rows = []
    comm = (df.CommissionRate + commission_delta).clip(lower=0)
    dcost = df.DeliveryCostPerOrder * delivery_cost_mult
    for ch, (oc, rc, _) in _MAP.items():
        rev, orders = df[rc], df[oc]
        cogs, opex = rev * df.COGSRate, rev * df.OPEXRate
        commission = rev * comm if ch in ("Uber Eats", "DoorDash") else 0.0
        delivery = orders * dcost if ch == "Self-Delivery" else 0.0
        net = rev - cogs - opex - commission - delivery
        t = pd.DataFrame({
            "RestaurantID": df.RestaurantID, "RestaurantName": df.RestaurantName,
            "CuisineType": df.CuisineType, "Segment": df.Segment, "Subregion": df.Subregion,
            "Channel": ch, "Orders": orders, "Revenue": rev, "COGS": cogs, "OPEX": opex,
            "Commission": commission, "DeliveryCost": delivery, "NetProfit": net,
        })
        t["Margin"] = net / rev
        t["ProfitPerOrder"] = net / orders
        t["Loss"] = net < 0
        rows.append(t)
    return pd.concat(rows, ignore_index=True)


def channel_summary(ct):
    g = ct.groupby("Channel")
    s = pd.DataFrame({
        "Orders": g.Orders.sum(), "Revenue": g.Revenue.sum(), "COGS": g.COGS.sum(), "OPEX": g.OPEX.sum(),
        "Commission": g.Commission.sum(), "DeliveryCost": g.DeliveryCost.sum(), "NetProfit": g.NetProfit.sum(),
        "LossMakingShare": g.Loss.mean(),
        "MarginStd": g.Margin.std(), "MarginMedian": g.Margin.median(),
    })
    s["Margin"] = s.NetProfit / s.Revenue
    s["ProfitPerOrder"] = s.NetProfit / s.Orders
    s["RevenueShare"] = s.Revenue / s.Revenue.sum()
    s["ProfitShare"] = s.NetProfit / s.NetProfit.sum()
    # share of pre-channel-cost profit (Revenue - COGS - OPEX) eaten by commission
    s["CommissionDragIndex"] = (s.Commission / (s.Revenue - s.COGS - s.OPEX)).where(s.Commission > 0)
    s["VolatilityScore"] = s.MarginStd / s.Margin.abs()      # coefficient of variation of margin
    return s.reindex(CHANNELS)


def self_delivery_roi(df, ct=None):
    """Self-Delivery ROI = (commission avoided - delivery cost) / delivery cost,
    i.e. extra profit per $1 spent on in-house delivery vs. selling the same orders on an aggregator."""
    ct = ct if ct is not None else build_channel_table(df)
    sd = ct[ct.Channel == "Self-Delivery"].set_index("RestaurantID")
    agg_comm = sd.Revenue * df.set_index("RestaurantID").CommissionRate
    return (agg_comm - sd.DeliveryCost) / sd.DeliveryCost


def breakeven_table(df):
    k = 1 - df.COGSRate - df.OPEXRate
    return pd.DataFrame({
        "RestaurantID": df.RestaurantID, "Segment": df.Segment, "CuisineType": df.CuisineType,
        "ContributionRate": k, "BreakevenCommission": k, "ActualCommission": df.CommissionRate,
        "BreakevenDeliveryCost_vs_Aggregator": df.AOV * df.CommissionRate,
        "BreakevenDeliveryCost_zeroProfit": df.AOV * k, "ActualDeliveryCost": df.DeliveryCostPerOrder,
    })


def mix_scenario(df, shift_pct):
    """Move shift_pct of aggregator (UE+DD) orders to self-delivery; return (base, new) total profit."""
    moved = (df.UberEatsOrders + df.DoorDashOrders) * shift_pct
    gain = moved * df.AOV * df.CommissionRate - moved * df.DeliveryCostPerOrder
    base = df[["InStoreNetProfit", "UberEatsNetProfit", "DoorDashNetProfit", "SelfDeliveryNetProfit"]].sum().sum()
    return base, base + gain.sum()
