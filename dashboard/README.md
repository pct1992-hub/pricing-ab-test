# Price Test Results Dashboard

A Power BI dashboard that presents the results of the loan price test. The [Price Test Planner app](https://pct1992-pricing-ab-test.streamlit.app) is the companion tool for planning and reading your own test. The app is free and needs no login. If it's asleep, select the button on the page to wake it.

**Author:** Peter Thompson. **Experiment and data:** Dean Karlan and Jonathan Zinman designed and ran the experiment with the lender.

## Pages

| Page | What It Shows |
| --- | --- |
| Result | Net revenue per offer at each price, the normal price, the highest estimate, and the recommendation |
| Demand Curve | Share who applied, amount borrowed, and interest at each price |
| The Common Mistake | The same applications with and without separating risk groups |
| Test Health | How alike customers were at each price, offers behind each price, and where the test was too small |
| Method and Limitations | How the test worked, how it was analyzed, limits, credits, and links |

## How to Open It

1. Install Power BI Desktop (free, Windows only).
2. Download this repository and open `dashboard/price_test_results.pbip`.
3. Select **Refresh**. If Power BI asks how to connect to `raw.githubusercontent.com`, choose **Anonymous**, then **Connect**.

## Data

The dashboard reads the grouped tables in `data/processed/` from this repository's main branch. It holds no customer records. To read them from somewhere else, change the `DataUrl` parameter under **Transform Data**.

The average rate and share who applied by risk group, on The Common Mistake page, come from `docs/data_and_design_checks.md`.
