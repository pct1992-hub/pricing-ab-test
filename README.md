# Pricing A/B Test: A Lower Price Didn't Pay for Itself

**[Open the Live App: Price Test Planner](https://pct1992-pricing-ab-test.streamlit.app)**

Plan your own price test, read the results of one you've run, or explore the one analyzed here. It's free, with nothing to install and no login. If the app is asleep, select the button on the page to wake it.

![The Price Test Planner app, with inputs on the left and the customers and weeks a test needs on the right](reports/images/live_app.png)

In 2003, a consumer lender in South Africa mailed loan offers to 53,810 past customers, each at a randomly chosen interest rate. The interest rate is the price of a loan, so this was a price test on real customers. Dean Karlan and Jonathan Zinman designed and ran the experiment with the lender. This project is an independent analysis of their published data by Peter Thompson.

## The Finding

**Cutting the price didn't pay for itself in this test.** Each 1 point cut in the monthly rate lost 2.20 rand of net revenue per letter sent (95% range: 1.38 to 3.03), about 9% of the average. Net revenue is interest minus past-due amounts.

| For Each 1 Point Cut | Change | 95% Range |
| --- | --- | --- |
| Share who applied (8.4% average) | +0.30 points | +0.20 to +0.40 |
| Interest per offer | -2.64 rand | -3.54 to -1.74 |
| Past due per offer | -0.44 rand | -0.90 to +0.03 |
| **Net revenue per offer** | **-2.20 rand** | **-3.03 to -1.38** |

**Recommendation: keep the normal price for now in all three risk groups.** No lower price clearly beat it. The test was too small within each group to rule out a worthwhile gain at every lower price, so the verdict is "can't tell," not "there is no gain."

![Three charts of the gain in net revenue per offer over the normal price, for low, medium, and high risk. All three ranges are wide and include zero near the normal price.](figures/gain_by_price.png)

## What's Here

| Item | What It Is |
| --- | --- |
| [Live App](https://pct1992-pricing-ab-test.streamlit.app) | Price Test Planner, built with Streamlit |
| [One-Page Recommendation](reports/one_page_recommendation.pdf) | Written for a head of pricing (PDF) |
| [Full Report](https://pct1992-hub.github.io/pricing-ab-test/reports/price_test_report.html) | Findings, method, and limitations, as a web page. Also as a [PDF](reports/price_test_report.pdf) |
| [Dashboard](dashboard/README.md) | Five Power BI pages, with pictures and steps to open the file |
| [Analysis Plan](analysis_plan.md) | Measures, methods, and decision rule, saved before any result was calculated by price |
| [Data and Design Checks](docs/data_and_design_checks.md) | What each column means, and whether the test was sound |
| [Results by Price](docs/results_by_price.md) | Every result, with its range |

## The Common Mistake

**Mixing all customers together makes price look almost three times as powerful as it is.** The lender drew rates at random only within risk groups. Low-risk customers got lower rates, and they were also more likely to apply at any price. This analysis compares customers only within the same risk group and mailing wave.

![Two charts of the share who applied by monthly rate. Mixed together, it falls from 10.7% to 5.2%. Within risk group and wave, it falls from 9.8% to 7.6%.](figures/common_mistake.png)

## Limitations

- One lender in South Africa in 2003, with past customers in good standing and prices far above most loans today. The method carries over to other businesses. The numbers don't.
- Net revenue isn't profit. It leaves out funding, mailing, and staff costs, and past-due amounts cover only the first 7 to 12 months.
- Only 632 letters had a price above normal, and 626 of them came from three branches. This test can't show how customers would respond to a price increase.
- Some customers may never have opened the letter, which makes demand look less sensitive to price than it is.
- The study was published in 2008, so its main findings were known before this analysis.

## How to Repeat the Analysis

1. **Get the code.** Download this repository, then install the packages: `pip install -r requirements.txt`. The app was built with Python 3.13.
2. **Get the data.** The customer-level file isn't in this repository.
   - Open the dataset on [Harvard Dataverse](https://doi.org/10.7910/DVN/VCWHAH).
   - Choose Access File, then ZIP Archive, for "Credit Elasticities - Dataverse Files.zip" (2.8 MB).
   - Fill in the short guestbook form and choose Accept.
   - Save the zip file in `data/raw/`, and leave it zipped. [More about the data](data/README.md).
3. **Run the scripts,** in this order:

   ```
   python scripts/run_data_checks.py
   python scripts/run_results.py
   python scripts/run_forest.py
   python scripts/run_app_tables.py
   ```

4. **Run the tests.** They don't need the data: `python -m pytest`.
5. **Run the app on your computer:** `pip install -r app/requirements.txt`, then `streamlit run app/streamlit_app.py`.
6. **Build the reports.** Install [Quarto](https://quarto.org/docs/get-started/), run `quarto install tinytex` once for the PDFs, then `quarto render reports`. The reports read the grouped tables in `data/processed/`, so this step doesn't need the data either.

## Folders

| Folder | Contents |
| --- | --- |
| `app/` | The Streamlit app |
| `dashboard/` | The Power BI file and pictures of each page |
| `data/processed/` | Grouped results only, with small groups combined |
| `docs/` | Design checks and full results |
| `figures/` | Charts |
| `reports/` | The full report and the one-page recommendation, with their source files |
| `scripts/` | The steps of the analysis, in order |
| `src/pricing_test/` | The code behind the analysis, the app, and the reports |
| `tests/` | Checks on the code, the app, the dashboard, and the reports |

## Credits, Data, and License

**Author of this analysis:** Peter Thompson. [Portfolio](https://www.datascienceportfol.io/pct29)

**Experiment and data:** Dean Karlan and Jonathan Zinman, with the lender.

- **Paper:** Karlan, D., and Zinman, J. (2008). Credit Elasticities in Less-Developed Economies: Implications for Microfinance. *American Economic Review*, 98(3), 1040-1068. https://doi.org/10.1257/aer.98.3.1040
- **Data:** Karlan, Dean; Zinman, Jonathan, 2020, "Credit Elasticities in Less Developed Economies: Implications in Microfinance", Harvard Dataverse, V1. https://doi.org/10.7910/DVN/VCWHAH
- **License:** the data is used under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), the stricter of the two licenses listed with it. It was grouped and analyzed, and no customer records are shared.
