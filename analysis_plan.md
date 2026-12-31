# Analysis Plan: Does a Lower Price Pay for Itself?

**Author:** Peter Thompson
**Status:** Approved December 31, 2026 (UTC), before any result was calculated by price
**Experiment and data:** Dean Karlan and Jonathan Zinman designed and ran the experiment with the lender. This is an independent analysis of their published data (https://doi.org/10.7910/DVN/VCWHAH).

## What Was Known Before This Plan

The study was published in 2008, so its main findings were already known: fewer people applied at higher rates, and interest revenue per offer rose with the rate. This plan can't claim a blind first look. It fixes the measures, methods, and decision rule before this analysis calculates any result by price.

Before writing it, only these were calculated: sample sizes, overall and risk-group totals, how rates were assigned, whether customers looked alike across rates, and how small a change the test could detect. No outcome was split by price.

## Questions

1. Does a lower price bring in enough extra business to pay for itself?
2. Is demand equally sensitive to price cuts and price increases?
3. Which tested price earned the most after losses, in each risk group?
4. Do customer groups respond differently enough to act on?

## Data and Samples

| Sample | Offers | Used For |
| --- | --- | --- |
| At or below the normal rate | 53,178 | Applications |
| At or below the normal rate, no surprise discount | 31,231 | Loan size, revenue, losses, net revenue |
| July pilot wave | 4,958, of which 632 above the normal rate | Price increases (exploratory) |

Customers who didn't apply or borrow stay in every sample, with zero loan, interest, and past-due amounts.

**Comparison groups.** Customers are compared only within the same risk group and mailing wave. The pilot wave is also split by recency (away 0 to 3 months, or 4 or more), because the rates above normal went mostly to customers who had been away longer. This gives 12 comparison groups.

## Measures

**Main measure: net revenue per offer,** in rand. This is gross interest minus the average amount past due over the first 7 to 12 months, averaged over every letter sent.

It isn't profit. The data has no funding, mailing, or staff costs, and past-due amounts stand in for losses.

**Loss cases:** past-due amounts as recorded (base case), half as large, and twice as large.

**Shown beside it:** share who applied, share who borrowed, loan size per offer, gross interest per offer, and past-due amount per offer.

## Price

The price is the monthly rate on the letter. Within one risk group, the rate and the gap from the normal rate carry the same information, because everyone has the same normal rate. The gap is used to pool risk groups and to look for a bend at the normal price.

## Methods

1. **Common mistake first.** Show the application rate by price with no adjustment, then within comparison groups, side by side.
2. **Demand.** Logistic regression of applying on the rate and the comparison groups. Report the change in the application rate per 1 point increase.
3. **Main test.** Linear regression of net revenue per offer on the rate and the comparison groups, over all risk groups. One test, at the 5% level.
4. **Net revenue curve.** For each risk group, a regression of net revenue per offer on a smooth curve in the rate (a restricted cubic spline with three knots, at the 10th, 50th, and 90th percentiles of that group's rates), plus the comparison groups. Read the curve every 0.25 points, from 3.25% up to the normal rate. Each of these prices has at least 118 offers within 0.25 points.
5. **Uncertainty.** Resample whole branches 2,000 times, within each wave. The 95% range for the gain over the normal price is widened to allow for looking at every price in all three risk groups.
6. **Shape check.** Compare the straight-line and curved versions, and report both if they disagree.
7. **Losses.** Judge losses per offer, not per borrower. Borrowers at different prices are different people, so a per-borrower comparison isn't a fair test.

## Decision Rule

Applied to each risk group, comparing the tested price that earned the most with the normal price:

| Verdict | When |
| --- | --- |
| Change the price | The gain is at least 10% of net revenue per offer at the normal price, and at least 1 rand. The 95% range is above zero. The gain stays positive in all three loss cases. |
| Keep the price | The 95% range rules out a gain that large at every lower price. |
| Can't tell | Anything else. Keep the normal price for now, and report the test size that would settle it. |

No price outside the tested range, and no price above normal, will be recommended.

**What this test can detect.** For a 3 point cut, it would find a change in net revenue per offer of about 21% of the average with all risk groups together, 26% for high risk, 52% for medium risk, and 55% for low risk (80% power, 95% confidence, straight-line effect). Smaller gains could be real and still end as "can't tell." This is stated now so that an unclear result isn't a surprise later.

## Price Increases

All 632 offers above the normal rate were in the pilot, and 626 of them were in three branches. The analysis will:

- compare them only with other pilot customers in the same comparison group;
- test for a bend at the normal price by redrawing the rates 2,000 times within those groups, because three branches are too few for the usual branch method;
- label the result as exploratory, with its range, and never use it to support a price increase.

## Customer Groups

Three comparisons, chosen in advance. The outcome is the application rate, because net revenue is too noisy to compare small groups. The three p-values are adjusted with the Holm method.

1. **Risk group:** low, medium, and high.
2. **Recency:** away 0 to 12 months or more than 12 months, **within high risk only.** Nearly every low- and medium-risk customer had borrowed within six months, so recency can't be separated from risk elsewhere.
3. **Past loans:** one or two, or three or more, adjusted for risk group.

One causal forest will then look for other differences, using two-thirds of customers. It counts as useful only if, among the held-out third, customers it ranks as more price sensitive really were, with a 95% range above zero.

**Gender, age, and marital status** won't be used to set a price. They'll be used once, to check whether a recommended price would fall more heavily on some groups than others.

## Checks

- Reproduce the published figures with the authors' own method before relying on this code.
- Repeat the main results without the pilot wave, with the authors' simpler risk and wave controls, and with the customer characteristics added.
- Check that the rate has no link to two things it shouldn't affect: rejection of applicants, and borrowing after the offer deadline.
- Add a control for letters that showed a single example loan length. Those were slightly more common at lower rates.
- Report the monthly funding cost at which the recommendation would flip, because cheaper loans tie up more money.

## Limits Stated in Advance

- One lender in South Africa in 2003, with past customers in good standing and prices far above most loans today.
- Some customers may never have opened the letter, which makes demand look less sensitive than it is.
- Losses are tracked for 7 to 12 months only.
- The data doesn't record each letter's wording or deadline. The authors report that both were random and unrelated to the rate, but this analysis can't check it.
- "No clear difference" doesn't prove there is none.

## Changes to This Plan

Any change after approval will be listed here with its date and reason, and labeled in the report.

- **December 31, 2026:** Added a second look at the published estimate for offers above normal, after the planned bend test found no clear bend. It's exploratory and doesn't affect the decision rule.
