"""Load the Karlan and Zinman (2008) data and add the design columns.

The customer-level file stays in data/raw/, which Git ignores. Nothing in this
module writes customer-level data.
"""

from __future__ import annotations

import hashlib
import io
import warnings
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

ZIP_NAME = "Credit Elasticities - Dataverse Files.zip"
MEMBER = "Credit Elasticities - Dataverse Files/data/kz_demandelasts_aer08.dta"
ZIP_MD5 = "12f7eefb2aa3157796beacf8667dfce2"

# The lender's normal monthly rate for a four-month loan, by risk group.
NORMAL_RATE = {"LOW": 7.75, "MEDIUM": 9.75, "HIGH": 11.75}
RISK_ORDER = ["LOW", "MEDIUM", "HIGH"]

# Everything that happened after the letter went out. The balance checks run on
# a table without these columns, so they cannot show a result by price.
OUTCOMES = [
    "applied", "tookup", "rejected", "loansize", "lnloansize", "term",
    "grossinterest", "pstdue_average", "tookup_afterdead_enforced",
    "tookup_outside_only", "sales_grossincome", "sales_netincome",
]


def load_raw(raw_dir: str | Path = "data/raw", check_md5: bool = True) -> pd.DataFrame:
    """Read the Stata file straight from the downloaded zip."""
    path = Path(raw_dir) / ZIP_NAME
    if not path.exists():
        raise FileNotFoundError(f"{path} is missing. See data/README.md for the download steps.")
    if check_md5 and hashlib.md5(path.read_bytes()).hexdigest() != ZIP_MD5:
        raise ValueError(f"{path} is not the file this analysis was written for.")
    with zipfile.ZipFile(path) as z, warnings.catch_warnings():
        # A few text values are not in the encoding the file claims. No column used here is affected.
        warnings.simplefilter("ignore", UnicodeWarning)
        return pd.read_stata(io.BytesIO(z.read(MEMBER)), convert_categoricals=False)


def add_design_columns(raw: pd.DataFrame) -> pd.DataFrame:
    """Add the columns that describe how each price was assigned."""
    df = raw.copy()
    # Stata stores rates in single precision. Rounding avoids false mismatches.
    df["offer_rate"] = df["offer4"].astype(float).round(4)
    df["contract_rate"] = df["final4"].astype(float).round(4)
    df["normal_rate"] = df["risk"].map(NORMAL_RATE)
    df["rate_gap"] = (df["offer_rate"] - df["normal_rate"]).round(4)
    df["above_normal"] = df["rate_gap"] > 0
    df["no_surprise"] = df["offer_rate"] == df["contract_rate"]
    df["wave"] = df["wave"].astype(int)
    # Rates were drawn within a risk group, and each wave had its own mix.
    df["cell"] = df["risk"] + "_" + df["wave"].astype(str)
    # In the July pilot, customers away four months or more were far more likely
    # to get a rate above normal. Splitting the pilot there restores the balance.
    band = np.where(df["dormancy"] <= 3, "_recent", "_away")
    df["compare_group"] = np.where(df["wave"] == 1, df["cell"] + band, df["cell"])

    # Age is stored as 0 for customers with no demographic record. Education is
    # predicted from occupation, so it is left as the authors have it.
    no_record = df["trcount"].isna()
    df["no_record"] = no_record.astype(int)
    df["age_clean"] = df["age"].astype(float).where(~no_record)
    df["female_clean"] = df["female"].astype(float).where(~no_record)
    df["credit_score"] = df["itcscore"].astype(float).where(df["itczero"] == 0)
    df["log_income"] = np.log(df["grossincome"].astype(float))
    df["log_last_loan"] = df["lnlastamount"].astype(float)
    return df


def design_only(df: pd.DataFrame) -> pd.DataFrame:
    """Drop every outcome, for checks that run before the plan is approved."""
    return df.drop(columns=[c for c in OUTCOMES if c in df.columns])


def load(raw_dir: str | Path = "data/raw") -> pd.DataFrame:
    return add_design_columns(load_raw(raw_dir))


def revenue_sample(df: pd.DataFrame) -> pd.DataFrame:
    """The 31,231 offers the authors use for loan size and revenue."""
    return df[df["no_surprise"] & ~df["above_normal"]]
