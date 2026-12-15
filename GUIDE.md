# Application guide

A Python, SQL, and marimo app that combines salary take-home, VA compensation,
GI Bill housing, living costs, and public military discount programs, with an AI setup and savings guide.

## Run it

Run these commands from the repository root.

```powershell
uv sync --frozen
uv run python db/build.py
uv run marimo run app.py
```

`db/build.py` creates `db/database.duckdb` from the files in `db/data/`. The app
also builds it automatically if the file is missing. Stop the app before
rebuilding, because Windows does not let a script replace a database file that
is open.

To edit: `uv run marimo edit app.py`.

```powershell
uv run python check_app.py
uv run python check_finances.py
uv run python check_expenses.py
uv run python check_zip_taxes.py
uv run python check_guide.py
uv run python check_numbers.py
uv run python check_finances.py --live
```

The final command also queries VA's public service. Ordinary checks work offline.
`check_numbers.py` recomputes numbers the app displays with plain Python loops
over the CSV files and compares them with the SQL results.

To refresh the real data, then rebuild:

```powershell
uv run python db/fetch_zip_codes.py
uv run python db/make_data.py
uv run python db/build.py
```
The calculators and the local guide do not need a key. The AI guide needs the owner's OpenRouter key, configured below. No VA or tax-account login is used.

## Enable the AI guide

Reuse an existing local coursework key without printing it. From this app folder:

```powershell
uv run python configure_ai.py --from-env "path\to\coursework\.env"
```

The script first checks that this folder's `.gitignore` lists `.env`, then copies
only `OPENROUTER_API_KEY` into the ignored app `.env`. Database credentials are
not copied. Existing app keys are preserved; add `--replace` when rotating a key.
You can also set the server environment variable directly. Do not put values in
source, `render.yaml`, screenshots, or commits. Replace any key previously
shared in a chat before publishing the app publicly.

`OPENROUTER_MODEL` is optional. When blank, the app reads OpenRouter's key-scoped
`/api/v1/models/user` catalog and chooses an allowed model advertising structured
responses. Requests still respect the teaching account's model/provider
restrictions and require structured-output support with data collection denied.
No restrictions are changed or bypassed. A missing key, restriction, timeout,
or invalid response uses a clearly labeled local guide rather than pretending
an AI call succeeded. The sidebar requests AI rankings when a message matches a spending category.
The session allows up to 20 attempts. Clearing the chat preserves that count.

To verify the live connection using public reference metadata only:

```powershell
uv run python check_guide.py --live
```

## Use the budget assistant

Open the sidebar beside any calculator tab and send a message.

- **Estimate my pay** starts a conversation about salary or a paystub. Salary mode asks for gross pay, location, filing status and deductions, then shows estimated monthly take-home. Paystub mode takes a monthly net amount.
- **VA benefits** walks through an award amount or a disability rating. At the housing question, type **keep** to retain your current housing setting, including a campus ZIP lookup.
- **Expenses** collects the standard monthly costs. Use the Expenses tab to add named costs.
- **Find discounts for sneakers and a vacation** returns links from the military discount directory. You can ask while answering budget questions and resume where you left off.

Reply **back** during a section to revise the previous answer. Review completed sections in the sidebar and click **Apply to my budget** to update the calculator. Clear chat and draft discards conversation history and pending entries. Applied amounts remain in the calculator.

The app interprets financial replies in session. For a discount request, OpenRouter receives recognized category labels, section completion labels and public catalog metadata. Python validates the returned offer IDs, then resolves their links through the DuckDB database. When the provider is unavailable the chat identifies its local directory results.

## Use it

1. In **Income & benefits**, enter annual gross salary and annual deductions
   under Wages & taxes. Enter a five-digit home/work ZIP to select the tax state,
   or use the optional state override. Choose a supported filing status. The breakdown shows
   pretax deductions, federal income tax, a base state income-tax estimate, FICA, and base take-home pay.
   Alternatively select actual monthly take-home pay for the budget.
2. In the same tab, select a VA rating/dependents or enter the actual award.
3. For housing, choose **Look up VA housing rate**. Enter the training campus ZIP (separate from the tax ZIP),
   eligibility tier, unrounded pursuit, and payable days, confirm the supported
   eligibility conditions, then submit. Online-only study uses VA's national
   average without a ZIP. Use 30 payable days for a full VA month and zero for a
   break. Actual-payment entry remains available for exceptions and outages.
4. Open **Expenses**. Enter standard Housing, Utilities, Food, Transportation,
   and Insurance costs. For anything else, enter a name and monthly amount, then
   click **Add additional expense**. Repeat to add subscriptions, loan payments,
   pet care, or other personal categories. Each custom row has a Remove button.
   To replace an entry, remove it and add the revised name/amount. Blank names
   and invalid amounts are rejected. The chart combines repeated names while
   retaining every row in the total. Removing one row leaves the others intact.
