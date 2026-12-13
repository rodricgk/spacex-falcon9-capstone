# Falcon 9 first-stage landing prediction

IBM Applied Data Science Capstone reproduction, run on 11 December 2026. The project uses historical launch records to estimate whether the first stage received a successful landing label.

## Results

- In the API-derived cohort, 60 of 90 launch records had a positive landing label. The label includes successful ocean tests.
- In the separate SQLite dataset, 61 of 101 records had a landing outcome labeled as successful (60.40%). The denominator includes records with no landing attempt. [Landing success-rate query](results/queries.sql#L23)
- All four classifiers classified 15 of 18 records correctly on the random holdout. The decision tree had the highest mean training cross-validation accuracy (86.1%). On the chronological holdout with fewer features, it classified 12 of 18 records correctly, compared with 15 of 18 for the majority baseline.

### Which flights explain the gap?

On the last 18 launches, **none of the four models identified any of the three class 0 flights** (73, 75 and 77). The tree selected by cross-validation also missed three class 1 flights (83, 89 and 90) that the majority rule classified correctly. Its balanced accuracy was 40%, compared with 50% for that rule. With only three negative examples, one more correct negative would change class 0 recall by 33 percentage points. These results do not establish a predictive advantage on later launches.

Run `python audit_holdouts.py` to verify both published confusion matrices per classifier and list flights gained or lost against the baseline. Use `python audit_holdouts.py results/results.json` after a fresh run. The two experiments change both the split and the feature set, so the difference cannot be attributed to time alone.

## Lab notebooks

| Notebook | What to inspect |
| --- | --- |
| [01. SpaceX API collection](notebooks/01_SpaceX_API_Collection.ipynb) | Selection from the API snapshot and verification against the course export |
| [02. Web table extraction](notebooks/02_Web_Table_Extraction.ipynb) | Parsing and validation of 77 Falcon 9 flight rows |
| [03. Data wrangling](notebooks/03_Data_Wrangling.ipynb) | Landing labels, missing values and validation against the course data |
| [04. Exploratory visualization](notebooks/04_EDA_Visualizations.ipynb) | Six plots covering launch site, payload, orbit and year |
| [05. SQLite analysis](notebooks/05_EDA_SQL.ipynb) | Eleven executed queries, including landing success rates by site and overall |
| [06. Folium maps](notebooks/06_Folium_Maps.ipynb) | Launch locations, outcome clusters and reference-point distances |
| [07. Plotly Dash](notebooks/07_Plotly_Dash.ipynb) | Site and payload filters, with callback results |
| [08. Classification](notebooks/08_Classification.ipynb) | Cross-validation, holdout predictions and confusion matrices |

The [results summary notebook](notebooks/Capstone_Results.ipynb) collects the cohort counts, the original SQL outputs and the model comparison. The SQLite lab above includes the additional landing success-rate output.

## Saved files

- [Results JSON](results/published_results.json) contains the metrics, predictions, model settings and runtime versions.
- [SQL queries](results/queries.sql) and [date corrections](results/sql_date_corrections.csv) document the database analysis.
- Download the HTML for the [launch-site map](results/folium_sites.html), [outcome clusters](results/folium_outcomes.html) or [proximity map](results/folium_proximity.html). Open each file locally with Internet access to load the basemap.

## Reproduce the analysis

Run these commands from the repository root.

```bash
python -m pip install -r requirements.txt
python fetch_inputs.py
python run_labs.py
```

Start the dashboard with `python run_labs.py --dashboard` and open [localhost:8050](http://127.0.0.1:8050).

The run writes fresh model fits and holdout predictions to `results/results.json`. The [published results](results/published_results.json) record the original course reproduction. The chronological evaluation trains on the first 72 launches and tests on the last 18. Hyperparameter selection within those 72 launches uses stratified cross-validation, so only the final holdout evaluates a strictly later period.

## Data sources

The [source manifest](manifest.json) pins inputs from the course mirrors by Git blob ID. The frozen API response supplies the launch records. The enriched course export supplies rocket, payload, booster and launchpad details. The API-derived cohort, the SQLite records and the 56-record Folium and Dash sample describe different sets of launches.

The web lab parses an [attributed snapshot of the historical Wikipedia launch table](data/wiki-launch-rows.html). The [browser extraction script](scrape_wikipedia.mjs) records how those rows were selected. The course data and teaching template retain their upstream attribution.
