"""SkyCity Auckland - Channel Profitability Dashboard   |   run:  streamlit run app.py"""
import streamlit as st, pandas as pd, plotly.express as px, plotly.graph_objects as go
from analysis import *

st.set_page_config(page_title="SkyCity Channel Profitability", layout="wide", page_icon="🍽️")
COL = {"In-Store": "#2a9d8f", "Uber Eats": "#264653", "DoorDash": "#e76f51", "Self-Delivery": "#e9c46a"}

@st.cache_data
def get_df(): return load_data()
try:
    df = get_df()
except FileNotFoundError as e:
    st.error(str(e)); st.stop()

# ---------------- Sidebar: filters + what-if ----------------
st.sidebar.header("Filters")
chs = st.sidebar.multiselect("Channels", CHANNELS, default=CHANNELS)
cuis = st.sidebar.multiselect("Cuisine type", sorted(df.CuisineType.unique()), default=sorted(df.CuisineType.unique()))
segs = st.sidebar.multiselect("Segment", sorted(df.Segment.unique()), default=sorted(df.Segment.unique()))
subs = st.sidebar.multiselect("Subregion", sorted(df.Subregion.unique()), default=sorted(df.Subregion.unique()))
st.sidebar.header("What-if levers")
cd = st.sidebar.slider("Commission change (percentage points)", -15, 10, 0, 1) / 100
dm = st.sidebar.slider("Self-delivery cost per order (× current)", 0.25, 4.0, 1.0, 0.25)

f = df[df.CuisineType.isin(cuis) & df.Segment.isin(segs) & df.Subregion.isin(subs)]
if f.empty or not chs:
    st.warning("No data for the current selection."); st.stop()
base_ct = build_channel_table(f); ct = build_channel_table(f, cd, dm)
ct, base_ct = ct[ct.Channel.isin(chs)], base_ct[base_ct.Channel.isin(chs)]
S, S0 = channel_summary(ct).dropna(subset=["Orders"]), channel_summary(base_ct).dropna(subset=["Orders"])
S, S0 = S.loc[[c for c in CHANNELS if c in chs]], S0.loc[[c for c in CHANNELS if c in chs]]

st.title("🍽️ SkyCity Auckland – Channel-Wise Profitability")
st.caption(f"{len(f):,} restaurants selected · monthly snapshot · all $ in NZD-equivalent as supplied")

# ---------------- KPI strip ----------------
k = st.columns(5)
k[0].metric("Total net profit", f"${S.NetProfit.sum()/1e6:,.2f}M", f"{(S.NetProfit.sum()-S0.NetProfit.sum())/1e3:+,.0f}k vs current" if (cd or dm!=1) else None)
k[1].metric("Blended margin", f"{S.NetProfit.sum()/S.Revenue.sum():.1%}")
best = S.ProfitPerOrder.idxmax(); k[2].metric("Best profit/order", best, f"${S.ProfitPerOrder.max():.2f}")
agg = S.loc[[c for c in ["Uber Eats","DoorDash"] if c in S.index]]
k[3].metric("Aggregator share of revenue", f"{agg.Revenue.sum()/S.Revenue.sum():.0%}" if len(agg) else "–")
k[4].metric("Aggregator share of profit", f"{agg.NetProfit.sum()/S.NetProfit.sum():.0%}" if len(agg) and S.NetProfit.sum()>0 else "–")

t1, t2, t3, t4, t5, t6 = st.tabs(["Channel comparison", "Margin waterfall", "Cuisine & segment heatmaps", "Commission / delivery what-if", "Risk & volatility", "Data & method"])

