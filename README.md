# Falcon 9 first-stage landing prediction

When I tested the models on the last 18 Falcon 9 launches, a simple rule beat all four classifiers. **Predicting a successful landing every time got 15 flights right.** The decision tree I selected by cross-validation got 12 right.

I reproduced the IBM Applied Data Science Capstone on 11 December 2026 to see how well historical launch records predicted the first stage’s landing label. The course counts successful ocean tests as successes.

## Results

On the random test set of 18 flights, all four classifiers got 15 right. The decision tree had the highest mean accuracy in cross-validation on the training data (86.1%).

For the second test, I held back the last 18 launches and used fewer features. That changed two things at once, so the drop in the tree’s accuracy can’t be attributed to the later dates alone.

### Which flights explain the gap?

Flights 73, 75 and 77 were the only launches in the later test set without a success label (class 0). All four classifiers missed all three. The tree also missed flights 83, 89 and 90. The majority rule correctly labeled all three as successes (class 1).

The tree’s balanced accuracy was 40%, compared with 50% for the majority rule. With just three class 0 flights, getting one more right would shift recall for that class by 33 percentage points. This test gives little evidence that the models would beat the simple rule on later launches.

Run `python audit_holdouts.py` to check each classifier’s confusion matrix on both test sets and see where its predictions beat or fell short of the majority rule. After fitting the models again, run `python audit_holdouts.py results/results.json`.

### Why the launch counts differ

The API sample used for classification includes 90 launches, 60 of them labeled successful. The separate SQLite exercise counts 61 successes in 101 records (60.40%). Its [landing success-rate query](results/queries.sql#L23) includes launches with no landing attempt in the denominator.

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

Each run saves the new model fits and predictions to `results/results.json`. The [published results](results/published_results.json) keep the original course run available for comparison.

For the chronological test, I trained on the first 72 launches and evaluated the models on the last 18. I used stratified cross-validation to tune the models within those 72 training flights. Only the final test kept every evaluation flight later than every training flight.

## Data sources

The [source manifest](manifest.json) pins inputs from the course mirrors by Git blob ID. The frozen API response supplies the launch records. The enriched course export supplies rocket, payload, booster and launchpad details. The API-derived cohort, the SQLite records and the 56-record Folium and Dash sample describe different sets of launches.

The web lab parses an [attributed snapshot of the historical Wikipedia launch table](data/wiki-launch-rows.html). The [browser extraction script](scrape_wikipedia.mjs) records how those rows were selected. The course data and teaching template retain their upstream attribution.
