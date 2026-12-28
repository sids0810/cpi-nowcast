# CPI Nowcast

A Python model that predicts the next US Consumer Price Index (CPI) release, for both headline and core inflation, from public data and scraped prices. It can be run on any day of the month, and each forecast states the date it was made and a range, not just a single number.

I'm building it as a learning project: to work with alternative data sources (APIs and web scraping), learn how CPI is actually constructed, and test my forecasts honestly against the official releases.

**Status:** in progress. Stage 1 (understanding the target) is underway. See [Roadmap](#roadmap).

---

## What it predicts

The two numbers in the headline of each BLS CPI release, which are also what markets trade on:

| Target | BLS series | Definition |
|---|---|---|
| **Headline CPI** | `CUSR0000SA0` | CPI-U, US city average, all items, seasonally adjusted, month-over-month % change |
| **Core CPI** | `CUSR0000SA0L1E` | CPI-U, US city average, all items less food and energy, seasonally adjusted, month-over-month % change |

The year-over-year rate is calculated from the non-seasonally adjusted index (`CUUR0000SA0`), so it follows from a forecast of the monthly index level.

The BLS publishes the monthly change rounded to one decimal place. The model forecasts the unrounded change, then turns it into probabilities for each rounded outcome (for example 0.2% vs 0.3%).

---

## How it works

**Bottom-up, by component.** CPI is a weighted average of thousands of prices, grouped into a hierarchy of components. Rather than forecasting headline CPI directly, the model forecasts the main components and combines them using the BLS's official weights (the "relative importance" table). This gives headline and core from the same model and shows what drives each forecast.

**Aggregation layer:** six components that together cover the whole index exactly once (December 2025 weights, percent of all items):

| Group | Component | BLS item code | Weight |
|---|---|---|---|
| Food | Food at home | `SAF11` | 8.325 |
| | Food away from home | `SEFV` | 5.373 |
| Energy | Energy commodities | `SACE` | 3.120 |
| | Energy services | `SEHF` | 3.262 |
| Core | Core goods (commodities less food and energy commodities) | `SACL1E` | 19.176 |
| | Core services (services less energy services) | `SASLE` | 60.744 |
| | **Total** | | **100.000** |

Headline uses all six. Core uses the two core components, which add up to 79.919.

**Detail series**, to be modelled individually because they drive most of the monthly surprises or have good outside data:

| Series | BLS item code | Weight | Planned data source |
|---|---|---|---|
| Gasoline (all types) | `SETB01` | 2.895 | Weekly retail gas prices |
| Shelter | `SAH1` | 35.625 | Market rent indices (lead CPI shelter) |
| Rent of primary residence | `SEHA` | 7.840 | Market rent indices |
| Owners' equivalent rent of residences | `SEHC` | 26.204 | Market rent indices |
| New vehicles | `SETA01` | 3.838 | To be decided |
| Used cars and trucks | `SETA02` | 2.759 | Wholesale used-car index |
| Apparel | `SAA` | 2.368 | Possible scraping target |
| Airline fares | `SETG01` | 0.881 | Possible scraping target |
| Medical care services | `SAM2` | 6.935 | Trend model |

Shelter alone is about 36% of headline and 45% of core. Gasoline is under 3% of the index but moves so much month to month that it drives a large share of headline surprises.

**Benchmarks.** The model has to beat simple baselines (last month's change, recent averages) and the Cleveland Fed's public inflation nowcast. If it can't, it isn't adding anything.

---

## Roadmap

- [x] **Stage 0, setup:** repository, virtual environment, API keys
- [ ] **Stage 1, understand the target:** download CPI history *(done)*, calculate month-over-month changes, rebuild headline and core from components and compare with the published numbers
- [ ] **Stage 2, baselines:** simple forecasts, backtested
- [ ] **Stage 3, energy:** gasoline prices to the gasoline component
- [ ] **Stage 4, shelter:** market rent indices with a lag model
- [ ] **Stage 5, used cars:** wholesale used-car prices
- [ ] **Stage 6, scraping:** grocery prices first, then possibly airfares or apparel
- [ ] **Stage 7, `predict.py`:** run on any day, print headline and core forecasts with a component breakdown, range and as-of date
- [ ] **Stage 8, evaluation:** point-in-time backtest, comparison with the Cleveland Fed nowcast, and a live comparison with prediction-market odds

---

## Project structure

```
cpi-nowcast/
├── utils.py         # shared paths (data, raw, charts)
├── series.py        # BLS item codes; builds seasonally adjusted and non-adjusted series IDs from them
├── fetch_bls.py     # downloads CPI history from the BLS API in 20-year chunks, caches it, and builds cpi.csv
├── data/
│   ├── raw/bls/     # cached raw API responses (not committed)
│   ├── reference/
│   │   └── cpi_relative_importance_dec2025.xlsx   # BLS weights, December 2025
│   └── cpi.csv      # one row per series per month: series_id, date, index_value
└── charts/
```

---

## Setup

Requires Python 3.13. Commands are for Windows PowerShell.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install requests pandas numpy matplotlib
```

**BLS API key:** register for a free key for the BLS Public Data API (version 2), then store it as an environment variable, never in code:

```powershell
setx BLS_API_KEY "your-key"
```

Open a new terminal afterwards (or restart Visual Studio, if you run scripts from it) so the variable is picked up.

## Running

```powershell
python fetch_bls.py   # download CPI history and rebuild data/cpi.csv
```

Raw API responses are cached in `data/raw/bls/`, so reruns don't use up the daily request limit. Delete the cached file for the current year to pick up a newly released month.

---

## Data

**Source:** BLS Public Data API, version 2. 17 items, each downloaded seasonally adjusted (`CUSR0000…`) and not seasonally adjusted (`CUUR0000…`): 34 series in total.

**Coverage:** January 2006 to November 2026, 251 months per series. Version 2 allows up to 50 series and 20 years per request, so the history is downloaded in 20-year chunks.

**Check:** the downloaded seasonally adjusted headline index gives a November 2026 change of −0.08%, which rounds to −0.1% and matches the BLS release.

### Data notes

- **October 2025 is missing for most series.** Because of the federal government shutdown (lapse in appropriations, October 1 to November 12, 2025), the BLS did not collect most October 2025 prices and published no October release. 28 of the 34 series have no October 2025 value. These are kept as missing values, not filled in.
- **Six series do have October 2025 values:** gasoline, new vehicles and used cars (seasonally adjusted and not). These indexes are built entirely from non-survey data the BLS gets from outside sources, so they kept updating while field collection stopped.
- **October and November 2025 are excluded from evaluation.** October has no data. November's level is built on imputed October prices: the BLS carried prices forward, which its FAQ notes understates changes when prices are rising. December 2025's change starts from that November level and should be checked for distortion.
- **Rent and owners' equivalent rent have extra quirks.** November 2025's one-month change was calculated as the sixth root of a 6-month change, and the April 2026 one-month change is atypical (based on the 12-month change). April 2026 needs to be flagged when modelling shelter.
- **No year-over-year rate for October 2026** for indexes without October 2025 data.
- **Seasonally adjusted data is revised.** The BLS publishes revised seasonal factors each February, so seasonally adjusted history can change after the fact. A point-in-time backtest has to account for this.
- **Weights change each year.** The December 2025 relative-importance table applies to the 2026 data. Forecasts for January 2027 onward need the next year's table.

Source: [BLS, 2025 federal government shutdown impact on the CPI (FAQ)](https://www.bls.gov/cpi/additional-resources/2025-federal-government-shutdown-impact-cpi-faq.htm)

---

## Design decisions

- **Cache raw responses before parsing.** If parsing has a bug, it's fixed and rerun from disk without using up API requests.
- **Don't trust HTTP success alone.** The BLS API can return HTTP 200 with a failed request in its body, so the response's own status is checked before anything is cached.
- **Generate series IDs instead of typing them.** Each item code is stored once, and both seasonally adjusted and non-adjusted IDs are built from it, so the two versions can't drift apart.
- **Store data in long format.** One row per series per month makes it easy to add series later without changing the table's columns.
- **Never fill missing data.** Gaps stay as missing values and the affected months are excluded from evaluation, so the model is never scored against numbers that don't exist.

---

## Learning journey

This is my second project built the same way as my [FOMC Statement Tracker](https://github.com/sids0810/fomc-tracker): I learn by building, and I write the code myself. An AI tutor (Claude) explains concepts, breaks each stage into steps, and reviews my code, pointing out bugs and explaining why they happen, without writing the solutions for me. The tutor also helped draft this README from my code and results.

What I've learned so far:

- **How CPI is built:** the component hierarchy, relative-importance weights, CPI-U vs CPI-W, seasonally adjusted vs non-adjusted data, and why markets trade the seasonally adjusted monthly change
- **Working with a POST API:** request bodies in JSON, exact field names from the documentation, per-request and daily limits, and checking the response's own status
- **Reading an unfamiliar response:** drilling into nested lists and dictionaries one level at a time, and checking types and order before writing a parser
- **Off-by-one errors:** counting years inclusively when splitting requests into chunks
- **Git housekeeping:** finding and removing repositories created in the wrong folder, and moving a repository without losing its history

---

## Data and licenses

- **CPI data and weights:** U.S. Bureau of Labor Statistics, Consumer Price Index.
- **Code:** MIT License.