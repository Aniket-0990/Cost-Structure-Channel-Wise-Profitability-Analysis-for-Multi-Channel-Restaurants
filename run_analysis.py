"""Runs the full EDA + channel analysis; writes figures/, tables/ and results.json"""
import os, json, numpy as np, pandas as pd
os.chdir(os.path.dirname(os.path.abspath(__file__)))  # always run relative to this folder
os.makedirs("figures", exist_ok=True); os.makedirs("tables", exist_ok=True)
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, seaborn as sns
from analysis import *

sns.set_theme(style="whitegrid", font_scale=0.95)
COL = {"In-Store": "#2a9d8f", "Uber Eats": "#264653", "DoorDash": "#e76f51", "Self-Delivery": "#e9c46a"}
df = load_data(); ct = build_channel_table(df); S = channel_summary(ct)
R = {}

# 1. validation
R["validation_max_err"] = validate_profits(df).round(4).to_dict()
R["n_restaurants"] = len(df); R["n_missing"] = int(df.isna().sum().sum())
R["dup_names"] = int(df.RestaurantName.duplicated().sum())
R["total_orders"] = int(df.MonthlyOrders.sum()); R["total_revenue"] = float(S.Revenue.sum())
R["total_profit"] = float(S.NetProfit.sum())
# outliers (IQR) on per-order profit
out = {}
for ch, g in ct.groupby("Channel"):
    q1, q3 = g.ProfitPerOrder.quantile([.25, .75]); i = q3 - q1
    out[ch] = int(((g.ProfitPerOrder < q1 - 1.5*i) | (g.ProfitPerOrder > q3 + 1.5*i)).sum())
R["iqr_outliers"] = out
R["min_margin"] = ct.groupby("Channel").Margin.min().round(3).to_dict()
R["max_margin"] = ct.groupby("Channel").Margin.max().round(3).to_dict()
S.round(4).to_csv("tables/channel_summary.csv"); R["summary"] = S.round(4).reset_index().to_dict("records")

# 2. channel x segment / cuisine
seg = ct.groupby(["Segment", "Channel"]).apply(lambda g: g.NetProfit.sum()/g.Revenue.sum(), include_groups=False).unstack()[CHANNELS]
cui = ct.groupby(["CuisineType", "Channel"]).apply(lambda g: g.NetProfit.sum()/g.Revenue.sum(), include_groups=False).unstack()[CHANNELS]
sub = ct.groupby(["Subregion", "Channel"]).apply(lambda g: g.NetProfit.sum()/g.Revenue.sum(), include_groups=False).unstack()[CHANNELS]
seg.round(4).to_csv("tables/margin_by_segment.csv"); cui.round(4).to_csv("tables/margin_by_cuisine.csv"); sub.round(4).to_csv("tables/margin_by_subregion.csv")
R["seg_margin"] = seg.round(4).to_dict("index"); R["cuisine_margin"] = cui.round(4).to_dict("index"); R["sub_margin"] = sub.round(4).to_dict("index")
loss_seg = ct.groupby(["Segment", "Channel"]).Loss.mean().unstack()[CHANNELS]
R["loss_share_segment"] = loss_seg.round(3).to_dict("index")
seg_info = df.groupby("Segment").agg(n=("RestaurantID","count"), COGS=("COGSRate","mean"), OPEX=("OPEXRate","mean"),
        InStoreShare=("InStoreShare","mean"), AOV=("AOV","mean"), Orders=("MonthlyOrders","mean"))
seg_info["Contribution"] = 1 - seg_info.COGS - seg_info.OPEX
R["seg_info"] = seg_info.round(3).to_dict("index")
R["seg_profit"] = ct.groupby(["Segment","Channel"]).NetProfit.sum().unstack()[CHANNELS].round(0).to_dict("index")

# 3. drivers
R["corr_opex_instoreshare"] = round(df.OPEXRate.corr(df.InStoreShare), 3)
R["share_agg_orders"] = float((df.UberEatsOrders + df.DoorDashOrders).sum() / df.MonthlyOrders.sum())
R["share_agg_revenue"] = float(S.loc[["Uber Eats","DoorDash"],"RevenueShare"].sum())
R["share_agg_profit"] = float(S.loc[["Uber Eats","DoorDash"],"NetProfit"].sum() / S.NetProfit.sum())

