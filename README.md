# Language Access Needs for Older Adults in King County

CSE 163 final project by Falinna Fang, Yao Chen, and Landy Zhong.

We ask which language groups among King County adults aged 65 and over
have the greatest need for English assistance, how well the languages
documented for Sound Generations Community Dining sites cover those
needs, and what broad census language categories hide about specific
communities. As an extension we look at where language need and hearing
difficulty overlap.

## What is in this repository

The code and data for the project are complete. Running the scripts in
the order given under "How to reproduce the results" rebuilds every
table and figure from the raw data.

| What | Where | How many |
|---|---|---|
| Raw data | `data/raw/` | 3 ACS tables (county and tract), the site list, the geocoded sites |
| Cleaned data | `data/clean/` | 11 tidy tables |
| Code | `src/` | 5 modules and 3 test programs (29 tests) |
| Result tables | `results/tables/` | 19 final tables (`rq1_`, `rq2_`, `rq3_`, `barrier_`) plus the Part 2 EDA tables |
| Figures | `results/figures/` | 11 figures (`fig01` to `fig11`) |
| Summary of results | `docs/report_brief.md` | What each result shows and what to say about it in the report |

### Main results

- **RQ1.** An estimated 44,882 (plus or minus 1,640) King County adults
  65+ speak English less than "very well": 14.0% of all adults 65+.
  Asian and Pacific Island language speakers are 67.5% of them. Need is
  concentrated: 89 of 495 census tracts hold half of it. Tract-level
  estimates are too uncertain to rank individual tracts.
- **RQ2.** Of 48 Community Dining site addresses, 23 have a documented
  language. Spanish and Chinese have the most need and the most people
  per site. A site of any kind is a median 3.2 km from older-adult need,
  but the nearest site documenting a matching language is a median
  12.5 km away for Spanish speakers; 20 of the 23 sites with a language
  are in Seattle.
- **RQ3.** Within one broad census group the share needing assistance
  ranges from 31% to 59%. Ten of the 16 languages documented at sites,
  including the two documented at the most sites, exist in the census
  only inside residual "other" categories.
- **Extension.** 45 tracts are in the top quarter for both language need
  and hearing difficulty among adults 65+ (about 31 expected if the two
  were unrelated), but the percentages are nearly uncorrelated.

## Setup

Python 3.9 or later. Install the libraries with:

```
pip install -r requirements.txt
```

This installs pandas, numpy, requests, matplotlib, seaborn, geopandas,
and flake8.

## Data

All commands below are run from the repository root.

| Dataset | Where it is | What you need to do |
|---|---|---|
| ACS 2024 5-year tables B16004 and C16001, King County (county and every census tract) | `data/raw/B16004_*.csv`, `data/raw/C16001_*.csv`, plus `*_variables.json` metadata | Nothing. The raw API responses are committed, so no API key is needed. |
| Sound Generations site list | `data/raw/sound_generations_sites.csv` | Nothing. See below for how it was compiled. |
| Geocoded sites | `data/raw/sites_geocoded.csv` | Nothing. Written by `geocode_sites.py` with the Census geocoder and committed. |
| 2020 TIGER/Line census tracts, Washington | not committed (large) | Download https://www2.census.gov/geo/tiger/TIGER2020/TRACT/tl_2020_53_tract.zip and unzip it into `data/raw/tl_2020_53_tract/`, so that `data/raw/tl_2020_53_tract/tl_2020_53_tract.shp` exists. |
| ACS 2024 5-year table B18102 (hearing difficulty by age), King County | `data/raw/B18102_*.csv`, plus `B18102_variables.json` | Nothing. The raw API responses are committed. |

Without the tract boundaries the tables and bar charts are still
produced; the maps and the distance analysis are skipped with a message.

### Census API key (only to download ACS tables again)

