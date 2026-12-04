# Language Access Needs for Older Adults in King County

CSE 163 final project by Falinna Fang, Yao Chen, and Landy Zhong.

We ask which language groups among King County adults aged 65 and over
have the greatest need for English assistance, how well the language
offerings documented for Sound Generations program sites cover those
needs, and what broad census language categories hide about specific
communities.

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
| 2020 TIGER/Line census tracts, Washington | not committed (large) | Download https://www2.census.gov/geo/tiger/TIGER2020/TRACT/tl_2020_53_tract.zip and unzip it into `data/raw/tl_2020_53_tract/`, so that `data/raw/tl_2020_53_tract/tl_2020_53_tract.shp` exists. |
| Sound Generations site list | `data/raw/sound_generations_sites.csv` | Nothing. See below for how it was compiled. |

Without the tract boundaries the bar charts and tables are still
produced; the maps and the boundary-merge check are skipped with a
message.

### Downloading the ACS tables again (optional)

Delete the four ACS CSVs in `data/raw/`, get a free key at
https://api.census.gov/data/key_signup.html, and set
`export CENSUS_API_KEY=<your key>` (or save it in `~/.census_api_key`)
before running `data_cleaning.py`. Never commit the key. Example query:

```
https://api.census.gov/data/2024/acs/acs5?get=group(B16004)&for=tract:*&in=state:53%20county:033&key=<key>
```

### Sound Generations site list

We compiled `data/raw/sound_generations_sites.csv` by hand on 2026-12-04
from Sound Generations' public Community Dining locations page
(https://soundgenerations.org/our-programs/food-security/community-dining/locations/).
It has one row per site address (48 rows) with these columns:

- `site`, `address`, `city`, `zip`, `schedule`: as written on the page.
- `section`: the heading the site is listed under on the page.
- `community_stated`: the community or cuisine the page names for the
  site, such as "Vietnamese meals".
- `languages`: languages for the site, separated by semicolons.
- `language_basis`: `stated` if a web page names the language
  (`language_source_url` gives that page), `inferred_from_community` if
  we inferred it from `community_stated`, and `none` if no language
  information was found.
- `site_source_url`, `retrieved`: where and when the row was collected.

`data_cleaning.py` maps each language to one of the twelve C16001
language categories (`SITE_LANGUAGE_MAP`) so that site counts can be
compared with ACS need estimates.

Most languages are inferred from the community or cuisine named on the
page, not from a statement about the language of service. The report
discusses this limitation.

## Files

| File | Description |
|---|---|
| `src/data_cleaning.py` | Loads (or downloads) the ACS tables, cleans and reshapes them into tidy tables, computes English assistance need by language, and cleans the site list. Writes `data/clean/`. |
| `src/eda_stats.py` | Reads `data/clean/` and reports dataset size, missing data, descriptive statistics, category counts, the broad-versus-detailed language comparison, the tract boundary merge check, and site counts by language. Writes `results/tables/` and `results/eda_summary.md`. |
| `src/visualizations.py` | Reads `data/clean/` and the tract boundaries and saves the six figures to `results/figures/`. |
| `src/test_data_cleaning.py` | Tests for `data_cleaning.py` using small hand-made inputs. |
| `src/test_eda_stats.py` | Tests for `eda_stats.py` using small hand-made inputs. |
| `requirements.txt` | Libraries to install. |

## How to reproduce the results

Run these in order from the repository root:

```
python src/data_cleaning.py      # writes data/clean/
python src/eda_stats.py          # writes results/tables/ and results/eda_summary.md
python src/visualizations.py     # writes results/figures/
```

To run the tests and the style check:

```
python src/test_data_cleaning.py
python src/test_eda_stats.py
flake8 src
```

Each test program prints a message when all of its tests pass. The tests
need no downloaded data or network access.

## Repository layout

```
src/                 analysis, visualization, and test modules
data/
  raw/               ACS API responses, variable metadata, site list
  clean/             tidy tables written by data_cleaning.py
results/
  tables/            CSV tables written by eda_stats.py
  figures/           figures written by visualizations.py
  eda_summary.md     summary written by eda_stats.py
docs/
  proposal.pdf       Part 1 proposal
  eda.pdf            Part 2 EDA report
  eda_report.md      source for eda.pdf
  assignment/        course specifications
requirements.txt
```
