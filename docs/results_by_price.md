# Results by Price

**Author:** Peter Thompson. **Experiment and data:** Dean Karlan and Jonathan Zinman designed and ran the experiment with the lender.

**Status:** Reviewed and accepted December 31, 2026 (UTC). These results follow `analysis_plan.md`, which was approved and saved to GitHub before any of them were calculated.

## The Answer

**Cutting the price didn't pay for itself in this test.** On average, each 1 point cut in the monthly rate lost 2.20 rand of net revenue per letter sent (95% range: 1.38 to 3.03). That's about 9% of the 25.7 rand average.

**The decision rule supports no price change in any risk group.** The verdict for all three is "can't tell," which means keep the normal price for now. No lower price clearly beat it, but the test was too small within each group to rule out a worthwhile gain at every lower price.

## Why Cuts Didn't Pay

A 1 point cut brought in few extra customers but reduced the interest on every loan.

| For Each 1 Point Cut | Change | 95% Range |
| --- | --- | --- |
| Share who applied (8.4% average) | Up 0.30 points | 0.20 to 0.40 |
| Share who borrowed (7.2% average) | Up 0.28 points | 0.19 to 0.36 |
| Amount borrowed per offer | Up 4.2 rand | 2.1 to 6.4 |
| Interest per offer | Down 2.64 rand | 1.74 to 3.54 |
| Past due per offer | Down 0.44 rand | Down 0.90 to up 0.03 |
| **Net revenue per offer** | **Down 2.20 rand** | **1.38 to 3.03** |

The answer holds with other loss estimates: down 2.42 rand if losses are half as large, and down 1.77 if they're twice as large.

Lower prices did help customers get credit. More people borrowed, and they borrowed more. This analysis measures only what the lender earned.

## The Common Mistake

![Two charts of the share who applied by monthly rate. Mixed together, it falls from 10.7% to 5.2%. Within risk group and wave, it falls from 9.8% to 7.6%.](../figures/common_mistake.png)

With everyone mixed together, each 1 point increase seems to cut applications by 0.85 points. Compared within risk group and wave, it's 0.30 points. The simple version makes price look almost three times as powerful, because low-risk customers got lower rates and were more likely to apply at any price.

## Net Revenue by Risk Group

![Three charts of the gain in net revenue per offer over the normal price, for low, medium, and high risk. All three ranges are wide and include zero near the normal price.](../figures/gain_by_price.png)

| | Low Risk | Medium Risk | High Risk |
| --- | --- | --- | --- |
| Normal price | 7.75% | 9.75% | 11.75% |
| Net revenue per offer at the normal price | 160.9 rand | 51.8 rand | 12.5 rand |
| Gain needed to change the price | 16.1 rand | 5.2 rand | 1.3 rand |
| Lower price that earned the most | 7.50% | 7.75% | 11.50% |
| Its gain over the normal price | -10.6 rand | +15.0 rand | -0.1 rand |
| 95% range | -25.7 to 4.5 | -31.6 to 61.5 | -0.8 to 0.6 |
| **Verdict** | **Can't tell** | **Can't tell** | **Can't tell** |
| Offers per price to settle it | About 23,000 | About 59,000 | About 126,000 |

- **Medium risk at 7.75%** looks better than the normal price, but the range runs from a large loss to a large gain. It's a reason to test, not to change the price.
- **Deep cuts clearly earned less** in two groups: 5.25% or lower for high risk, and 3.75% or lower for medium risk.
- **The method matters.** A straight-line version of the same analysis says "keep the price" in all three groups. The plan chose the curved version for the decision, so its more cautious verdict stands. Both say not to cut.
- **Test sizes** are for a simple test of two prices, with an 80% chance of detecting the gain needed.

## Price Increases

**This test can't show whether customers are more sensitive to increases than to cuts.** In the pilot, applications fell 0.6 points per 1 point above the normal rate (95% range: down 1.7 to up 0.4) and didn't move below it. A difference that large would appear by chance 38% of the time.

This is more cautious than the published study, which found a much steeper drop above the normal rate: 1.72 points per 1 point increase. This analysis reproduces that figure exactly. But only 42 of those 632 customers applied, and 626 of the letters came from three branches, too few for the usual branch method to give a reliable range. With a range based on individual customers, the same estimate runs from about 0 to 3.4 points. Comparing customers with similar recency gives 1.3 points, from down 3.0 to up 0.4.

That second look was added after the planned test, so treat it as exploratory. It doesn't show the published finding is wrong, only that this data can't confirm it.

## Customer Groups

**No difference between groups was clear enough to act on.**

| Comparison | Change in Applications per 1 Point Increase | Adjusted P-Value |
| --- | --- | --- |
| Risk group | Low -1.0, medium -0.1, high -0.2 points | 0.051 |
| Recency (high risk only) | Up to 12 months -0.3, longer -0.2 points | 0.18 |
| Past loans | One or two -0.3, three or more -0.2 points | 0.52 |

Risk group came closest. Low-risk customers moved more, though they also apply about three times as often to begin with.

A causal forest, tested on 17,714 held-out customers, didn't find a more price-sensitive group. The difference it predicted didn't appear (0.07 points in the wrong direction, 95% range: -0.36 to 0.51).

## What This Test Could Detect

**It was large enough for the overall answer, but not for each risk group or for price increases.**

- **Overall:** it could reliably detect a change of 1.8 rand per offer for each 1 point cut. The result was 2.2.
- **Within risk groups:** it could detect only much larger changes, from 9% of average net revenue per 1 point cut for high risk to 18% for low risk.
- **Price increases:** with 632 offers above normal, it could detect a drop only about 1.5 points steeper than the drop below normal. The table shows how many it would have needed to find smaller differences.

| If Each 1 Point Above Normal Cut Applications by This Much More | Offers Above Normal Needed |
| --- | --- |
| 1.0 point | About 1,900 |
| 0.6 points (close to what the pilot showed) | About 9,800 |
| 0.3 points (twice the drop seen below normal) | About 83,000 |

"Reliably" means 80% of the time, at 95% confidence. The table treats customers as independent, so those offers would also need to be spread across many branches, not three.

## Checks

| Check | Result |
| --- | --- |
| Reproduce five published figures with the authors' method | All five match |
| Drop the pilot wave | Net revenue down 2.11 rand per 1 point cut |
| Use the authors' simpler controls | Down 2.11 rand |
| Add 14 customer characteristics | Down 2.19 rand |
| Control for letters with one example loan length | Down 2.19 rand |
| Rate shouldn't affect rejections | No link (p = 0.32) |
| Rate shouldn't affect borrowing after the deadline | No link (p = 0.41) |
| Add a funding cost of 1% or 3% a month | Cuts look worse: down 2.38 or 2.72 rand |

The planned check on gender, age, and marital status wasn't needed, because no price change is recommended.

## Limits

- Past customers of one South African lender in 2003, reached by mail, at prices far above most loans today.
- Net revenue isn't profit. It leaves out funding, mailing, and staff costs, and past-due amounts stand in for losses over 7 to 12 months.
- Some customers may never have opened the letter, which makes demand look less sensitive to price.
- The study's findings were known before this analysis.
