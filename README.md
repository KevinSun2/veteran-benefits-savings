# Veteran Benefits & Savings

## The Plan

As a veteran, I want to help other veterans see how much they can spend or save each month. My first calculator subtracted expenses from monthly income. My second estimated take-home pay after taxes. I'm combining them so veterans can enter their annual salary once and use their estimated monthly take-home pay to build a budget. I asked two veterans outside the course to try the app.

Veterans can enter their monthly VA disability payment or estimate it from their rating and dependents. Those using the GI Bill can look up their housing allowance by campus ZIP code. The app adds these benefits to take-home pay, totals the expenses each person enters, and shows how much is left.

My Python code loads a saved copy of the [VA's published disability rates](https://www.va.gov/disability/compensation-rates/veteran-rates/) into the `compensation_rates` table. The housing lookup uses the VA's GI Bill API. For taxes, the app uses [GeoNames ZIP code data](https://www.geonames.org/export/zip/) to identify the state and estimates taxes locally.

The sidebar chatbot guides veterans through their income and expenses. If someone asks about sneakers, the app uses SQL to join `offers` to `brands` by `brand_id` and to `categories` by `category_id`. That lets the app show which companies offer footwear discounts. The AI ranks matching offers from the directory so the veteran can go straight to relevant links. Eventually, I want the app to check the web regularly for new military discounts.

## How to use it

- **Product:** https://veteran-benefits-savings.onrender.com
- **Walkthrough video:** link added after recording (due December 17)

Enter your annual salary and home or work ZIP code to estimate take-home pay, or enter your actual monthly take-home pay. Add any VA benefits and monthly expenses to see how much you have left. To find military discounts, ask the sidebar assistant about a purchase, such as a pair of sneakers.

The app runs on Render's free plan, so the first visit after a quiet period can take about a minute to load.

To run it on your own computer, use these commands from the repository root.

```powershell
uv sync --frozen
uv run python db/build.py
uv run marimo run app.py
```

See the [application guide](GUIDE.md) for setup, sources, limitations, and verification commands. This repository brings together the [original prototype](https://github.com/KevinSun2/KevinSun2.github.io/tree/25e0cf10af4312863680f7776854d68262023506/veterans-app) and the [course project plan](https://github.com/KevinSun2/oim7510/blob/2a3c4e73f6dbc9721354746e4e06696a4ce42147/projects/veteran-benefits-savings/README.md).

## The people who tried it

Two fellow veterans who live in different states tried the app. Each one entered their own VA disability rating, pay information and ZIP code to see their monthly budget. Then they opened the military discounts the app found and confirmed that they qualify for them. Their main request was more links to discounts.

## How I know these numbers are right

[`check_numbers.py`](https://github.com/KevinSun2/veteran-benefits-savings/blob/8108b40153ccf6552ed18bd2a2925a9f2fb3fdd6/check_numbers.py) recomputes numbers the app shows with plain Python and compares them with SQL. It reads the same CSV files in `db/data/` that `db/build.py` loads into DuckDB. The Python side uses `for` loops and never opens the database.

The main check is the Military discounts tab. When I choose **Category: Travel**, the app shows **3 matching offers**. The SQL join returns American Forces Travel, GOVX Travel and ID.me Travel. My [Python loop](https://github.com/KevinSun2/veteran-benefits-savings/blob/8108b40153ccf6552ed18bd2a2925a9f2fb3fdd6/check_numbers.py#L25-L37) goes through `offers.csv`, looks up each offer's `category_id` in `categories.csv`, keeps the Travel offers, and finds the same three companies.

Output of `uv run python check_numbers.py`:

```text
Travel companies (Python): American Forces Travel, GOVX Travel, ID.me Travel
Travel companies (SQL):    American Forces Travel, GOVX Travel, ID.me Travel

Displayed number                                                 Python          SQL  Match
Military discounts, category = Travel: matching offers                3            3  YES
Military discounts, category = All categories: matching offers           23           23  YES
VA basic monthly estimate, 70% + spouse + 3 children          $2,306.55    $2,306.55  YES
GeoNames ZIP codes loaded                                        40,977       40,977  YES

All recomputed numbers agree with SQL.
```

`db/build.py` also stops if any table's row count differs from its file, and it counts the discount join before and after: 23 offers before the join and 23 rows after it, so the join doesn't drop or repeat any offer.

## Your SQL join and your AI step

### The SQL join

[`search_offers` in `benefits.py`](https://github.com/KevinSun2/veteran-benefits-savings/blob/8108b40153ccf6552ed18bd2a2925a9f2fb3fdd6/benefits.py#L89-L102) runs this query whenever the veteran types in the search box or changes a filter on the Military discounts tab ([the cell that calls it](https://github.com/KevinSun2/veteran-benefits-savings/blob/8108b40153ccf6552ed18bd2a2925a9f2fb3fdd6/app.py#L285-L299)).

```sql
SELECT b.name AS Company, c.name AS Category, o.description AS Offer,
       o.eligibility AS Eligibility, o.verification AS Verification,
       o.source_url AS Source, o.checked_on AS Checked
FROM offers AS o
JOIN brands AS b ON b.brand_id = o.brand_id
JOIN categories AS c ON c.category_id = o.category_id
WHERE (? = 'All categories' OR c.name = ?)
  AND (? = 'All methods' OR o.verification = ?)
  AND (? = '' OR instr(lower(b.name || ' ' || o.description || ' ' || o.eligibility), lower(?)) > 0)
ORDER BY b.name
```

The `offers` table stores a `brand_id` and a `category_id` instead of the company and category names. The join uses those numbers to bring back the company name from `brands` and the category name from `categories`. That gives the veteran one readable row per offer, with its source link. Each `?` receives what the veteran picked or typed, so their text never becomes part of the SQL. The join returns 23 rows from 23 offers, so it doesn't drop or repeat any offer.

The sidebar assistant uses the same join in [`offer_candidates`](https://github.com/KevinSun2/veteran-benefits-savings/blob/8108b40153ccf6552ed18bd2a2925a9f2fb3fdd6/ai_guide.py#L98-L120) to collect the offers in the spending categories the veteran mentions.

### The AI step

When a veteran types a spending need in the sidebar, such as "Find discounts for sneakers and a vacation", the app does this ([the sidebar cell](https://github.com/KevinSun2/veteran-benefits-savings/blob/8108b40153ccf6552ed18bd2a2925a9f2fb3fdd6/app.py#L326-L330), [`guide_actions`](https://github.com/KevinSun2/veteran-benefits-savings/blob/8108b40153ccf6552ed18bd2a2925a9f2fb3fdd6/guide_ui.py#L116-L127)):

1. [`detect_goals`](https://github.com/KevinSun2/veteran-benefits-savings/blob/8108b40153ccf6552ed18bd2a2925a9f2fb3fdd6/ai_guide.py#L83-L95) matches words like "sneakers" and "vacation" to fixed categories (Footwear, Travel) inside the app. The veteran's own words never leave the app.
2. [`offer_candidates`](https://github.com/KevinSun2/veteran-benefits-savings/blob/8108b40153ccf6552ed18bd2a2925a9f2fb3fdd6/ai_guide.py#L98-L120) runs the SQL join to get every offer in those categories.
3. [`build_request`](https://github.com/KevinSun2/veteran-benefits-savings/blob/8108b40153ccf6552ed18bd2a2925a9f2fb3fdd6/ai_guide.py#L123-L160) sends OpenRouter's `deepseek/deepseek-v4.1-flash-1017` model only the category names and the public offer list: ID, company, program and eligibility text. No income, expenses, ZIP codes or other personal values are sent.
4. The model returns up to six offer IDs, ranked by how well each program fits what the veteran asked for.
5. [`validate_reply`](https://github.com/KevinSun2/veteran-benefits-savings/blob/8108b40153ccf6552ed18bd2a2925a9f2fb3fdd6/ai_guide.py#L163-L187) rejects the answer if any ID is not one of the offers SQL returned, or if the answer contains links or dollar figures.
6. [`selected_offers`](https://github.com/KevinSun2/veteran-benefits-savings/blob/8108b40153ccf6552ed18bd2a2925a9f2fb3fdd6/ai_guide.py#L284-L297) looks up each accepted ID with SQL. Every link the veteran clicks comes from my database, never from the model.

If the key is missing, the service fails, or the answer is invalid, [`local_step`](https://github.com/KevinSun2/veteran-benefits-savings/blob/8108b40153ccf6552ed18bd2a2925a9f2fb3fdd6/ai_guide.py#L270-L281) shows the same SQL matches in directory order, labeled "Local guide (AI unavailable)".

**Why the product needs AI:** Keywords can find the right category, but they can't judge which program in that category best fits the request. The model reads each program's public description and eligibility and puts the best matches first, so the veteran goes straight to the most relevant links. This will matter more as the directory grows.

### The real data

The `zip_codes` table holds real data from [GeoNames US postal codes](https://www.geonames.org/export/zip/) (CC BY 3.0). My script [`db/fetch_zip_codes.py`](https://github.com/KevinSun2/veteran-benefits-savings/blob/main/db/fetch_zip_codes.py) downloads [US.zip](https://download.geonames.org/export/zip/US.zip) and keeps only the ZIP and state columns for the 50 states and DC. It saves the result to `db/data/zip_codes.csv`. I downloaded it on December 14, 2026. `db/build.py` loads it into DuckDB, and [`zip_states`](https://github.com/KevinSun2/veteran-benefits-savings/blob/8108b40153ccf6552ed18bd2a2925a9f2fb3fdd6/locations.py#L17-L26) looks up the veteran's ZIP with `?` to pick the state for the tax estimate.

## The verification question

**What the AI gave me:** The coding assistant I used before (ChatGPT) built my database inside `benefits.py`. Every time the app started, it loaded my CSV files from a `data/` folder into a temporary SQLite database in memory. The ZIP code file was saved in that folder with no script showing how it was made. The app worked, and its checks passed.

**What I changed:** I compared that setup with the assignment's database rules and saw that it didn't meet them. It had no `db/build.py`, no DuckDB file, and no script of my own that loads the real data. In commits [5bf2e5a](https://github.com/KevinSun2/veteran-benefits-savings/commit/5bf2e5a7cb38e63d0140e2365f8f2a165a38e3e9) and [8108b40](https://github.com/KevinSun2/veteran-benefits-savings/commit/8108b40153ccf6552ed18bd2a2925a9f2fb3fdd6), `db/fetch_zip_codes.py` downloads the GeoNames file, `db/make_data.py` writes the three discount tables, and `db/build.py` builds `db/database.duckdb`. The app now opens that file read-only.

**How I knew it was right:** I ran all six check scripts again, and they passed. The discount join still returns 23 rows from 23 offers, and Python and SQL find the same 3 travel offers. The new GeoNames download matched the old ZIP file for 40,976 of 40,977 ZIP codes. The one difference was 89109, the Las Vegas Strip, which the new download lists under Hawaii. Published ZIP directories list 89109 in Clark County, Nevada, so I kept Nevada with a documented correction in [`db/fetch_zip_codes.py`](https://github.com/KevinSun2/veteran-benefits-savings/blob/main/db/fetch_zip_codes.py), and `check_zip_taxes.py` now checks that ZIP.

## Going further

I added live API data next to my own database. When a veteran using the GI Bill chooses **Look up VA housing rate** and submits a campus ZIP, [`housing.py`](https://github.com/KevinSun2/veteran-benefits-savings/blob/8108b40153ccf6552ed18bd2a2925a9f2fb3fdd6/housing.py) asks VA's public GI Bill Comparison Tool service for that ZIP's monthly housing rate. For online-only classes, it uses VA's national average. The app shows VA's data year and publication date. It adjusts the rate for the GI Bill tier, enrollment and payable days, then adds it to the budget. If VA's service is down, the app says so and pauses the totals instead of guessing. `uv run python check_finances.py --live` checks the live connection.

I also added a script that refreshes the real data table. `db/fetch_zip_codes.py` downloads the latest GeoNames file, and `db/build.py` reloads it.

Next, I want the app to search the web for new military discounts and add them to the directory after I review them. I haven't built that yet.
