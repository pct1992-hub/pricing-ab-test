# Price Test Results Dashboard

A Power BI dashboard that presents the results of the loan price test. The [Price Test Planner app](https://pct1992-pricing-ab-test.streamlit.app) is the companion tool for planning and reading your own test. The app is free and needs no login. If it's asleep, select the button on the page to wake it.

**Author:** Peter Thompson. **Experiment and data:** Dean Karlan and Jonathan Zinman designed and ran the experiment with the lender.

## Pages

The pictures show the high risk group. In Power BI, the **Risk Group** buttons switch the charts to low, medium, or high.

### Result

Net revenue per offer at each price, the normal price, the highest estimate, and the recommendation.

![Result page: each 1 point cut in the monthly rate lost 2.20 rand per offer, and no lower price clearly beat the normal price](pictures/1_result.jpg)

### Demand Curve

Share who applied, amount borrowed, and interest at each price.

![Demand Curve page: applications rise only slightly as the price falls, while interest per offer drops](pictures/2_demand_curve.jpg)

### The Common Mistake

The same applications with and without separating risk groups.

![The Common Mistake page: mixing risk groups makes price look almost three times as powerful as it is](pictures/3_the_common_mistake.jpg)

### Test Health

How alike customers were at each price, offers behind each price, and where the test was too small.

![Test Health page: customers looked alike at every price, but each risk group had too few offers to settle the question](pictures/4_test_health.jpg)

### Method and Limitations

How the test worked, how it was analyzed, limits, credits, and links.

![Method and Limitations page](pictures/5_method_and_limitations.jpg)

## How to Open It

1. Install Power BI Desktop (free, Windows only).
2. Download this repository and open `dashboard/price_test_results.pbip`.
3. Select **Refresh now** at the top. The file starts empty and loads its data from this repository. If Power BI asks how to connect to `raw.githubusercontent.com`, choose **Anonymous**, then **Connect**.

## Data

The dashboard reads the grouped tables in `data/processed/` from this repository's main branch. It holds no customer records. To read them from somewhere else, change the `DataUrl` parameter under **Transform Data**.

The average rate and share who applied by risk group, on The Common Mistake page, come from `docs/data_and_design_checks.md`.
