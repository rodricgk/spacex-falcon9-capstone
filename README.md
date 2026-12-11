# Falcon 9 first-stage landing prediction

This repository reproduces the SpaceX labs for the IBM Applied Data Science Capstone. The results are from a new execution on 11 December 2026. The workflow covers API snapshot validation, web table extraction, data cleaning, exploratory charts, SQLite, Folium, Plotly Dash, and classification.

## Findings

- The API-derived cohort contains 90 historical records and 60 positive landing labels (66.7%). Its label includes successful ocean tests.
- The four classifiers tied at 15 correct predictions out of 18 on the random holdout. The decision tree led training cross-validation at 86.1%.
- With a chronological holdout and a restricted feature set, the selected decision tree reached 66.7% accuracy. The majority baseline reached 83.3%.

## Executed lab notebooks

Each numbered notebook includes the lab code, its executed outputs and checks against the verified run where applicable.

- [01 · SpaceX API collection](notebooks/01_SpaceX_API_Collection.ipynb)
- [02 · Web table extraction](notebooks/02_Web_Table_Extraction.ipynb)
- [03 · Data wrangling](notebooks/03_Data_Wrangling.ipynb)
- [04 · Exploratory visualization](notebooks/04_EDA_Visualizations.ipynb)
- [05 · SQLite queries](notebooks/05_EDA_SQL.ipynb)
- [06 · Folium maps](notebooks/06_Folium_Maps.ipynb)
- [07 · Plotly Dash](notebooks/07_Plotly_Dash.ipynb)
- [08 · Classification](notebooks/08_Classification.ipynb)

The browser used the interactive Folium maps and the running Dash app to capture the evidence in the submission. The web extraction uses the [attributed historical table snapshot](data/wiki-launch-rows.html).

## Inspect the results

- [Consolidated notebook with executed outputs](notebooks/Capstone_Results.ipynb)
- [Machine-readable results and confusion matrices](results/published_results.json)
- [SQL queries](results/queries.sql) and [verified date corrections](results/sql_date_corrections.csv)
- Folium maps for [sites](results/folium_sites.html), [outcomes](results/folium_outcomes.html), and [proximity](results/folium_proximity.html). Save the HTML files locally and open them in a browser with Internet access for the basemap.
- [Browser extraction for the historical Wikipedia tables](scrape_wikipedia.mjs)

## Reproduce the run

From the root of the repository, with Python and a working Internet connection:

    python -m pip install -r requirements.txt
    python fetch_inputs.py
    python run_labs.py

To open the Dash app, run the following command, then visit [localhost:8050](http://127.0.0.1:8050).

    python run_labs.py --dashboard

The [source manifest](manifest.json) points to the public course mirrors and pins each source using its Git blob ID. The inputs are retrieved from their upstream hosts. The mirrored API snapshot supplies the launch records and the course-enriched CSV supplies the lookup fields. The historical 2010–2019 Wikipedia archive supplies the separate web extraction. The SQL and interactive cohorts have distinct coverage and should be interpreted individually. The course data and the teaching template retain their respective upstream attribution.
