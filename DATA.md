# Data sources

The modified occupations and technology examples come from the [O*NET 30.3 Database](https://www.onetcenter.org/db_releases.html) by the U.S. Department of Labor, Employment and Training Administration (USDOL/ETA), under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). O*NET® is a trademark of USDOL/ETA. USDOL/ETA has not approved, endorsed or tested these changes.

The build filters computer and mathematical occupations, keeps in-demand or hot technologies, drops broad categories, combines duplicate requirements and adds modern ML and web tools. The [reference project](https://github.com/subhrajit36/Synapse) informed the vocabulary, scoring settings and selected skill pairs.

Run `python -m synapse_graph.taxonomy` to fetch and verify the two source tables. Raw files stay in the ignored `.cache` directory.
