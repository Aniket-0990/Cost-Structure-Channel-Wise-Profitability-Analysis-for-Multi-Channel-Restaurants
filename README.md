# 🍽️ SkyCity Auckland – Channel-Wise Profitability Analysis

An end-to-end data science project that shows **which sales channel actually makes money** for 1,696 Auckland restaurants and bars: In-Store, Uber Eats, DoorDash and Self-Delivery.

> **Key idea:** high order volume does not guarantee profit. Unit economics and margin discipline matter more than sales growth.

![Channel comparison](figures/01_channel_comparison.png)

## Problem
Restaurants have detailed cost data but no side-by-side view of channel profitability. They often scale low-margin channels, such as delivery platforms with high commission, without realising it.

## Objectives
- Compare net profit across the four channels
- Measure margin lost to commission and delivery costs
- Find the most cost-efficient channel for each restaurant type
- Provide evidence for commission negotiation and self-delivery decisions

## Key findings
| Finding | Result |
|---|---|
| Aggregators (Uber Eats + DoorDash) | **61%** of orders, only **5%** of net profit |
| Net profit per order | In-store **$10.31**, Self-delivery **$8.82**, Aggregators **~$0.33** |
| Commission Drag Index | Commission takes **97%** of operating profit on platform orders |
| Full-service restaurants | **Lose money on every aggregator order** (margin −17.5%) |
| Ghost kitchens | Only segment where aggregators are clearly profitable (+15.1%) |
| Segment vs cuisine | Segment cost structure matters far more than cuisine or suburb |
| Self-delivery | Beats the aggregator alternative at **all** restaurants (break-even cost $8–$12 vs max actual $5.31) |
| Commission value | 1 percentage point ≈ **$476k/month**; a 5-point cut ≈ **+30%** total profit |

## Methodology
1. Data quality check and validation of the supplied profit formulas (max error $0.005)
2. Channel margin analysis (profit, margin, profit per order)
3. Cost decomposition and waterfall charts (COGS, OPEX, commission, delivery)
4. Sensitivity analysis: commission rate and delivery cost per order, break-even thresholds
5. Cuisine and segment comparison (heatmaps)
6. Volatility and risk assessment

**KPIs:** Net Profit per Order · Channel Margin % · Commission Drag Index · Self-Delivery ROI · Profit Volatility Score

## Project structure
```
├── data/                               # SkyCity_Auckland_Restaurants___Bars.csv
├── SkyCity_Channel_Profitability.ipynb # Step-by-step Jupyter notebook
├── analysis.py                         # Reusable analysis functions
├── run_analysis.py                     # Generates figures/, tables/, results.json
├── app.py                              # Streamlit dashboard
├── figures/  tables/                   # Generated charts and summary tables
├── SkyCity_Research_Paper.docx         # Research paper
├── SkyCity_Executive_Summary.docx      # Summary for government stakeholders
└── requirements.txt
```

## Dashboard features (Streamlit)
- Channel-wise profit comparison and margin waterfall charts
- Cost component breakdown
- Cuisine, segment and subregion heatmaps
- Filters: channel, cuisine, segment, subregion
- What-if sliders: commission change, delivery cost, channel-mix shift

## Run locally
```bash
git clone https://github.com/<your-username>/skycity-channel-profitability.git
cd skycity-channel-profitability
pip install -r requirements.txt

jupyter notebook SkyCity_Channel_Profitability.ipynb   # notebook
python run_analysis.py                                 # regenerate charts and tables
streamlit run app.py                                   # dashboard
```

## Tech stack
Python · pandas · NumPy · Matplotlib · Seaborn · Plotly · Streamlit · Jupyter

## Limitations
- One monthly snapshot, so no time-series forecasting
- COGS and OPEX rates are the same across a restaurant's channels
- Scenarios assume no customers are lost when leaving aggregators (upper bounds)
- Uber Eats and DoorDash share one commission rate, so their margins are identical

## Author
Your Name · [LinkedIn](https://linkedin.com/in/your-profile) · [GitHub](https://github.com/your-username)

*Dataset: SkyCity Auckland Restaurants & Bars (Unified Mentor project data).*