with t1:
    c1, c2 = st.columns(2)
    d = S.reset_index()
    c1.plotly_chart(px.bar(d, x="Channel", y="ProfitPerOrder", color="Channel", color_discrete_map=COL, text_auto=".2f", title="Net profit per order ($)").update_layout(showlegend=False), width="stretch")
    c2.plotly_chart(px.bar(d, x="Channel", y=d.Margin*100, color="Channel", color_discrete_map=COL, text_auto=".1f", title="Channel margin (%)").update_layout(showlegend=False, yaxis_title="%"), width="stretch")
    m = pd.DataFrame({"Channel": S.index, "Share of orders": S.Orders/S.Orders.sum()*100, "Share of revenue": S.Revenue/S.Revenue.sum()*100, "Share of net profit": S.NetProfit/S.NetProfit.sum()*100}).melt("Channel", var_name="Metric", value_name="%")
    st.plotly_chart(px.bar(m, x="Channel", y="%", color="Metric", barmode="group", title="High volume ≠ high profit: share of orders vs revenue vs profit"), width="stretch")
    show = S[["Orders","Revenue","NetProfit","Margin","ProfitPerOrder","CommissionDragIndex","LossMakingShare"]].copy()
    st.dataframe(show.style.format({"Orders":"{:,.0f}","Revenue":"${:,.0f}","NetProfit":"${:,.0f}","Margin":"{:.1%}","ProfitPerOrder":"${:.2f}","CommissionDragIndex":"{:.0%}","LossMakingShare":"{:.1%}"}, na_rep="–"), width="stretch")
    st.caption("Commission Drag Index = commission ÷ (revenue − COGS − OPEX): the share of operating profit an aggregator takes.")

with t2:
    ch = st.selectbox("Channel", list(S.index))
    r = S.loc[ch]; rev = r.Revenue
    steps = [("Gross revenue", rev), ("COGS", -r.COGS), ("OPEX", -r.OPEX), ("Commission", -r.Commission), ("Delivery cost", -r.DeliveryCost)]
    steps = [s for s in steps if s[1] != 0]
    fig = go.Figure(go.Waterfall(x=[s[0] for s in steps]+["Net profit"], y=[s[1] for s in steps]+[0],
                    measure=["absolute"]+["relative"]*(len(steps)-1)+["total"], texttemplate="%{y:,.0f}",
                    decreasing={"marker":{"color":"#c1121f"}}, totals={"marker":{"color":COL[ch]}}))
    fig.update_layout(title=f"{ch}: where each revenue dollar goes (selection total, $)", showlegend=False)
    st.plotly_chart(fig, width="stretch")
    st.write(f"Of every **$100** earned in **{ch}**, the business keeps **${r.NetProfit/rev*100:,.1f}**.")
    comp = pd.DataFrame({c: [S.loc[c,"COGS"]/S.loc[c,"Revenue"], S.loc[c,"OPEX"]/S.loc[c,"Revenue"], S.loc[c,"Commission"]/S.loc[c,"Revenue"], S.loc[c,"DeliveryCost"]/S.loc[c,"Revenue"], S.loc[c,"Margin"]] for c in S.index}, index=["COGS","OPEX","Commission","Delivery","Net margin"])
    st.plotly_chart(px.bar((comp*100).T, barmode="stack", title="Cost component breakdown (% of revenue)").update_layout(yaxis_title="% of revenue"), width="stretch")

with t3:
    metric = st.radio("Heatmap metric", ["Margin %", "Profit per order ($)", "% of restaurants losing money"], horizontal=True)
    def pivot(by):
        g = ct.groupby([by, "Channel"])
        v = (g.NetProfit.sum()/g.Revenue.sum()*100) if metric=="Margin %" else (g.NetProfit.sum()/g.Orders.sum()) if metric.startswith("Profit") else g.Loss.mean()*100
        return v.unstack()[[c for c in CHANNELS if c in chs]]
    for by, lab in [("Segment","Business segment"),("CuisineType","Cuisine type"),("Subregion","Subregion")]:
        p = pivot(by)
        st.plotly_chart(px.imshow(p, text_auto=".1f", color_continuous_scale="RdYlGn_r" if metric.startswith("%  of") or metric.startswith("% of rest") else "RdYlGn", color_continuous_midpoint=0 if "loss" not in metric else None, aspect="auto", title=f"{metric} by {lab}"), width="stretch")