5. Open **Budget** to see take-home pay plus benefits/additional income, total
   living costs, remaining funds, and the expense chart. Changes update the
   budget automatically. Payroll deductions are already removed from take-home
   pay; do not enter those deductions again as expenses.
6. Search the military discount directory by company, category, or verification.
   Confirm current terms and eligibility with the provider.

All monetary inputs start at zero. Financial inputs are processed only for the
current session and are not written to files, database records, logs, or commits.
Custom expense rows are also session-only and start empty for a new session.
Salary and deductions are never sent to an external tax API or AI service. Only
the training ZIP goes to VA when an in-person housing lookup is submitted.

## Public data and limits

### GI Bill housing: live VA data

`housing.py` reads VA's public GI Bill Comparison Tool data service:

- `https://api.va.gov/v0/gi/calculator_constants`
- `https://api.va.gov/v0/gi/zipcode_rates/{five-digit-school-zip}`

The standard post-2018 base is `mha_rate`; online-only housing uses half
`AVGVABAH`. The result shows VA's data year, dataset publication date, and lookup
date. Rates are fetched on form submission, not on every salary/expense change.
Invalid ZIPs, network failures, or missing response fields produce an explanation
and pause budget totals instead of silently assuming a housing payment.

The estimate supports standard Chapter 33 college housing for veterans off
active duty who first used benefits on/after January 1, 2018. It adjusts for
eligibility tier, pursuit above half time rounded to the nearest tenth, and
payable days in VA's 30-day month. Use actual award entry for protected rates,
transferred benefits, overseas study, other training programs, or adjustments.
Use the **training location**, not your home ZIP. VA determines the final award.
See [VA housing rules](https://www.va.gov/education/benefit-rates/post-9-11-gi-bill-rates/)
and [GI Bill Comparison Tool](https://www.va.gov/education/gi-bill-comparison-tool/).
This is a public reference lookup; it does not import a personal VA account.

### Salary and taxes: ZIP-selected state, 2026 base estimates

The home/work ZIP selects a state; it is separate from the GI Bill training
campus ZIP. `db/fetch_zip_codes.py` downloads
[GeoNames postal data](https://www.geonames.org/export/zip/) (`US.zip`, under
[CC BY 3.0](https://creativecommons.org/licenses/by/3.0/)), keeps only the ZIP
and state columns for the 50 states and DC, and saves them to
`db/data/zip_codes.csv` with the download date in `db/data/zip_codes_source.json`.
`db/build.py` loads that file into the `zip_codes` table, and `locations.py`
looks up a typed ZIP with a `?` parameter. The download date is not a claim of
postal-data freshness. Leading zeros are preserved. Unknown or
ambiguous codes produce a message, and the optional state override handles
new/missing ZIPs and APO/FPO addresses. Only the 50 states and DC are modeled;
territory tax systems are outside this version. ZIPs do not establish a local
income-tax district. ZIP resolution works offline and sends no location input
to a geocoding service.

`payroll.py` retains the earlier coursework calculator's federal math and
uses `state_taxes.py` for **simplified base state income-tax estimates** across
50 states and DC. This is not a nationwide tax-return or paycheck-withholding
engine. It assumes one W-2 earner under 50, full-year residence/work in the same
state, standard deductions, and a non-earning spouse for joint filing.
Dependent/veteran exemptions, credits, itemized deductions, and other income
are excluded. The default contains no personal ZIP or salary; a positive
salary requires a valid ZIP/state selection. Actual-pay mode remains available
without a ZIP. Cross-state workers and part-year residents should use actual
pay rather than this one-state model.

Federal rules remain in `db/data/tax-rules-2026.json`. State reference data in
`db/data/state-tax-rules-2026.json` is adapted from **paysums.com, 2026 tax tables,
https://paysums.com/open-data/** under CC BY 4.0, using the coursework's published
reference snapshot. It was not fetched with personal salary data. The code does
not copy or run PaySums' licensed calculation engine. The state table year is
shown in the app; Delaware's snapshot is still marked 2025. These 51 state
records have not all been independently audited as complete 2026 tax returns.
The app shows state-specific omissions beside the estimate.

Official-source corrections applied to that snapshot:

- Massachusetts' 2026 surtax threshold: [Mass.gov](https://www.mass.gov/info-details/massachusetts-4-surtax-on-taxable-income).
- Maryland's 2026 standard deduction: [2026 Form MW507](https://www.marylandcomptroller.gov/content/dam/mdcomp/tax/forms/2026/mw507.pdf), $3,400 single and $6,800 joint/head.
- Ohio's $332 base tax above its $26,050 threshold: [Ohio Tax](https://tax.ohio.gov/individual/who-must-file/whats-new).

The model applies published basic deductions/exemptions plus selected state
adjustments: Alabama's sliding standard deduction/federal-tax deduction;
Connecticut's basic exemption phase-out; Maryland's personal exemption
schedule; Massachusetts' one-earner FICA deduction; Pennsylvania's taxable
employee retirement contributions; California/New Jersey HSA add-backs;
South Carolina's income-adjusted deduction; and Wisconsin's sliding deduction.
**All state credits and local taxes/state payroll programs are excluded.**
Some income-related adjustments are also excluded: Connecticut's rate add-back
and recapture, Missouri's federal-tax deduction, Ohio's personal exemptions,
and various high-income phase-outs. Utah's result is before its taxpayer tax
credit. Arkansas' source schedule is marked approximate. These limits can
materially change the result; they are disclosed in the UI, not silently
presented as exact take-home pay. Use actual monthly take-home for a budget
based on the paycheck. State payroll/local amounts can also be included in
annual after-tax payroll deductions when using the base planning mode.

Traditional 401(k) reduces federal income-tax wages but not FICA wages; state
treatment varies. Eligible cafeteria-plan health and HSA payroll deductions
reduce federal and FICA wages. HSA assumes full-year self-only eligibility and
no employer/outside contributions; all contributions share its limit. The app
rejects excess deductions. Additional Medicare uses annual filing-status
thresholds rather than the employer's universal withholding threshold.

VA compensation and GI Bill housing remain outside taxable salary. Monthly
figures average annual estimates over 12 months and round to cents. Independently
rounded rows may differ by a cent. This targets **2026**, not a 2027 projection;
references need review when the year changes. Calculation checks cover ZIP
resolution, all state/status execution paths, independent spot checks, and
actual ZIP changes flowing through the marimo budget. Passing those checks
does not certify a complete state return.

### The DuckDB database

`db/build.py` deletes and rebuilds `db/database.duckdb` from the files in
`db/data/`, checks every table's row count against its file, and counts the
discount join before and after. The app opens the file read-only
(`benefits.py`). The `.duckdb` file is never committed.

| Table | One row represents | Source file |
|---|---|---|
| compensation_rates | A rating and dependent configuration | `compensation_rates.csv` |
| child_additions | An additional child under 18 at a rating | `child_additions.csv` |
| brands | A company in the discount directory | `brands.csv` |
| categories | A directory category | `categories.csv` |
| offers | A public discount program with source URL and review date | `offers.csv` |
| zip_codes | A ZIP code and its state (real data, GeoNames) | `zip_codes.csv` |

`db/make_data.py` writes `brands.csv`, `categories.csv` and `offers.csv` from
`discounts.csv`, the reviewed list of 23 offers. Each company and category gets
an ID number, and `offers.csv` stores those IDs. `db/fetch_zip_codes.py` writes
`zip_codes.csv` from the GeoNames download.

Compensation uses the [published VA table](https://www.va.gov/disability/compensation-rates/veteran-rates/):
99 basic rows (including zero) and 8 child additions, effective December 1, 2026,
reviewed December 3, 2026. It covers spouse, up to two dependent parents, and
children under 18. Actual award entry handles other adjustments. This snapshot
is not refreshed by the housing lookup.

Offers join to brands/categories through foreign keys. Search/filter, ZIP and
compensation queries are parameterized with `?`. Import converts 396 basic-rate fields,
8 addition ratings, and 107 dollar amounts; no CSV rows are skipped. Money is
calculated in integer cents. Twenty-three public discount summaries carry provider
links and review dates; private account pages and redemption codes are not
collected. ID.me/GOVX verification and purchases occur on their sites.

## Planned next

- Mortgage principal, interest, escrow, HOA, and full housing cost.
- Amortization and extra-payment comparisons.
- Other loan balances, rates, payments, and estimated payoff dates.

For now, enter the full housing payment under Housing, and other loan payments
under Transportation or add a custom expense with its own name. Detailed loan tracking is not built yet.

## Deployment and reference maintenance

The root `render.yaml` starts `app.py` as a Python web service from the repository root on Render's free plan.
Its build command is `uv sync --frozen --no-dev && uv run --frozen python db/build.py`, so every deploy rebuilds the database from `db/data/`.
After the service exists, every push to GitHub redeploys it.
The root Blueprint declares `OPENROUTER_API_KEY` with `sync: false`, so a new
service prompts the owner for the secret. For an existing service, add the key
manually in Render Environment settings; Blueprint updates do not add new
`sync: false` values to an already-created service. The value is never committed.

To update compensation, discounts, or taxes: review their linked official
sources, update the reference values and dates in `db/data/`, run
`db/make_data.py` (for discounts) and `db/build.py`, run all six check scripts,
and commit the reviewed change. Do not relabel 2026 tax rules as a later year.
Keep credentials in ignored local environment files, never in source control.