# 4. breakevens & ROI
be = breakeven_table(df); R["be_comm_mean"] = round(be.BreakevenCommission.mean(), 3)
R["be_comm_below_actual_share"] = float((be.BreakevenCommission < be.ActualCommission).mean())
R["be_comm_by_segment"] = be.groupby("Segment").BreakevenCommission.mean().round(3).to_dict()
R["be_comm_below_actual_by_segment"] = be.assign(x=be.BreakevenCommission < be.ActualCommission).groupby("Segment").x.mean().round(3).to_dict()
R["be_dc_vs_agg_mean"] = round(be.BreakevenDeliveryCost_vs_Aggregator.mean(), 2)
R["be_dc_vs_agg_min"] = round(be.BreakevenDeliveryCost_vs_Aggregator.min(), 2)
R["actual_dc_max"] = float(df.DeliveryCostPerOrder.max()); R["actual_dc_mean"] = round(df.DeliveryCostPerOrder.mean(), 2)
R["sd_beats_agg_share"] = float((be.ActualDeliveryCost < be.BreakevenDeliveryCost_vs_Aggregator).mean())
roi = self_delivery_roi(df, ct); R["sd_roi_median"] = round(roi.median(), 2); R["sd_roi_min"] = round(roi.min(), 2); R["sd_roi_max"] = round(roi.max(), 2)
R["sd_loss_share"] = float(ct[(ct.Channel=="Self-Delivery")].Loss.mean())
R["sd_vs_inst_ppo_gap"] = round(S.loc["In-Store","ProfitPerOrder"] - S.loc["Self-Delivery","ProfitPerOrder"], 2)
R["radius_corr_cost"] = round(df.DeliveryRadiusKM.corr(df.DeliveryCostPerOrder), 3)

# 5. sensitivity
sens = []
for d in np.arange(-0.10, 0.101, 0.02):
    s = channel_summary(build_channel_table(df, commission_delta=d))
    sens.append({"delta": round(d,2), "UE_profit": s.loc["Uber Eats","NetProfit"], "DD_profit": s.loc["DoorDash","NetProfit"],
                 "UE_margin": s.loc["Uber Eats","Margin"], "avg_comm": float((df.CommissionRate+d).mean())})
sens = pd.DataFrame(sens); sens.to_csv("tables/commission_sensitivity.csv", index=False); R["comm_sens"] = sens.round(4).to_dict("records")
dsens = []
for m in [0.5, 1, 1.5, 2, 3, 4]:
    s = channel_summary(build_channel_table(df, delivery_cost_mult=m))
    dsens.append({"mult": m, "SD_profit": s.loc["Self-Delivery","NetProfit"], "SD_margin": s.loc["Self-Delivery","Margin"],
                  "SD_loss_share": s.loc["Self-Delivery","LossMakingShare"]})
R["dc_sens"] = pd.DataFrame(dsens).round(4).to_dict("records")
# commission renegotiation: -5 pts
s5 = channel_summary(build_channel_table(df, commission_delta=-0.05))
R["comm_minus5_gain"] = float(s5.NetProfit.sum() - S.NetProfit.sum())
R["comm_minus5_agg_loss_share"] = {c: float(s5.loc[c,"LossMakingShare"]) for c in ["Uber Eats","DoorDash"]}
# channel mix
R["mix"] = {str(p): [float(x) for x in mix_scenario(df, p)] for p in [0.1, 0.2, 0.3, 0.5]}
R["tail_loss_agg"] = float(-ct[(ct.Channel.isin(["Uber Eats","DoorDash"])) & (ct.NetProfit<0)].NetProfit.sum())
R["gain_agg_profitable"] = float(ct[(ct.Channel.isin(["Uber Eats","DoorDash"])) & (ct.NetProfit>0)].NetProfit.sum())
# Full-service aggregator totals
fs = ct[(ct.Segment=="Full-service") & ct.Channel.isin(["Uber Eats","DoorDash"])]
R["fs_agg_profit"] = float(fs.NetProfit.sum()); R["fs_agg_revenue"] = float(fs.Revenue.sum())

