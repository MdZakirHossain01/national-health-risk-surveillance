# National Health Risk Surveillance Dashboard

Python pipeline and Streamlit dashboard for cancer and kidney disease indicators in the U.S.
Chronic Disease Indicators (CDI) data, accompanying:

> Islam, R., Nahar, K., Khan, M. M., & Hossain, M. Z. (2025). Deployment of a National Health
> Risk Surveillance Dashboard: An Interactive Platform for Visualizing Cancer and Kidney
> Disease Trends in the United States. *British Journal of Nursing Studies*, 5(3), Article 1.
> https://doi.org/10.32996/bjns.2025.5.3.1

This is descriptive analysis. It contains no predictive model.

> **Read first:** several statements in the article are not supported by the data. See
> [reproducibility notes](reports/reproducibility_notes.md) before citing any figure.

## Data

| | |
|---|---|
| Used by default | [Kaggle copy of the CDI 2023 Release](https://www.kaggle.com/datasets/negmgh/us-chronic-disease-indicators-cdi-2023-release), cited by the paper as [20] |
| CDC id of that release | `g4ie-h725` (now requires a login) |
| Current CDC file | [`hksd-2xuw`](https://data.cdc.gov/d/hksd-2xuw), 2015 onward, a different release |
| Snapshot | 1,185,676 rows, 34 columns, 2001 to 2021 |
| SHA-256 | `54adb277e796d7fe2d0040e065a17586764babd2179a2cb52d38fbe74624765d` |

Raw data is not committed. Every run writes `data/metadata/manifest.json`.

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
python -m cdi_dashboard.cli download # about 30 MB, unpacks to 360 MB
python -m cdi_dashboard.cli all      # clean, tables, figures, validation
streamlit run app.py
```

Single stages:

```bash
python -m cdi_dashboard.cli inspect --input data/raw/cdi.csv
python -m cdi_dashboard.cli clean   --input data/raw/cdi.csv
python -m cdi_dashboard.cli analyze
python -m cdi_dashboard.cli plot
python -m cdi_dashboard.cli validate
python scripts/check_paper_claims.py
```

Current CDC release instead:

```bash
python -m cdi_dashboard.cli download --source cdc_current --input data/raw/cdi_current.csv
python -m cdi_dashboard.cli all --source cdc_current --input data/raw/cdi_current.csv
```

## Results

| Cancer incidence trend | Kidney disease by location |
|---|---|
| ![Figure 1](figures/figure_01_cancer_trend.png) | ![Figure 2](figures/figure_02_kidney_states.png) |

| Cancer cases by sex | Footnotes by year |
|---|---|
| ![Figure 3](figures/figure_03_cancer_by_sex.png) | ![Figure 5](figures/figure_05_footnotes_by_year.png) |

### Figures

| ID | File | Status |
|---|---|---|
| 1 | `figure_01_cancer_trend` | Generated (incidence, not prevalence) |
| 2 | `figure_02_kidney_states` | Generated |
| 3 | `figure_03_cancer_by_sex` | Generated |
| 4 | `figure_04_kidney_by_age` | **Unavailable:** no age strata in the data |
| 5 | `figure_05_footnotes_by_year` | Generated |
| 6 | `figure_06_state_percentile` | Generated; not a reliability measure |
| 7 | `figure_07_topic_percentile` | Generated; not a reliability measure |
| 8 | `figure_08_integrated` | Generated |

Each figure has a `.json` file with its filters and source row count.

### Tables

| File | Content |
|---|---|
| `table_01_dataset_provenance` | Snapshot manifest |
| `table_02_schema_and_missingness` | Columns, types, blanks |
| `table_03_scope_match_summary` | Matched topics and questions |
| `table_04_year_topic_question_measure_summary` | Rows and suppression by measure |
| `table_05_cancer_trend` | Figure 1 rows |
| `table_06_kidney_state_comparison` | Figure 2 rows |
| `table_07_cancer_by_sex_year` | Figure 3 rows |
| `table_08_kidney_by_age` | Reason Figure 4 is unavailable |
| `table_09_footnotes_by_year` | Figure 5 values |
| `table_10_precision_or_confidence_summary` | Percentile and precision proxy |
| `table_11_validation_report` | Checks |

## Dashboard

Filters: topic, question, year, location, data source, measure type, unit, stratification
group, sex, age group and suppression status. Trend, state and demographic charts appear
only when one comparable measure is selected. To see one, choose topic, then question,
measure type and stratification group. The data shown is a fixed snapshot, not a live feed.

Deployment on Streamlit Community Cloud: point it at `app.py`. The app needs the processed
file, which is not in the repository, so build it on the host or use a server where
`cli all` has run.

## Data dictionary

| Field | Meaning |
|---|---|
| `YearStart`, `YearEnd` | Period of the estimate; some are 5-year averages |
| `LocationAbbr`, `LocationDesc` | State, territory or US |
| `DataSource` | BRFSS, registries, death certificates and others |
| `Topic`, `Question` | Indicator |
| `DataValueType`, `DataValueUnit` | Crude or age-adjusted, percent, count or rate |
| `DataValue`, `DataValueAlt` | Estimate as text and as a number |
| `LowConfidenceLimit`, `HighConfidenceLimit` | Confidence interval where published |
| `DataValueFootnoteSymbol`, `DatavalueFootnote` | Suppression and caveats |
| `StratificationCategory1`, `Stratification1` | Overall, gender or race/ethnicity |

## Project layout

```text
app.py                  Streamlit dashboard
configs/analysis.yaml   sources, scope and exact series definitions
src/cdi_dashboard/      io, provenance, cleaning, scope, summaries, figures, validation, cli
scripts/                check_paper_claims.py
tests/                  offline tests with a synthetic fixture
figures/  tables/       generated from the snapshot above
reports/                reproducibility notes and claim checks
```

## Tests

```bash
python -m compileall src app.py
pytest -q
python -m cdi_dashboard.cli validate --fixture
```

The fixture is synthetic and its numbers mean nothing.

## Limitations

- The snapshot comes from a third-party mirror and could not be compared with a CDC copy.
- Indicators mix sources, units and definitions; only like measures may be compared.
- Several periods are overlapping multi-year averages.
- A change in a count or rate alone does not show a change in disease risk.

## Ethics

The data is public and aggregated. No individual patient is described or identifiable.
Outputs are not clinical advice. Review them before any publication or policy use.

## Author and licence

Repository by Md Zakir Hossain. Code is released under the [MIT licence](LICENSE). The
article is CC BY 4.0. The CDI data is published by the U.S. Centers for Disease Control and
Prevention.
