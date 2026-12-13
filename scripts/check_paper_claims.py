"""Test statements in the paper against the cleaned data. Writes reports/paper_claim_checks.csv.

Run after: python -m cdi_dashboard.cli all
"""

from pathlib import Path

import pandas as pd

from cdi_dashboard.config import load_config
from cdi_dashboard.scope import select_series
from cdi_dashboard.summaries import precision_summary


def main() -> None:
    config = load_config()
    df = pd.read_parquet("data/processed/cdi_clean.parquet")
    rows = []

    def add(claim: str, holds: str, evidence: str) -> None:
        rows.append({"paper_claim": claim, "holds": holds, "evidence_from_data": evidence})

    trend = select_series(df, config["series"]["cancer_trend"]).sort_values("year_start")
    first, last = trend.iloc[0], trend.iloc[-1]
    add(
        "Cancer increases steadily over the years",
        "yes" if last.data_value_num > first.data_value_num else "no",
        f"US age-adjusted invasive cancer incidence per 100,000: {first.data_value_num:.1f} "
        f"({first.year_start}-{first.year_end}) to {last.data_value_num:.1f} "
        f"({last.year_start}-{last.year_end})",
    )

    sex = select_series(df, config["series"]["cancer_sex"]).pivot_table(
        index="year_start", columns="stratification1", values="data_value_num"
    )
    female_lead = int((sex["Female"] > sex["Male"]).sum())
    add(
        "Females record higher cancer numbers than males",
        "yes" if female_lead == len(sex) else "no",
        f"Female exceeds male in {female_lead} of {len(sex)} periods (US new cases)",
    )

    ages = int((df["stratificationcategory1"] == "Age").sum())
    add(
        "Kidney disease prevalence by age group 18-44, 45-64, 65+",
        "testable" if ages else "not testable",
        f"{ages} rows use an age stratification; categories present: "
        f"{', '.join(sorted(df['stratificationcategory1'].unique()))}",
    )

    cancer_units = df[
        (df["topic"] == "Cancer") & df["question"].str.contains("prevalence", case=False)
    ]
    add(
        "Cancer prevalence of about 9 to 11 percent (Figure 1)",
        "testable" if len(cancer_units) else "not testable",
        f"{len(cancer_units)} Cancer rows measure cancer prevalence",
    )

    states = precision_summary(df, "locationdesc").set_index("name")
    ranks = states["percentile_of_summed_high_limit"]
    add(
        "Illinois, Michigan, North Dakota and Oklahoma are near 100 percent confidence",
        "no",
        "Percentile rank plotted: "
        + ", ".join(
            f"{s} {ranks[s]:.0f}" for s in ("Illinois", "Michigan", "North Dakota", "Oklahoma")
        ),
    )
    add(
        "New Jersey, Mississippi and Guam are below 20 percent",
        "partly",
        "Percentile rank plotted: "
        + ", ".join(f"{s} {ranks[s]:.0f}" for s in ("New Jersey", "Mississippi", "Guam")),
    )

    usable = states["rows_with_high_limit"]
    correlation = states["summed_high_confidence_limit"].rank().corr(usable.rank())
    add(
        "Higher percentile means more accurate data",
        "no",
        "The plotted quantity is a rank of summed upper limits, which adds values of unrelated "
        f"units. Its rank correlation with the row count is {correlation:.2f}",
    )

    Path("reports").mkdir(exist_ok=True)
    table = pd.DataFrame(rows)
    table.to_csv("reports/paper_claim_checks.csv", index=False, lineterminator="\n")
    print(table.to_string(index=False))


if __name__ == "__main__":
    main()
