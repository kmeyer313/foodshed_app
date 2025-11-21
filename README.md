# Foodshed Farm Totals by County

This project is a small data app that aggregates USDA Census of Agriculture data
by county and year using the NASS QuickStats API and DuckDB for caching.

The first implemented data table is:

**Foodshed Farm Totals by County**

This table provides a county–year profile that includes:

- **Farm operations**
  - Number of farm operations (farms)
  - Farm operations – acres operated
  - Farm operations – area operated, measured in acres / operation

- **Sales by type**
  - CROP TOTALS – SALES, measured in $
  - ANIMAL TOTALS – SALES, measured in $
  - Derived: total sales (crops + animals)
  - Derived: % of sales from crops vs animals

- **Total agricultural products sold**
  - AG PRODUCTS SOLD – SALES, measured in $
  - Derived: average sales per farm (Ag products sold / number of operations)

The app is designed to be **scalable** so additional data tables can be added
later while keeping the same filter UI (state, counties, years, table selection).

---

## Tech Stack

- Python 3
- Streamlit (UI)
- DuckDB (local cache / storage)
- Requests + Tenacity (NASS QuickStats API with retries)
- Pandas
- python-dotenv (for environment variables)

You can edit code with any editor (Sublime, etc.); nothing is IDE-specific.

---

## Project Structure

```
foodshed_app/
  app.py                     # Streamlit UI: filters, table, CSV export, summaries
  quickstats_client.py       # NASS QuickStats client with retries & logging
  db.py                      # DuckDB connection & table helpers
  tables/
    __init__.py
    base_table.py            # Common table abstractions (metrics, table definition)
    foodshed_farm_totals.py  # Foodshed Farm Totals by County implementation
  summaries.py               # Deterministic summaries (Epic 2 hooks)
  requirements.txt
  .env                       # Environment variables (not committed)
  Makefile
  .gitignore
```

---
## Prerequisites
- Python 3 installed (macOS with Homebrew often has `python3`)
- `pip` available
- A USDA NASS QuickStats API key

Because of PEP 668, you should use a **virtual environment**
instead of installing packages into the system Python.

---

## Setup

1. **Clone / open the project directory**
    Navigate there in your terminal.
1. **Create** `.env`
    Create a file called `.env` in the project root:

```
touch .env
```

And add:

```
NASS_API_KEY=YOUR_QUICKSTATS_KEY_HERE
FOODSHED_DUCKDB_PATH=foodshed.duckdb
```
1. **Initialize the virtual environment and install dependencie**s

Using the Makefile:
```
make init
```

Under the hood this runs:
```
python3 -m venv venv
venv/bin/pip install --upgrade pip
venv/bin/pip install -r requirements.txt
```

---

## Running the App

From the project root:
```
make run
```

This will start Streamlit using the virtualenv’s `streamlit`:
- The app will open in your browser (usually at `http://localhost:8501`).
- Or you can paste the URL into your browser manually.

### Manual run (without Makefile)

If you prefer not to use `make`:
```
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

---

## Using the App

1. In the left sidebar:
- Enter the **State** (e.g., `FLORIDA`)
- Enter comma-separated **Counties** (e.g., `Martin, Indian River, Okeechobee, St. Lucie`)
- Choose Census **Years** (defaults to all supported: 1997, 2002, 2007, 2012, 2017, 2022)
- Choose **Data table**: “Foodshed Farm Totals by County”
- Choose **Summaries provider**: currently only a deterministic option is wired in.
- Click **Load data**.
1. The main page will show:
- A l**ong-format results table** with one row per (county, year, metric).
- Columns for `value_raw` and `value_numeric` (preserving suppressed codes).
- A **Download CSV** button to export exactly what you see.
1. At the bottom, you’ll see:
- A simple **“Today vs National” style** deterministic summary.
- A **Trend vs Itself** summary comparing earliest vs latest selected years.
(These summaries are placeholders for the full Epic 2 AI flow, but they are already usable.)

---

## Adding New Data Tables (Design)

The architecture is designed so new tables can be added by:

1. Creating a new module in `tables/`, e.g. `foodshed_production_profile.py`.
1. Defining:
  - A `table_id`, `table_label`.
  - A `metrics` dictionary mapping `metric_id` → `MetricDefinition`.
  - A `fetch_and_build(state_name, counties, years)` function that returns
the same long-format schema used by `foodshed_farm_totals`.
1. Updating the app’s data table selector to include the new table.

The filters (state, counties, years) stay the same; the backend just plugs in a different
table definition.

---

## Troubleshooting
### “externally-managed-environment” error when installing

If you see:
> error: externally-managed-environment
That comes from PEP 668 and means you’re trying to install into the system Python.

**Solution:**

Use the venv + Makefile:
```
make init
```

or manually:
```
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```
### No data returned

Double-check spelling of `state_name` (e.g., `FLORIDA`) and `county_name` (match USDA/NASS names).

Try a single county + single year (e.g., Martin, 2007) to test.

### QuickStats API errors

Make sure `NASS_API_KEY` is set correctly in `.env`.

Check logs in your terminal for the exact QuickStats error message.

---

## Roadmap

- Add Land Use metrics (cropland, pastureland, woodland) to this table once
series definitions are finalized.
- Add Foodshed Production Profile by Commodity Group as a second data table.
- Integrate AI summaries providers (OpenAI, Anthropic) following Epic 2.
- Add basic tests and more structured logging around validation against USDA County Profiles.

---

## Validating Against USDA County Profiles (Example: Martin County, FL, 2007)

The USDA publishes 2-page County Profile PDFs for each Census year. These are
essentially “human-readable” summaries of the same data we pull from QuickStats.

To build confidence in the Foodshed Farm Totals by County table, you can
validate the app’s outputs against the **Martin County, Florida (2007)**
County Profile:

1. **Download the PDF**  
   From the USDA Census of Agriculture County Profiles website, download the
   2007 County Profile PDF for Martin County, Florida.

2. **Run the app for the same geography and year**  
   - State: `FLORIDA`  
   - Counties: `Martin`  
   - Years: `2007`  
   - Data table: **Foodshed Farm Totals by County**

3. **Compare key line items**  
   Confirm that the values in the long-format table match the PDF, allowing for
   minor rounding differences:

   - Number of farm operations  
   - Farm operations – acres operated (or “land in farms” if used)  
   - Farm operations – area operated, measured in acres / operation  
   - CROP TOTALS – SALES, measured in $  
   - ANIMAL TOTALS – SALES, measured in $  
   - AG PRODUCTS SOLD – SALES, measured in $  
   - Derived values:
     - Total sales (crops + animals)
     - % of sales from crops vs animals
     - Average sales per farm (Ag products sold / number of operations)

4. **Investigate any discrepancies**  
   If a value does not match:
   - Check the QuickStats parameters for the metric (source, sector, group,
     commodity, short_desc, domain, unit).
   - Confirm the spelling of `state_name` and `county_name`.
   - Verify that suppression codes (e.g., `(D)`, `(Z)`, `(NA)`) are being handled
     correctly in `value_raw` and `value_numeric`.

Once the Martin County 2007 comparison is satisfactory, the same QuickStats
templates and formulas are reused for all other counties and years, so they can
be treated as canonical for this table.

























