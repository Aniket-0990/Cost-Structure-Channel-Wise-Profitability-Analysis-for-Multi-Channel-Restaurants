# SkyCity Auckland – Channel-Wise Profitability (End-to-End Data Science Project)

## Folder
| File | Purpose |
|---|---|
| `data/SkyCity_Auckland_Restaurants___Bars.csv` | Dataset (1,696 restaurants × 30 columns) |
| `analysis.py` | Reusable functions: validation, channel table, KPIs, break-evens, what-if |
| `run_analysis.py` | Runs the full analysis → `figures/`, `tables/`, `results.json` |
| `app.py` | Streamlit dashboard (filters, waterfall, heatmaps, what-if sliders) |
| `SkyCity_Research_Paper.docx` | Research paper (EDA, insights, recommendations) |
| `SkyCity_Executive_Summary.docx` | Non-technical summary for government stakeholders |

## Run it
```bash
pip install -r requirements.txt
python run_analysis.py        # regenerates figures, tables, results.json
streamlit run app.py          # opens the dashboard in your browser
```
Deploy free: push this folder to GitHub → https://share.streamlit.io → select `app.py`.

## Skills used (for your resume)
Python · pandas · NumPy · data validation · EDA · feature engineering (restaurant×channel long format) ·
KPI design · sensitivity / what-if analysis · break-even analysis · Matplotlib/Seaborn · Plotly · Streamlit · technical writing.

## Resume line (example)
"Built an end-to-end analytics project on 1,696 restaurant branches showing aggregators generate 61% of orders but 5% of profit;
delivered a Streamlit what-if dashboard, research paper and executive summary."

## Try next
1. Add a tab showing the top 20 restaurants to move from aggregator to self-delivery.
2. Add channel-specific OPEX assumptions as a sidebar slider.
3. Write a unit test for `validate_profits`.
