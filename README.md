# MarketMind AI

MarketMind AI is a local marketing intelligence dashboard for exploring transaction data, finding customer groups, surfacing product recommendations, and turning observed behavior into testable campaign ideas.

## Features

- Overview of unique customers, products, measured revenue, order value, monthly revenue, and leading products.
- Two selectable interface appearances: **SaaS clair** and **Nuit analytique**. The theme switch is in the sidebar and updates charts and page surfaces.
- CSV and Excel transaction import with column-name mapping, category retention, date and numeric parsing, missing-row removal, and invalid quantity filtering.
- Customer purchasing summaries and downloadable cleaned data.
- K-Means customer segmentation based on order activity, revenue, and units, with data-derived segment descriptions and silhouette score.
- Product recommendations informed by popularity and products bought by customers with overlapping purchase histories; cold starts use overall popularity.
- The AI assistant can suggest products by matching a stated need to product descriptions and considering a budget, average observed price, or popularity. Category questions are answered only when the uploaded file contains a `Category` column.
- A time ordered Random Forest monthly revenue forecast with holdout MAE. Requires sufficient dated history and clearly labels predictions as estimates.
- Evidence-based campaign ideas with opportunity, evidence, action, audience, objective, and KPIs.
- A local rule-based assistant that reads the currently loaded dataset. No paid API credentials are needed.
- Included synthetic sample data generator (240 customers, 8 products, 2024–2025 transaction dates).

## Technology

Python 3.11+, Streamlit, Pandas, NumPy, scikit-learn, Plotly, and openpyxl.

## Run locally

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
.\run_marketmind.ps1
```

The launcher starts the local FastAPI service on port 8002 and the Streamlit interface on port 8501. Open the local address printed by Streamlit. FastAPI docs are available at `http://127.0.0.1:8002/docs`. With no upload, metrics start at zero and charts remain empty. Upload `data/samples/marketmind_dunnhumby_food_sample.csv` in the sidebar, or use **Charger Dunnhumby · échantillon réel** when the source files are present under `data/raw`. The prepared CSV contains up to 20,000 actual food transaction lines sampled across the two-year source period and joined to the English product hierarchy. The sample is explicitly labeled; results are not full-dataset totals. `DAY` is a relative index rather than a calendar date, so calendar forecasting is disabled for this source. `data/raw/DUNNHUMBY_SOURCE.md` records provenance and interpretation. Other sample files remain available for interface demonstrations.

## Data format

Uploads must contain `CustomerID`, `Product`, `Quantity`, `UnitPrice`, and `InvoiceDate`. Optional `Category`, `SubCategory`, `InvoiceID`, and `DiscountAmount` columns support category analysis, exact order counts, and net revenue. Superstore `Sales` is treated as a line total and converted to unit price by dividing by `Quantity`; discounts are already reflected in its sales amount. For Dunnhumby, `DEPARTMENT`, `COMMODITY_DESC`, and `SUB_COMMODITY_DESC` become the English category hierarchy; product labels combine the available subcategory description, product code, and package size. `UnitPrice` is derived from `SALES_VALUE / QUANTITY`, a historical net recorded amount per unit, not a current shelf price. Dunnhumby does not provide calendar dates; the app shows relative periods and does not forecast from them. Currency is shown as the unit recorded in the file; MarketMind does not convert currencies. Interactive analysis and assistant requests are limited to 20,000 rows so the app remains responsive.

`marketmind_sample.csv` is synthetic and explicitly identified in the app. The Superstore sample has product categories and is labeled in the interface with its currency and price calculation. The Online Retail II file is a separate extract from the user-provided workbook. Dunnhumby source files are stored locally under `data/raw`; the app loads a deterministic 20,000-row real-data sample on request. Uploaded data is not persisted; it stays in the running Streamlit session.

## Project map

```text
app.py                  Streamlit navigation and page rendering
api.py                  FastAPI endpoints for analytics and the assistant
src/api_client.py       Streamlit-to-FastAPI HTTP client
run_marketmind.ps1      Starts both local application services
src/data.py             Synthetic data and upload validation / cleaning
src/analytics.py        Common revenue, product, and monthly summaries
src/segmentation.py     Scaled K-Means features and segment profiles
src/recommendations.py  Popularity and co-purchase recommendations
src/forecasting.py      Time-ordered monthly forecast and holdout metric
src/marketing.py        Actionable, evidence-linked growth ideas
src/assistant.py        Dataset-grounded local conversational baseline
tests/test_core.py      Data and business-logic checks
```

## Algorithms and interpretation

Segmentation scales per-customer order days, revenue, and units before K-Means. Up to four clusters are used, with cluster labels assigned by relative revenue and order frequency. The app reports silhouette score to give a basic indication of cluster separation. Product recommendations exclude items already purchased by the selected customer, prioritizing items bought by customers with overlapping purchases; if history is absent, popularity is used. Forecasting uses earlier months for training and later observed months for evaluation, with lagged revenue and calendar month features. Its MAE is shown as a historical holdout error, not a guarantee of future accuracy.

## Test

```powershell
python -m pytest
```

## Limitations

- The sample data is synthetic; results from it demonstrate workflows and must not be treated as market facts.
- Exact order value, refunds, margins, campaign attribution, and customer lifetime value require additional source columns and business definitions.
- Forecasts need at least eight months of dated sales. The model is intentionally a lightweight local baseline, not an automated budget allocator.
- Customer segment labels summarize relative activity in the uploaded dataset; they are not externally validated personas.
- The assistant is rule-based behind the FastAPI backend and handles common analytics questions, rather than providing open-ended LLM reasoning.
- Excel uploads require openpyxl. No external API keys are required.
