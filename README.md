# Language Access Needs for Older Adults in King County

CSE 163 final project by Falinna Fang, Yao Chen, and Landy Zhong.

We ask which language groups among King County adults aged 65 and over
have the greatest need for English assistance, how well the languages
documented for Sound Generations Community Dining sites cover those
needs, and what broad census language categories hide about specific
communities. As an extension we look at where language need and hearing
difficulty overlap.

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
| ACS 2024 5-year table B18102 (hearing difficulty by age), King County | `data/raw/B18102_*.csv` if present | Only needed for the hearing-difficulty extension. If the files are not in `data/raw/`, set a Census API key (below) and run `data_cleaning.py`. |

Without the tract boundaries the tables and bar charts are still
produced; the maps and the distance analysis are skipped with a message.
Without the B18102 files the hearing-difficulty overlap is skipped with a
message.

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

## Where each result in the report comes from

| Report item | Table (`results/tables/`) | Figure (`results/figures/`) |
|---|---|---|
| RQ1 county totals and group comparison | `rq1_county_overview`, `rq1_group_need`, `rq1_pairwise_*_tests` | `fig01_need_by_group` |
| RQ1 concentration and reliability of tract estimates | `rq1_concentration`, `rq1_reliability`, `rq1_tract_totals` | `fig02_concentration`, `fig03_need_maps_count`, `fig04_need_total_maps`, `fig05_need_maps_pct` |
| RQ2 coverage by language | `rq2_site_overview`, `rq2_coverage_detailed`, `rq2_coverage_broad` | `fig06_coverage` |
| RQ2 location and distance | `rq2_sites_by_city`, `rq2_distance_summary`, `rq2_tract_distances` | `fig07_sites_map`, `fig08_distance` |
| RQ3 detail hidden by broad groups | `rq3_detailed_languages`, `rq3_broad_group_spread`, `rq3_site_language_visibility` | `fig09_detailed_languages`, `fig10_site_language_visibility` |
| Extension: hearing difficulty | `barrier_overlap_summary`, `barrier_tract_overlap` | `fig11_barrier_overlap` |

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