Get a free key at https://api.census.gov/data/key_signup.html and set
`export CENSUS_API_KEY=<your key>` (or save it in `~/.census_api_key`)
before running `data_cleaning.py`. Files already in `data/raw/` are not
downloaded again; delete them to force a new download. Never commit the
key. Example query:

```
https://api.census.gov/data/2024/acs/acs5?get=group(B16004)&for=tract:*&in=state:53%20county:033&key=<key>
```

### Sound Generations site list

We compiled `data/raw/sound_generations_sites.csv` by hand on 2026-12-04
from Sound Generations' public Community Dining locations page
(https://soundgenerations.org/our-programs/food-security/community-dining/locations/).
It has one row per site address (48 rows) with these columns:

- `site`, `address`, `city`, `zip`, `schedule`: as written on the page.
- `meal_days_per_week`: the number of meal days per week we read from
  `schedule` (blank when the page gives no days). Used as a rough
  measure of how much service a site offers.
- `section`: the heading the site is listed under on the page.
- `community_stated`: the community or cuisine the page names for the
  site, such as "Vietnamese meals".
- `languages`: languages for the site, separated by semicolons.
- `language_basis`: `stated` if a web page names the language
  (`language_source_url` gives that page), `inferred_from_community` if
  we inferred it from `community_stated`, and `none` if no language
  information was found.
- `site_source_url`, `retrieved`: where and when the row was collected.

Most languages are inferred from the community or cuisine named on the
page, not from a statement about the language of service, and a site
with no language information is not a site without language support.
The report discusses these limitations. `data_cleaning.py` maps each
language to one of the twelve C16001 language categories
(`SITE_LANGUAGE_MAP`) so that site counts can be compared with ACS need
estimates.

## Files

| File | Description |
|---|---|
| `src/data_cleaning.py` | Loads (or downloads) the ACS tables, cleans and reshapes them into tidy tables, computes English assistance need by language and hearing difficulty for adults 65+, and cleans the site list. Writes `data/clean/`. |
| `src/geocode_sites.py` | Sends the site addresses to the Census geocoder and writes `data/raw/sites_geocoded.csv` (longitude, latitude, census tract). Skips if that file already exists. |
| `src/analysis.py` | The final analysis. Computes the result tables for the three research questions and the hearing-difficulty extension, including margins of error, significance tests, concentration, site coverage, and distance to the nearest site. Writes `results/tables/rq1_*.csv`, `rq2_*.csv`, `rq3_*.csv`, and `barrier_*.csv`. |
| `src/visualizations.py` | Reads the result tables and saves the report figures `results/figures/fig01` to `fig11`. |
| `src/eda_stats.py` | The Part 2 exploratory analysis: dataset size, missing data, descriptive statistics, and category counts. Writes the other tables in `results/tables/` and `results/eda_summary.md`. |
| `src/test_data_cleaning.py` | Tests for `data_cleaning.py` using small hand-made inputs. |
| `src/test_analysis.py` | Tests for `analysis.py` and `geocode_sites.py` using small hand-made inputs. |
| `src/test_eda_stats.py` | Tests for `eda_stats.py` using small hand-made inputs. |
| `requirements.txt` | Libraries to install. |

## How to reproduce the results

Run these in order from the repository root:

```
python src/data_cleaning.py      # writes data/clean/
python src/geocode_sites.py      # skips: data/raw/sites_geocoded.csv exists
python src/analysis.py           # writes results/tables/rq*.csv
python src/visualizations.py     # writes results/figures/fig*.png
python src/eda_stats.py          # optional: Part 2 EDA tables and summary
```

To run the tests and the style check:

```
python src/test_data_cleaning.py
python src/test_analysis.py
python src/test_eda_stats.py
flake8 src
```

Each test program prints a message when all of its tests pass. The tests
need no downloaded data or network access.

## Outputs

### Result tables (`results/tables/`)

| Table | What it contains |
|---|---|
| `rq1_county_overview` | County totals for adults 65+: population, speakers of another language, number needing assistance, margin of error, shares. |
| `rq1_group_need` | One row per broad language group: speakers, need, margins of error, within-group percentage, share of all need. |
| `rq1_pairwise_need_tests`, `rq1_pairwise_rate_tests` | Whether each pair of groups differs in need count and in need percentage at the 90% level. |
| `rq1_concentration` | How many tracts hold half of the need, and the share held by the top 10% and 20% of tracts. |
| `rq1_reliability` | How many tract estimates are zero, unreliable (CV above 30%), or reliable. |
| `rq1_tract_totals` | One row per tract: adults 65+, need (all groups), margin of error, need as a percentage of adults 65+. |
| `rq2_site_overview` | Counts that describe the site list: addresses, how the language is known, languages named. |
| `rq2_site_language_pairs` | One row per site and census language category. |
| `rq2_coverage_detailed` | The twelve C16001 categories (ages 5+): need, sites, stated versus inferred, people per site and per weekly meal day. |
| `rq2_coverage_broad` | The same comparison for the four B16004 groups using need among adults 65+. |
| `rq2_sites_by_city` | Sites in Seattle and elsewhere, by broad language group. |
| `rq2_tract_distances` | Distance from every tract to the nearest site of any kind and of each language group. |
| `rq2_distance_summary` | Need-weighted median distance and the share of need within 5 km and 10 km, by language group. |
| `rq3_detailed_languages` | The twelve detailed categories: need, percentage, margins of error, share of the broad group. |
| `rq3_broad_group_spread` | What each broad group hides: range of need percentages, largest language, share in residual categories. |
| `rq3_site_language_visibility` | Each language documented at a site and whether the census gives it its own category. |
| `barrier_tract_overlap` | One row per tract: language need, hearing difficulty, and flags for the top quarter of each and of both. |
| `barrier_overlap_summary` | Tract counts, shares, and rank correlations for the overlap. |

The other files in `results/tables/` (`b16004_*`, `c16001_*`, `combo_*`,
`sites_*`) are the Part 2 EDA tables written by `eda_stats.py`.

### Figures (`results/figures/`)

| Figure | What it shows | Question |
|---|---|---|
| `fig01_need_by_group` | Need count and within-group percentage for the four broad groups, with margins of error. | RQ1 |
| `fig02_concentration` | Cumulative share of need against share of tracts. | RQ1 |
| `fig03_need_maps_count` | Tract maps of need count for each broad group on one colour scale. | RQ1 |
| `fig04_need_total_maps` | Tract maps of need for all groups together, as a count and as a percentage of adults 65+. | RQ1 |
| `fig05_need_maps_pct` | Tract maps of need as a percentage of adults 65+ for each broad group. | RQ1 |
| `fig06_coverage` | Need and documented sites for the twelve detailed categories. | RQ2 |
| `fig07_sites_map` | Sites drawn over older-adult need, coloured by language group. | RQ2 |
| `fig08_distance` | Share of need within 5 km and 10 km of a matching site, with median distance. | RQ2 |
| `fig09_detailed_languages` | Need count and percentage for the twelve detailed categories (ages 5+). | RQ3 |
| `fig10_site_language_visibility` | Languages documented at sites and their visibility in the census. | RQ3 |
| `fig11_barrier_overlap` | Language need, hearing difficulty, and the tracts high in both. | Extension |

## Repository layout

```
src/                 analysis, visualization, and test modules
data/
  raw/               ACS API responses, variable metadata, site list,
                     geocoded sites
  clean/             tidy tables written by data_cleaning.py
results/
  tables/            CSV tables written by analysis.py and eda_stats.py
  figures/           figures written by visualizations.py
  eda_summary.md     summary written by eda_stats.py
docs/
  report_brief.md    summary of the results for writing the report
  proposal.pdf       Part 1 proposal
  eda.pdf            Part 2 EDA report
  eda_report.md      source for eda.pdf
  eda_figures/       figures used in the Part 2 report
  assignment/        course specifications
requirements.txt
```
