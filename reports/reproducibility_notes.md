# Reproducibility notes

Reproduction level: **replication on the paper-cited snapshot mirror, not verified against a CDC copy.**
Figures 5 to 8 can be regenerated. Figures 1 to 4 cannot be regenerated as printed.

## Snapshot

| Field | Value |
|---|---|
| Source used | Kaggle dataset cited by the paper as reference [20] |
| File | `U.S._Chronic_Disease_Indicators__CDI___2023_Release.csv` |
| Size | 359,317,765 bytes |
| SHA-256 | `54adb277e796d7fe2d0040e065a17586764babd2179a2cb52d38fbe74624765d` |
| Rows / columns | 1,185,676 / 34 |
| Years | 2001 to 2021 |

Size, row count, column count and year range agree with the paper's description. The CDC
copy of this release (`g4ie-h725`) requires a login, so the mirror could not be compared with
it byte for byte. The current CDC file (`hksd-2xuw`) starts in 2015 and is a different
release. Output made from it is labelled `snapshot_not_identical_to_paper`.

Exact replication, refreshed-snapshot replication and conceptual reproduction are different
things. This repository claims none of them as exact replication.

## Paper statements tested against the data

Regenerate with `python scripts/check_paper_claims.py`; output is in
[`paper_claim_checks.csv`](paper_claim_checks.csv).

| Paper statement | Finding |
|---|---|
| Figure 1: cancer prevalence rises from about 9% to 11% | The Cancer topic has no cancer-prevalence indicator. The nearest comparable series, US age-adjusted invasive cancer incidence, **falls** from 472.0 (2008-2012) to 449.2 (2015-2019) per 100,000. Case counts rise over the same periods. |
| Figure 3 and section 5.3: females record higher numbers than males | Male counts exceed female counts in all 8 periods. The printed chart also shows male bars higher than female bars. |
| Figure 4: kidney disease prevalence for ages 18-44, 45-64, 65+ | The file has no age stratification (only Overall, Gender, Race/Ethnicity). The current CDC file has age strata but none for these kidney indicators. |
| Figure 6 text: Illinois and North Dakota near 100% | Their plotted values are about 17 and 18. |
| Figure 6 text: New Jersey and Mississippi below 20% | Their plotted values are about 78 and 74. Guam is about 4. |
| Figures 6 and 7: the percentile measures confidence or accuracy | It does not. See below. |
| Figure 5: footnote counts high in 2011, 2015 and 2018 | 2011 and 2015 are local highs. 2018 is lower than 2017. |

The printed Figures 1 to 4 have labels and axis values that do not correspond to any series
found in the dataset (for example a repeated 8% tick in Figure 1 and a repeated 2.0 legend
value in Figure 2). The figures here are new plots of clearly defined series. They are not
copies of the printed ones.

## What Figures 6 and 7 actually plot

For each state or topic, sum `HighConfidenceLimit` over every row, then take the percentile
rank of those sums: `(rank - 1) / (n - 1)`. The 17 topic values match the published Figure 7
to within the precision of reading the chart, and the state values match Figure 6 in the
same way.

The sum adds percentages, counts and rates per 100,000 or per million. It grows with the
number of rows and the size of their units. A high value does not mean more reliable data.
The repository also reports a derived proxy, median relative interval width
`(high - low) / |estimate|`, in table 10. It is not a CDC field.

## Implementation choices the paper does not specify

- Figure 2 uses BRFSS age-adjusted chronic kidney disease prevalence, all adults, 2021.
- Figure 1 and Figure 3 use statewide cancer registry incidence for all invasive sites.
- Rows are not dropped for missing values. Suppressed values are flagged and left empty.
- `DataValueAlt` is preferred over `DataValue`.
- Tableau is not required. Matplotlib, Plotly and Streamlit are used.

## Suggested action for the authors

Sections 5.1, 5.3, 5.4, 5.6 and 5.7 of the article contain statements that the cited data do
not support. A correction request to the journal would be appropriate.