# 6. volatility
vol = ct.groupby("Channel").Margin.agg(["mean","std","min","max"]).reindex(CHANNELS); vol["CV"] = vol["std"]/vol["mean"].abs()
vol["P(loss)"] = ct.groupby("Channel").Loss.mean(); vol.round(4).to_csv("tables/volatility.csv"); R["vol"] = vol.round(4).reset_index().to_dict("records")
segvol = ct.groupby(["Segment","Channel"]).Margin.std().unstack()[CHANNELS]; R["seg_vol"] = segvol.round(3).to_dict("index")

# ---------------- FIGURES ----------------
# F1 profit per order + margin
fig, ax = plt.subplots(1, 3, figsize=(14, 4))
for a, c, t, f in zip(ax, ["ProfitPerOrder","Margin","NetProfit"], ["Net profit per order ($)","Channel margin (%)","Total net profit ($, all restaurants)"], [lambda v:v, lambda v:v*100, lambda v:v]):
    a.bar(CHANNELS, f(S[c]), color=[COL[x] for x in CHANNELS]); a.set_title(t); a.tick_params(axis="x", rotation=20)
    for i, v in enumerate(f(S[c])): a.text(i, v, f"{v:,.1f}" if c!="NetProfit" else f"{v/1e3:,.0f}k", ha="center", va="bottom" if v>=0 else "top", fontsize=9)
    a.axhline(0, color="k", lw=.6)
plt.tight_layout(); plt.savefig("figures/01_channel_comparison.png", dpi=160); plt.close()
# F2 waterfall (portfolio, per $100 of revenue) per channel
fig, ax = plt.subplots(1, 4, figsize=(15, 4.2), sharey=True)
for a, ch in zip(ax, CHANNELS):
    r = S.loc[ch]; v = [100, -r.COGS/r.Revenue*100, -r.OPEX/r.Revenue*100, -r.Commission/r.Revenue*100, -r.DeliveryCost/r.Revenue*100]
    lab = ["Revenue","COGS","OPEX","Commission","Delivery"]; cum = 0
    for i, (l, x) in enumerate(zip(lab, v)):
        if i == 0: a.bar(i, x, color="#6c757d"); cum = x
        else: a.bar(i, x, bottom=cum, color="#c1121f" if x<0 else "#2a9d8f"); cum += x
    a.bar(5, cum, color=COL[ch] if cum>=0 else "#c1121f"); a.text(5, cum, f"{cum:.1f}", ha="center", va="bottom" if cum>=0 else "top", fontsize=9, fontweight="bold")
    a.set_xticks(range(6)); a.set_xticklabels(lab+["Net"], rotation=45, ha="right"); a.set_title(ch); a.axhline(0,color="k",lw=.6)
