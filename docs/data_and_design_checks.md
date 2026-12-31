# Data and Design Checks

**Author:** Peter Thompson. **Experiment and data:** Dean Karlan and Jonathan Zinman.

These checks ran before any result was calculated by price. To repeat them: `python scripts/run_data_checks.py`.

## Main Columns

The download has no separate codebook. These meanings come from the labels inside the data file and from the authors' code.

| Column | Plain Meaning |
| --- | --- |
| `offer4` | **The price.** Monthly interest rate on the letter, for a four-month loan |
| `final4` | The rate charged in the end. Same as the letter, or lower for "surprise" customers |
| `yearlong` | 1 if the customer was promised the rate for a year |
| `risk` | Risk group: LOW, MEDIUM, or HIGH. Normal rates are 7.75%, 9.75%, and 11.75% |
| `normrate_less` | 1 if the offer was at or below the normal rate |
| `wave` | Mailing: 1 is July (pilot), 2 is September, 3 is October |
| `branchuse` | Branch code |
| `applied`, `tookup` | 1 if the customer applied, and 1 if they borrowed |
| `loansize`, `term` | Amount borrowed in rand, and months. Zero for people who didn't borrow |
| `grossinterest` | Total interest due on the loan. For four-month loans with no surprise, this is amount x monthly rate x 4. Zero for people who didn't borrow |
| `pstdue_average` | Average amount past due over the first 7 to 12 months. Borrowers only |
| `dormancy`, `trcount` | Months since the last loan, and number of past loans |
| `termshown` | Example loan length on the letter, when only one was shown |

## Load Check

| Item | Brief | Data |
| --- | --- | --- |
| Offers in the main sample | 53,810 | 53,810 |
| Applied before the deadline | 4,540 | 4,540 |
| Received a loan | 3,887 | 3,887 |
| Average rate offered | 8.03% | 8.03% |
| Offers at or below the normal rate | 53,178 | 53,178 |
| Offers above the normal rate | 632 | 632 |
| Offers used for loan size and revenue | 31,231 | 31,231 |

Two small differences:

- The brief says about 96% of offers were below normal. In the data it's 95.3% below, 3.6% exactly at normal, and 1.2% above.
- The paper describes 86 branches, but the file has 110 branch codes. Of these, 67 hold 53,501 of the customers, and the rest have fewer than 100 each. The authors' code uses these codes as they are, and so does this analysis.

## The Eight Traps

**1. Prices can only be compared within risk groups.** The lender drew each rate at random, but from a different range for each risk group.

| Risk Group | Offers | Normal Rate | Average Rate Offered | Applied |
| --- | --- | --- | --- | --- |
| Low | 6,424 | 7.75% | 5.95% | 17.8% |
| Medium | 4,896 | 9.75% | 7.35% | 17.4% |
| High | 42,490 | 11.75% | 8.42% | 6.0% |

Low-risk customers got lower rates and also applied about three times as often as high-risk customers. A simple comparison of low and high rates is partly a comparison of low-risk and high-risk people, so it would make price look more powerful than it is.

**2. There were three random rates.** 31,619 customers were assigned no surprise, and 31,231 of those had a letter rate at or below normal. The rest were assigned a lower rate, revealed only if they applied. There is a second reason to leave them out of revenue: for most surprised borrowers, the file works out interest at the letter rate, not the lower rate they were charged, so their revenue looks too high.

**3. Few offers were above normal, and they were all in the pilot.** All 632 went out in July, and 626 of them came from three branches. September and October had none. Results for price increases describe three branches in one month.

**4. Customers in one branch aren't independent.** Uncertainty is grouped by branch. That works for price cuts, with 67 sizable branches. It doesn't work for price increases, with three, so those need a different method.

**5. Most people didn't respond.** 91.6% didn't apply and 92.8% didn't borrow. They're all in the file with zeros, and they stay in every average.

**6. Other things varied in the letters.** The rate has no link to the one-year promise (p = 0.41) or to which example loan length was shown (p = 0.75 or higher). Letters showing a single example length were slightly more common at lower rates: 1.4 percentage points fewer per 1 point increase in the rate. The plan adds a check for that. The file doesn't include wording or deadlines, so those can't be checked.

**7. Losses are incomplete.** Past-due amounts exist for all 3,887 borrowers, but only for 7 to 12 months. They average 154 rand per borrower, compared with 517 rand of interest due. They aren't the same as money lost.

**8. The published result is already known.** The plan says so at the top, and lists what was calculated before it was written.

## Do Customers Look Alike Across Prices?

**Yes, for every offer at or below the normal rate.** The table compares customers who got the lowest, middle, and highest third of rates in their own risk group and wave (53,178 offers).

| Characteristic | Lowest Third | Middle Third | Highest Third |
| --- | --- | --- | --- |
| Months since last loan | 10.7 | 10.7 | 10.6 |
| Number of past loans | 4.2 | 4.2 | 4.2 |
| Lender's credit score | 29.7 | 29.7 | 29.7 |
| Outside credit score | 626 | 626 | 626 |
| Age | 41.4 | 41.3 | 41.4 |
| Female | 47.6% | 47.8% | 47.4% |
| Married | 43.7% | 43.8% | 44.5% |
| Dependents | 1.5 | 1.6 | 1.6 |
| Rural | 15.8% | 15.9% | 16.2% |

All 14 characteristics together explain 0.02% of the variation in rates. Pure chance would do at least that well 91% of the time. In the 31,231 offers used for revenue, the figure is 77%.

**The pilot fails for low and medium risk once offers above normal are included.** The numbers below are p-values. A value under about 0.006 is a warning sign, allowing for nine tests.

| Risk Group | Wave | Offers | All Rates | At or Below Normal | All Rates, Pilot Split by Recency |
| --- | --- | --- | --- | --- | --- |
| Low | July | 1,049 | **0.0005** | 0.13 | 0.21 |
| Low | September | 2,817 | 0.43 | 0.43 | 0.43 |
| Low | October | 2,558 | 0.98 | 0.98 | 0.98 |
| Medium | July | 766 | **0.002** | 0.27 | 0.10 |
| Medium | September | 1,530 | 0.49 | 0.49 | 0.49 |
| Medium | October | 2,600 | 0.45 | 0.45 | 0.45 |
| High | July | 3,143 | 0.21 | 0.89 | 0.56 |
| High | September | 15,252 | 0.93 | 0.93 | 0.93 |
| High | October | 24,095 | 0.99 | 0.99 | 0.99 |

In the pilot, customers who had been away for four months or more were much more likely to get a rate above normal:

| Risk Group | Away 0 to 3 Months | Away 4 or More Months |
| --- | --- | --- |
| Low | 5.5% | 21.1% |
| Medium | 4.9% | 20.0% |
| High | 2.9% | 16.7% |

The likely reason is that the pilot drew rates separately by recency, but the authors' files don't say so. Comparing pilot customers within the same recency band removes the problem (last column above), so the plan does that. Checking all waves together hides this, because the pilot is only 9% of offers.