with t4:
    st.subheader("Break-even thresholds")
    be = breakeven_table(f)
    a, b, c = st.columns(3)
    a.metric("Avg break-even commission", f"{be.BreakevenCommission.mean():.1%}", help="Commission rate at which an aggregator order earns $0 (= 1 − COGS − OPEX).")
    b.metric("Restaurants already underwater on aggregators", f"{(be.BreakevenCommission < be.ActualCommission).mean():.0%}")
    c.metric("Self-delivery break-even cost vs aggregator", f"${be.BreakevenDeliveryCost_vs_Aggregator.mean():.2f}/order", help="AOV × commission: delivering yourself beats the aggregator while cost per order stays below this.")
    sw = []
    for dd in range(-15, 11):
        s_ = channel_summary(build_channel_table(f, dd/100, dm)); sw.append({"Commission change (pp)": dd, "Uber Eats": s_.loc["Uber Eats","NetProfit"], "DoorDash": s_.loc["DoorDash","NetProfit"]})
    sw = pd.DataFrame(sw).melt("Commission change (pp)", var_name="Channel", value_name="Net profit ($)")
    fig = px.line(sw, x="Commission change (pp)", y="Net profit ($)", color="Channel", color_discrete_map=COL, title="Aggregator profit vs commission change"); fig.add_hline(y=0, line_dash="dot"); fig.add_vline(x=cd*100, line_dash="dash", line_color="grey")
    st.plotly_chart(fig, width="stretch")
    mults = [0.5, 1, 1.5, 2, 3, 4]
    dsw = pd.DataFrame([{"Cost multiplier": m_, "Self-delivery profit ($)": channel_summary(build_channel_table(f, cd, m_)).loc["Self-Delivery","NetProfit"]} for m_ in mults])
    fig2 = px.line(dsw, x="Cost multiplier", y="Self-delivery profit ($)", markers=True, title="Self-delivery profit as delivery cost per order rises"); fig2.add_hline(y=0, line_dash="dot")
    st.plotly_chart(fig2, width="stretch")
    st.markdown("**Channel-mix scenario** (upper bound – assumes no demand is lost when leaving aggregators)")
    sh = st.slider("Share of aggregator orders moved to self-delivery", 0, 100, 20, 5) / 100
    b0, b1 = mix_scenario(f, sh); st.metric("Net profit", f"${b1/1e6:,.2f}M", f"{(b1-b0)/1e6:+,.2f}M vs current")

with t5:
    st.subheader("Margin variability across restaurants")
    st.plotly_chart(px.box(ct, x="Channel", y=ct.Margin*100, color="Channel", color_discrete_map=COL, points=False, title="Margin distribution (%)").update_layout(showlegend=False, yaxis_title="%"), width="stretch")
    v = ct.groupby("Channel").Margin.agg(["mean","std","min","max"]); v["Loss-making restaurants"] = ct.groupby("Channel").Loss.mean(); v["Profit Volatility Score (CV)"] = v["std"]/v["mean"].abs()
    st.dataframe(v.style.format({"mean":"{:.1%}","std":"{:.1%}","min":"{:.1%}","max":"{:.1%}","Loss-making restaurants":"{:.1%}","Profit Volatility Score (CV)":"{:.2f}"}), width="stretch")
    st.caption("Volatility score = std of margin ÷ |mean margin|. Higher = thinner, less reliable profit.")
    worst = ct[ct.Channel.isin(["Uber Eats","DoorDash","Self-Delivery"]) & (ct.NetProfit<0)].sort_values("NetProfit").head(15)
    st.markdown("**15 largest channel-level losses**")
    st.dataframe(worst[["RestaurantName","Segment","CuisineType","Subregion","Channel","Revenue","NetProfit","Margin"]].style.format({"Revenue":"${:,.0f}","NetProfit":"${:,.0f}","Margin":"{:.1%}"}), width="stretch")

with t6:
    st.markdown("""
**Profit model (validated against the supplied columns, max error $0.005 = rounding):**
- In-Store = Revenue × (1 − COGS − OPEX)
- Uber Eats / DoorDash = Revenue × (1 − COGS − OPEX − Commission)
- Self-Delivery = Revenue × (1 − COGS − OPEX) − Orders × DeliveryCostPerOrder

**Assumptions & limits:** one monthly snapshot (no time series); COGS and OPEX rates are identical across a restaurant's channels; no demand loss is modelled when shifting orders away from aggregators; both aggregators share one CommissionRate per restaurant.
""")
    st.dataframe(f, width="stretch")
    st.download_button("Download filtered channel table (CSV)", ct.to_csv(index=False), "channel_table.csv")