ax[0].set_ylabel("Dollars kept per 100 dollars of gross revenue"); plt.tight_layout(); plt.savefig("figures/02_margin_waterfall.png", dpi=160); plt.close()
# F3 heatmaps
fig, ax = plt.subplots(1, 2, figsize=(14, 4.6))
sns.heatmap(seg*100, annot=True, fmt=".1f", cmap="RdYlGn", center=0, ax=ax[0], cbar_kws={"label":"Margin %"}); ax[0].set_title("Channel margin (%) by segment"); ax[0].set_ylabel("")
sns.heatmap(cui*100, annot=True, fmt=".1f", cmap="RdYlGn", center=0, ax=ax[1], cbar_kws={"label":"Margin %"}); ax[1].set_title("Channel margin (%) by cuisine"); ax[1].set_ylabel("")
for a in ax: a.set_xlabel("")
plt.tight_layout(); plt.savefig("figures/03_heatmaps.png", dpi=160); plt.close()
# F4 margin distributions
fig, ax = plt.subplots(figsize=(9, 4.5)); sns.boxplot(data=ct, x="Channel", y=ct.Margin*100, order=CHANNELS, palette=COL, ax=ax, hue="Channel", legend=False)
ax.axhline(0, color="r", ls="--", lw=1); ax.set_ylabel("Margin per restaurant (%)"); ax.set_title("Margin distribution across 1,696 restaurants"); plt.tight_layout(); plt.savefig("figures/04_margin_distribution.png", dpi=160); plt.close()
# F5 breakeven commission by segment
fig, ax = plt.subplots(figsize=(8, 4.3)); sns.boxplot(data=be, x="Segment", y=be.BreakevenCommission*100, ax=ax, color="#8ecae6")
ax.axhspan(27, 33, color="#e76f51", alpha=.25, label="Actual commission band (27–33%)"); ax.set_ylabel("Break-even commission (%)"); ax.set_title("Commission at which an aggregator order earns $0"); ax.legend(); plt.tight_layout(); plt.savefig("figures/05_breakeven_commission.png", dpi=160); plt.close()
# F6 commission sensitivity
fig, ax = plt.subplots(figsize=(8, 4.3)); ax.plot(sens.delta*100, sens.UE_profit/1e3, "o-", color=COL["Uber Eats"], label="Uber Eats"); ax.plot(sens.delta*100, sens.DD_profit/1e3, "o-", color=COL["DoorDash"], label="DoorDash")
ax.axhline(0, color="k", lw=.6); ax.axvline(0, color="grey", ls=":"); ax.set_xlabel("Change in commission rate (percentage points)"); ax.set_ylabel("Total net profit ($000)"); ax.set_title("Aggregator profit vs commission change"); ax.legend(); plt.tight_layout(); plt.savefig("figures/06_commission_sensitivity.png", dpi=160); plt.close()
# F7 share of orders vs profit
fig, ax = plt.subplots(figsize=(8, 4.3)); x = np.arange(4); w = .38
ax.bar(x-w/2, S.Orders/S.Orders.sum()*100, w, label="Share of orders", color="#8d99ae"); ax.bar(x+w/2, S.ProfitShare*100, w, label="Share of net profit", color="#2a9d8f")
ax.set_xticks(x); ax.set_xticklabels(CHANNELS); ax.set_ylabel("%"); ax.set_title("Order share vs profit share"); ax.legend(); plt.tight_layout(); plt.savefig("figures/07_orders_vs_profit.png", dpi=160); plt.close()
# F8 loss prone by segment
fig, ax = plt.subplots(figsize=(8, 4.3)); (loss_seg*100).plot(kind="bar", ax=ax, color=[COL[c] for c in CHANNELS]); ax.set_ylabel("% of restaurants losing money"); ax.set_title("Loss-making restaurants by channel & segment"); ax.tick_params(axis="x", rotation=0); plt.tight_layout(); plt.savefig("figures/08_loss_prone.png", dpi=160); plt.close()

json.dump(R, open("results.json","w"), indent=1, default=float)
print(json.dumps({k:R[k] for k in ["validation_max_err","iqr_outliers","share_agg_orders","share_agg_revenue","share_agg_profit"]},indent=1))
print(S.round(3).T.to_string()); print(seg.round(3)); print(cui.round(3)); print(loss_seg.round(3)); print(seg_info.round(3))
for k in ["be_comm_mean","be_comm_below_actual_share","be_comm_by_segment","be_comm_below_actual_by_segment","be_dc_vs_agg_mean","be_dc_vs_agg_min","actual_dc_max","sd_beats_agg_share","sd_roi_median","sd_roi_min","sd_roi_max","sd_loss_share","sd_vs_inst_ppo_gap","comm_minus5_gain","comm_minus5_agg_loss_share","mix","tail_loss_agg","gain_agg_profitable","fs_agg_profit","fs_agg_revenue","corr_opex_instoreshare","radius_corr_cost"]: print(k, R[k])
print(vol.round(3)); print(segvol.round(3)); print(R["dc_sens"]); print(sub.round(3)); print(R["seg_profit"])
