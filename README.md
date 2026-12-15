# Veteran Benefits & Savings

## The Plan

As a veteran, I want to help other veterans see how much they can spend or save each month. My first calculator subtracted expenses from monthly income. My second estimated take-home pay after taxes. I'm combining them so veterans can enter their annual salary once and use their estimated monthly take-home pay to build a budget. I asked two veterans outside the course to try the app.

Veterans can enter their monthly VA disability payment or estimate it from their rating and dependents. Those using the GI Bill can look up their housing allowance by campus ZIP code. The app adds these benefits to take-home pay, totals the expenses each person enters, and shows how much is left.

My Python code loads a saved copy of the [VA's published disability rates](https://www.va.gov/disability/compensation-rates/veteran-rates/) into the `compensation_rates` table. The housing lookup uses the VA's GI Bill API. For taxes, the app uses [GeoNames ZIP code data](https://www.geonames.org/export/zip/) to identify the state and estimates taxes locally.

The sidebar chatbot guides veterans through their income and expenses. If someone asks about sneakers, the app uses SQL to join `offers` to `brands` by `brand_id` and to `categories` by `category_id`. That lets the app show which companies offer footwear discounts. The AI ranks matching offers from the directory so the veteran can go straight to relevant links. Eventually, I want the app to check the web regularly for new military discounts.

## How to use it

Enter your annual salary and home or work ZIP code to estimate take-home pay, or enter your actual monthly take-home pay. Add any VA benefits and monthly expenses to see how much you have left. To find military discounts, ask the sidebar assistant about a purchase, such as a pair of sneakers.

Run these commands from the repository root.

```powershell
uv sync --frozen
uv run marimo run app.py
```

See the [application guide](GUIDE.md) for setup, sources, limitations, and verification commands. This repository brings together the [original prototype](https://github.com/KevinSun2/KevinSun2.github.io/tree/25e0cf10af4312863680f7776854d68262023506/veterans-app) and the [course project plan](https://github.com/KevinSun2/oim7510/blob/2a3c4e73f6dbc9721354746e4e06696a4ce42147/projects/veteran-benefits-savings/README.md).

## The people who tried it

Two fellow veterans who live in different states tried the app and gave me feedback.
