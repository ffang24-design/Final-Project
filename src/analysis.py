"""
CSE 163 Final Project
Final analysis for the three research questions and the access-barrier
extension.

RQ1: Which language groups among King County adults aged 65+ have the
     greatest need for English assistance, and where do they live?
RQ2: How well do the languages documented for Sound Generations sites
     cover those needs, by count and by distance?
RQ3: What do the broad census language categories hide?
Extension: where do language need and hearing difficulty overlap?

Reads the tables written by data_cleaning.py and geocode_sites.py and
writes the result tables to results/tables/ (files starting with rq1_,
rq2_, rq3_ and barrier_).

Run from the repository root (after data_cleaning.py):
    python src/analysis.py
"""

import math
import os

import geopandas as gpd
import numpy as np
import pandas as pd

import data_cleaning as dc

TABLE_DIR = os.path.join(dc.ROOT, 'results', 'tables')
TRACT_SHAPEFILE = os.path.join(dc.RAW_DIR, 'tl_2020_53_tract',
                               'tl_2020_53_tract.shp')
GEOCODED_FILE = os.path.join(dc.RAW_DIR, 'sites_geocoded.csv')

Z_90 = 1.645            # ACS margins of error are 90% margins
RELIABLE_CV = 30        # CV (%) above this is commonly called unreliable
HIGH_QUANTILE = 0.75    # tracts at or above this quantile count as "high"
NEAR_KM = [5, 10]       # distance thresholds for "a site nearby"
METRIC_CRS = 'EPSG:32610'   # UTM zone 10N, distances in metres
ALL_LANGUAGES = 'All non-English languages'
ANY_SITE = 'Any site'

# How visible a C16001 category makes a single language.
CATEGORY_KIND = {
    'Spanish': 'own category',
    'Korean': 'own category',
    'Chinese (incl. Mandarin, Cantonese)': 'own category',
    'Vietnamese': 'own category',
    'Tagalog (incl. Filipino)': 'own category',
    'Arabic': 'own category',
    'French, Haitian, or Cajun': 'named in a shared category',
    'German or other West Germanic languages':
        'named in a shared category',
    'Russian, Polish, or other Slavic languages':
        'named in a shared category',
    'Other Indo-European languages': 'residual category',
    'Other Asian and Pacific Island languages': 'residual category',
    'Other and unspecified languages': 'residual category',
}
# Site languages that are named in the title of a shared category.
NAMED_IN_SHARED = ['russian']


# ---------------------------------------------------------------------------
# ACS uncertainty helpers
# ---------------------------------------------------------------------------

def difference_test(est_a, moe_a, est_b, moe_b):
    """
    Tests whether two ACS estimates differ, using their 90% margins of
    error. Returns (z, significant), where z is the difference divided by
    its standard error and significant is True if |z| > 1.645 (the 90%
    level the Census Bureau uses). z is NaN if both margins are zero.
    """
    se = math.sqrt((moe_a / Z_90) ** 2 + (moe_b / Z_90) ** 2)
    if se == 0:
        return float('nan'), False
    z = (est_a - est_b) / se
    return z, abs(z) > Z_90


def proportion_moe(numerator, denominator, moe_num, moe_den):
    """
    Returns the 90% margin of error, in percentage points, of the
    percentage numerator / denominator * 100 using the Census Bureau
    formula for a proportion. When the term under the square root is
    negative the ratio formula is used instead, as the Census ACS
    handbook instructs. NaN where the denominator is zero or missing.
    Takes four numbers and returns a number, or four Series (or arrays) of
    the same length and returns a Series.
    """
    scalar = np.isscalar(numerator)
    numerator = pd.Series(np.asarray(numerator, dtype=float).ravel())
    denominator = pd.Series(np.asarray(denominator, dtype=float).ravel())
    moe_num = pd.Series(np.asarray(moe_num, dtype=float).ravel())
    moe_den = pd.Series(np.asarray(moe_den, dtype=float).ravel())
    denominator = denominator.where(denominator > 0)
    p = numerator / denominator
    inside = moe_num ** 2 - (p ** 2) * (moe_den ** 2)
    ratio = moe_num ** 2 + (p ** 2) * (moe_den ** 2)
    inside = inside.where(inside >= 0, ratio)
    result = np.sqrt(inside) / denominator * 100
    if scalar:
        return float(result.iloc[0])
    return result


def weighted_median(values, weights):
    """
    Returns the weighted median of values: the smallest value at which
    the cumulative weight reaches half of the total weight. Rows with a
    missing value or weight are ignored. NaN if the total weight is zero.
    """
    df = pd.DataFrame({'v': values, 'w': weights}).dropna()
    df = df[df['w'] > 0].sort_values('v')
    total = df['w'].sum()
    if len(df) == 0 or total == 0:
        return float('nan')
    position = (df['w'].cumsum() >= total / 2).to_numpy().argmax()
    return float(df['v'].iloc[position])


# ---------------------------------------------------------------------------
# RQ1: need by broad language group (adults 65+)
# ---------------------------------------------------------------------------

def older_rows(b16004_tidy):
    """
    Returns the rows of a tidy B16004 table for adults 65 and over.
    """
    return b16004_tidy[b16004_tidy['age_group'] == dc.OLDER_ADULTS]


def county_overview(b16004_tidy):
    """
    Takes the tidy B16004 table for one geography and returns a DataFrame
    of measures for adults 65+: population, people who speak only English,
    people who speak another language, people who speak English less than
    "very well" (the need), its margin of error, and the need as a
    percentage of all adults 65+ and of those who speak another language.
    """
    older = older_rows(b16004_tidy)
    total_rows = older[older['english_ability'] == 'Total']
    population = total_rows.loc[total_rows['language'] == 'Total',
                                'estimate'].sum()
    only_english = total_rows.loc[total_rows['language'] == 'Only English',
                                  'estimate'].sum()
    need_rows = older[older['english_ability'].isin(dc.NEED_LEVELS)]
    need = need_rows['estimate'].sum()
    need_moe = dc.combined_moe(need_rows['moe'])
    other = population - only_english
    measures = [
        ('Adults 65+', population),
        ('Speak only English', only_english),
        ('Speak another language at home', other),
        ('Speak English less than very well (need)', need),
        ('Need margin of error (90%)', need_moe),
        ('Need as % of all adults 65+', need / population * 100),
        ('Need as % of 65+ who speak another language',
         need / other * 100),
        ('Another language as % of all adults 65+',
         other / population * 100),
    ]
    return pd.DataFrame(measures, columns=['measure', 'value'])


def group_need_summary(b16004_tidy):
    """
    Takes the tidy B16004 table for one geography and returns one row per
    broad language group for adults 65+ with the number of speakers, the
    number needing English assistance, margins of error, the within-group
    need percentage and its margin of error, the 90% interval of the
    need, the coefficient of variation, and the group's share of all
    need. Sorted from the largest need to the smallest.
    """
    need = dc.older_adult_need(b16004_tidy)
    older = older_rows(b16004_tidy)
    totals = older[(older['english_ability'] == 'Total')
                   & (~older['language'].isin(['Total', 'Only English']))]
    total_moe = totals.set_index('language')['moe']
    need['total_moe'] = need['language'].map(total_moe)
    need['need_low'] = need['need_65plus'] - need['need_moe']
    need['need_high'] = need['need_65plus'] + need['need_moe']
    need['need_pct_moe'] = proportion_moe(
        need['need_65plus'], need['total_65plus'], need['need_moe'],
        need['total_moe']).to_numpy()
    need['share_of_all_need_pct'] = (need['need_65plus']
                                     / need['need_65plus'].sum() * 100)
    need['share_of_speakers_pct'] = (need['total_65plus']
                                     / need['total_65plus'].sum() * 100)
    columns = ['language', 'total_65plus', 'total_moe', 'need_65plus',
               'need_moe', 'need_low', 'need_high', 'need_cv', 'need_pct',
               'need_pct_moe', 'share_of_all_need_pct',
               'share_of_speakers_pct']
    return (need[columns].sort_values('need_65plus', ascending=False)
            .reset_index(drop=True))


def pairwise_tests(summary, label_col, est_col, moe_col):
    """
    Takes a table with one row per group and returns one row per pair of
    groups with the difference between their estimates, the z statistic,
    and whether the difference is significant at the 90% level.
    """
    rows = []
    records = summary[[label_col, est_col, moe_col]].to_numpy().tolist()
    for i in range(len(records)):
        for j in range(i + 1, len(records)):
            name_a, est_a, moe_a = records[i]
            name_b, est_b, moe_b = records[j]
            z, significant = difference_test(est_a, moe_a, est_b, moe_b)
            rows.append({'group_a': name_a, 'group_b': name_b,
                         'difference': est_a - est_b, 'z': z,
                         'significant_90': significant})
    return pd.DataFrame(rows, columns=['group_a', 'group_b', 'difference',
                                       'z', 'significant_90'])


def tract_totals(b16004_tract_tidy):
    """
    Takes the tidy tract-level B16004 table and returns one row per tract
    with the population 65+, the number of adults 65+ who speak another
    language, the number who need English assistance (all language groups
    together), its margin of error and coefficient of variation, and the
    need as a percentage of all adults 65+ in the tract.
    """
    older = older_rows(b16004_tract_tidy)
    totals = older[older['english_ability'] == 'Total']
    population = (totals[totals['language'] == 'Total']
                  .set_index('GEOID')['estimate'].rename('pop_65plus'))
    only_english = (totals[totals['language'] == 'Only English']
                    .set_index('GEOID')['estimate'])
    need_rows = older[older['english_ability'].isin(dc.NEED_LEVELS)]
    grouped = need_rows.groupby('GEOID')
    need = grouped['estimate'].sum().rename('need_65plus')
    squared = (need_rows['moe'] ** 2).groupby(need_rows['GEOID']).sum()
    result = pd.concat([population, need], axis=1)
    result['other_language_65plus'] = population - only_english
    result['need_moe'] = np.sqrt(squared)
    result['need_cv'] = dc.coefficient_of_variation(result['need_65plus'],
                                                    result['need_moe'])
    result['need_pct_of_65plus'] = dc.percent(result['need_65plus'],
                                              result['pop_65plus'])
    return result.reset_index()


def tracts_for_share(values, share=0.5):
    """
    Returns the smallest number of tracts that together hold at least the
    given share of the total of values (largest tracts first). NaN if the
    total is zero.
    """
    ordered = np.sort(np.nan_to_num(np.asarray(values, dtype=float)))[::-1]
    total = ordered.sum()
    if total == 0:
        return float('nan')
    cumulative = np.cumsum(ordered)
    return int(np.searchsorted(cumulative, share * total - 1e-9) + 1)


def top_share(values, fraction=0.1):
    """
    Returns the percentage of the total of values held by the largest
    fraction of tracts (for example the top 10%). NaN if the total is
    zero.
    """
    ordered = np.sort(np.nan_to_num(np.asarray(values, dtype=float)))[::-1]
    total = ordered.sum()
    if total == 0:
        return float('nan')
    count = int(math.ceil(len(ordered) * fraction))
    return float(ordered[:count].sum() / total * 100)


def concentration(tract_need, value_col, by='language'):
    """
    Describes how concentrated need is across tracts. Returns one row per
    group in the by column, plus a row for all groups combined, with the
    number of tracts, the number with a non-zero estimate, the number of
    tracts that hold half of the need, and the share of need in the top
    10% and top 20% of tracts.
    """
    groups = [(name, group[value_col])
              for name, group in tract_need.groupby(by, sort=False)]
    combined = tract_need.groupby('GEOID')[value_col].sum()
    groups.append((ALL_LANGUAGES, combined))
    rows = []
    for name, values in groups:
        rows.append({
            by: name,
            'tracts': len(values),
            'tracts_with_need': int((values > 0).sum()),
            'tracts_holding_half': tracts_for_share(values, 0.5),
            'top_10pct_share': top_share(values, 0.1),
            'top_20pct_share': top_share(values, 0.2),
        })
    return pd.DataFrame(rows)


def reliability(tract_need, value_col, by='language'):
    """
    Summarizes how reliable the tract estimates are. Returns one row per
    group with the number of tract estimates, how many are zero (their
    CV is undefined), how many have a CV above 30% (unreliable), how many
    have a CV of 30% or less (reliable), and the percentage of the
    group's need that sits in reliable tract estimates.
    """
    rows = []
    for name, group in tract_need.groupby(by, sort=False):
        cv = group['need_cv']
        reliable = cv <= RELIABLE_CV
        total = group[value_col].sum()
        share = float('nan')
        if total > 0:
            share = group.loc[reliable, value_col].sum() / total * 100
        rows.append({
            by: name,
            'tract_estimates': len(group),
            'zero_estimates': int((group[value_col] == 0).sum()),
            'cv_over_30': int((cv > RELIABLE_CV).sum()),
            'cv_30_or_less': int(reliable.sum()),
            'pct_of_estimates_reliable': reliable.mean() * 100,
            'pct_of_need_in_reliable': share,
        })
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# RQ2: site coverage
# ---------------------------------------------------------------------------

def load_sites(path):
    """
    Reads the raw site list and returns it with the numeric column
    meal_days_per_week and a site_id column (the row position), which
    links the site list to the geocoded file.
    """
    sites = pd.read_csv(path)
    sites['meal_days_per_week'] = pd.to_numeric(
        sites['meal_days_per_week'], errors='coerce')
    sites['site_id'] = range(len(sites))
    return sites


def site_language_pairs(sites):
    """
    Takes the site list and returns one row per site and C16001 language
    category (sites with no language information get 'Unknown'), with the
    matching B16004 broad group.
    """
    pairs = dc.clean_site_list(sites, site_col='site_id',
                               language_map=dc.SITE_LANGUAGE_MAP)
    pairs['site_id'] = pairs['site_id'].astype(int)
    pairs['broad_group'] = pairs['language'].map(dc.DETAILED_TO_BROAD)
    return pairs


def site_counts(pairs, by='language'):
    """
    Takes site-language pairs and returns one row per language category
    (or broad group) with the number of distinct sites, the number whose
    language is stated on a web page rather than inferred, and the total
    meal days per week at those sites (a rough capacity measure).
    """
    known = pairs[pairs[by].notna() & (pairs[by] != 'Unknown')]
    known = known.drop_duplicates(['site_id', by])
    stated = known[known['language_basis'] == 'stated']
    counts = pd.DataFrame({
        'n_sites': known.groupby(by)['site_id'].nunique(),
        'n_sites_stated': stated.groupby(by)['site_id'].nunique(),
        'site_days_per_week': known.groupby(by)[
            'meal_days_per_week'].sum(),
    })
    counts['n_sites_stated'] = counts['n_sites_stated'].fillna(0)
    return counts.astype({'n_sites': int, 'n_sites_stated': int}
                         ).reset_index()


def coverage_table(need, counts, label_col, need_col):
    """
    Left-merges site counts onto a need table so every population group
    is kept. Adds each group's share of need and of site listings, the
    number of people needing assistance per site and per weekly meal day
    (NaN when there is no site), and a status column that says whether a
    matching site is documented.
    """
    merged = need.merge(counts, on=label_col, how='left')
    for column in ['n_sites', 'n_sites_stated']:
        merged[column] = merged[column].fillna(0).astype(int)
    merged['site_days_per_week'] = merged['site_days_per_week'].fillna(0)
    merged['need_share_pct'] = (merged[need_col]
                                / merged[need_col].sum() * 100)
    merged['site_share_pct'] = (merged['n_sites']
                                / max(merged['n_sites'].sum(), 1) * 100)
    sites = merged['n_sites'].where(merged['n_sites'] > 0)
    days = merged['site_days_per_week'].where(
        merged['site_days_per_week'] > 0)
    merged['need_per_site'] = merged[need_col] / sites
    merged['need_per_site_day'] = merged[need_col] / days
    merged['status'] = np.where(
        merged['n_sites'] == 0, 'no documented site',
        np.where(merged['n_sites_stated'] == 0, 'inferred only',
                 'stated'))
    return merged.sort_values(need_col, ascending=False).reset_index(
        drop=True)


def site_points(sites, geocoded):
    """
    Joins the site list to its geocoded coordinates and returns a
    GeoDataFrame of the matched sites in a metric coordinate system.
    """
    located = sites.join(geocoded[['match', 'lon', 'lat', 'GEOID']])
    located = located[located['match'].fillna(False).astype(bool)]
    points = gpd.GeoDataFrame(
        located, geometry=gpd.points_from_xy(located['lon'],
                                             located['lat']),
        crs='EPSG:4326').to_crs(METRIC_CRS)
    return points


def nearest_site_km(tracts, points, pairs):
    """
    For every tract and every broad language group, finds the distance in
    kilometres from the tract's interior point to the nearest site that
    documents a language in that group, and to the nearest site of any
    kind. Returns one row per tract and group: GEOID, language,
    nearest_km. tracts and points must use the same metric coordinate
    system.
    """
    centers = tracts.geometry.representative_point()
    xy = np.column_stack([centers.x, centers.y])
    targets = [(ANY_SITE, points)]
    for group in sorted(pairs['broad_group'].dropna().unique()):
        ids = pairs.loc[pairs['broad_group'] == group, 'site_id']
        targets.append((group, points[points['site_id'].isin(ids)]))
    frames = []
    for name, subset in targets:
        if len(subset) == 0:
            nearest = np.full(len(tracts), np.nan)
        else:
            site_xy = np.column_stack([subset.geometry.x,
                                       subset.geometry.y])
            gaps = xy[:, None, :] - site_xy[None, :, :]
            nearest = np.sqrt((gaps ** 2).sum(axis=2)).min(axis=1) / 1000
        frames.append(pd.DataFrame({'GEOID': tracts['GEOID'].to_numpy(),
                                    'language': name,
                                    'nearest_km': nearest}))
    return pd.concat(frames, ignore_index=True)


def distance_summary(tract_need, distances, value_col):
    """
    Combines tract need with the distance to the nearest matching site.
    Returns one row per language group with the need, the need-weighted
    median and mean distance, and the percentage of need that lives
    within 5 km and within 10 km of a matching site.
    """
    merged = tract_need.merge(distances, on=['GEOID', 'language'],
                              how='inner')
    rows = []
    for name, group in merged.groupby('language', sort=False):
        total = group[value_col].sum()
        row = {'language': name, 'need': total,
               'median_km': weighted_median(group['nearest_km'],
                                            group[value_col]),
               'mean_km': float('nan')}
        if total > 0:
            row['mean_km'] = ((group['nearest_km'] * group[value_col])
                              .sum() / total)
        for limit in NEAR_KM:
            near = group.loc[group['nearest_km'] <= limit, value_col].sum()
            share = near / total * 100 if total > 0 else float('nan')
            row['pct_within_' + str(limit) + 'km'] = share
        rows.append(row)
    return pd.DataFrame(rows)


def sites_by_city(sites, pairs):
    """
    Counts where the sites are. Returns one row per broad language group,
    plus a row for all sites, with the number of sites, the number in the
    city of Seattle, and the percentage in Seattle. Uses the city written
    on the site list, so sites without an address are not counted.
    """
    with_city = sites[sites['city'].notna()]
    groups = [(ANY_SITE, with_city)]
    for name in sorted(pairs['broad_group'].dropna().unique()):
        ids = pairs.loc[pairs['broad_group'] == name, 'site_id']
        groups.append((name, with_city[with_city['site_id'].isin(ids)]))
    rows = []
    for name, group in groups:
        in_seattle = int((group['city'] == 'Seattle').sum())
        rows.append({'language': name, 'sites': len(group),
                     'sites_in_seattle': in_seattle,
                     'pct_sites_in_seattle':
                         in_seattle / max(len(group), 1) * 100})
    return pd.DataFrame(rows)


def site_overview(sites, pairs):
    """
    Returns a DataFrame of measures that describe the site list: how many
    site addresses it has, how many have a language that is stated on a
    web page, inferred from the community named, or not documented, and
    how many distinct languages and census categories appear.
    """
    basis = sites['language_basis'].value_counts()
    known = pairs[pairs['language'] != 'Unknown']
    raw = (sites['languages'].dropna().str.split(r'\s*;\s*', regex=True)
           .explode().str.strip())
    measures = [
        ('Site addresses listed', len(sites)),
        ('Sites with a street address', int(sites['address'].notna().sum())),
        ('Sites with a language stated on a web page',
         int(basis.get('stated', 0))),
        ('Sites with a language inferred from the community named',
         int(basis.get('inferred_from_community', 0))),
        ('Sites with no language information', int(basis.get('none', 0))),
        ('Distinct languages named', int(raw[raw != ''].nunique())),
        ('Census (C16001) categories with at least one site',
         int(known['language'].nunique())),
        ('Sites in the city of Seattle',
         int((sites['city'] == 'Seattle').sum())),
    ]
    return pd.DataFrame(measures, columns=['measure', 'value'])


# ---------------------------------------------------------------------------
# RQ3: what broad categories hide
# ---------------------------------------------------------------------------

def detailed_summary(c16001_tidy):
    """
    Takes the tidy C16001 table for one geography (ages 5+) and returns
    one row per detailed language with speakers, need, margins of error,
    the within-language need percentage and its margin of error, the
    broad group, the language's share of its broad group's need, and how
    visible the category makes a single language (CATEGORY_KIND).
    """
    need = dc.detailed_need(c16001_tidy)
    totals = c16001_tidy[(c16001_tidy['english_ability'] == 'Total')]
    total_moe = totals.set_index('language')['moe']
    need['total_moe'] = need['language'].map(total_moe)
    need['need_pct_moe'] = proportion_moe(
        need['need_5plus'], need['total_5plus'], need['need_moe'],
        need['total_moe']).to_numpy()
    need['share_of_group_need_pct'] = (
        need['need_5plus']
        / need.groupby('broad_group')['need_5plus'].transform('sum') * 100)
    need['category_kind'] = need['language'].map(CATEGORY_KIND)
    columns = ['language', 'broad_group', 'category_kind', 'total_5plus',
               'total_moe', 'need_5plus', 'need_moe', 'need_cv',
               'need_pct', 'need_pct_moe', 'share_of_group_need_pct']
    return (need[columns]
            .sort_values(['broad_group', 'need_5plus'],
                         ascending=[True, False]).reset_index(drop=True))


def broad_group_spread(detailed, group_summary):
    """
    Takes the detailed (5+) summary and the broad-group (65+) summary and
    returns one row per broad group showing what the group hides: how
    many detailed categories it contains, the lowest and highest
    within-language need percentages inside it, the largest detailed
    language and its share, the share of the group's 5+ need that falls
    in residual ("other") categories, and the group's 65+ need.
    """
    rows = []
    for name, group in detailed.groupby('broad_group', sort=False):
        ordered = group.sort_values('need_5plus', ascending=False)
        lowest = group.sort_values('need_pct').iloc[0]
        highest = group.sort_values('need_pct').iloc[-1]
        residual = group[group['category_kind'] == 'residual category']
        rows.append({
            'broad_group': name,
            'detailed_categories': len(group),
            'need_5plus': group['need_5plus'].sum(),
            'lowest_need_pct_language': lowest['language'],
            'lowest_need_pct': lowest['need_pct'],
            'highest_need_pct_language': highest['language'],
            'highest_need_pct': highest['need_pct'],
            'need_pct_range': highest['need_pct'] - lowest['need_pct'],
            'largest_language': ordered['language'].iloc[0],
            'largest_language_share_pct':
                ordered['share_of_group_need_pct'].iloc[0],
            'residual_share_pct': (residual['need_5plus'].sum()
                                   / group['need_5plus'].sum() * 100),
        })
    spread = pd.DataFrame(rows)
    older = group_summary.set_index('language')
    spread['need_65plus'] = spread['broad_group'].map(
        older['need_65plus'])
    spread['need_pct_65plus'] = spread['broad_group'].map(older['need_pct'])
    return spread


def site_language_visibility(sites):
    """
    Takes the site list and returns one row per language named for a site
    with the number of sites, the C16001 category it falls in, and how
    visible that category makes it: 'own category', 'named in a shared
    category', or 'residual category' (the census has no number for it).
    """
    listed = sites[sites['languages'].notna()].set_index('site_id')
    raw = (listed['languages'].str.split(r'\s*;\s*', regex=True)
           .explode().str.strip())
    table = pd.DataFrame({'site_id': raw.index.to_numpy(),
                          'site_language': raw.to_numpy()})
    table = table[table['site_language'] != '']
    counts = (table.groupby('site_language')['site_id'].nunique()
              .rename('n_sites').reset_index())
    lower = counts['site_language'].str.lower()
    counts['census_category'] = lower.map(dc.SITE_LANGUAGE_MAP)
    counts['visibility'] = counts['census_category'].map(CATEGORY_KIND)
    shared = (counts['visibility'] == 'named in a shared category')
    unnamed = shared & ~lower.isin(NAMED_IN_SHARED)
    counts.loc[unnamed, 'visibility'] = 'residual category'
    return counts.sort_values(['visibility', 'n_sites'],
                              ascending=[True, False]).reset_index(
                                  drop=True)


# ---------------------------------------------------------------------------
# Extension: language need and hearing difficulty
# ---------------------------------------------------------------------------

def rank_correlation(a, b):
    """
    Returns the Spearman rank correlation of two Series: the Pearson
    correlation of their ranks, using rows where both have a value.
    """
    both = pd.DataFrame({'a': a, 'b': b}).dropna()
    return both['a'].rank().corr(both['b'].rank())


def barrier_overlap(tract_need, hearing):
    """
    Merges tract-level language need (65+) with tract-level hearing
    difficulty (65+). Adds flags for tracts in the top quarter of each
    count and of both. Returns the merged tract table.
    """
    merged = tract_need.merge(
        hearing[['GEOID', 'universe_65plus', 'hearing_65plus',
                 'hearing_moe', 'hearing_pct']], on='GEOID', how='inner')
    need_cut = merged['need_65plus'].quantile(HIGH_QUANTILE)
    hearing_cut = merged['hearing_65plus'].quantile(HIGH_QUANTILE)
    merged['high_need'] = merged['need_65plus'] >= need_cut
    merged['high_hearing'] = merged['hearing_65plus'] >= hearing_cut
    merged['high_both'] = merged['high_need'] & merged['high_hearing']
    return merged


def overlap_summary(overlap):
    """
    Takes the table from barrier_overlap and returns a DataFrame of
    measures: tract counts in each high group, the share of county
    language need and hearing difficulty in the tracts that are high on
    both, and the Spearman rank correlations between the two barriers
    (counts and percentages).
    """
    both = overlap[overlap['high_both']]
    measures = [
        ('Tracts', len(overlap)),
        ('Tracts high in language need', int(overlap['high_need'].sum())),
        ('Tracts high in hearing difficulty',
         int(overlap['high_hearing'].sum())),
        ('Tracts high in both', len(both)),
        ('Tracts high in both, expected if unrelated',
         overlap['high_need'].mean() * overlap['high_hearing'].mean()
         * len(overlap)),
        ('% of language need in tracts high in both',
         both['need_65plus'].sum() / overlap['need_65plus'].sum() * 100),
        ('% of hearing difficulty in tracts high in both',
         both['hearing_65plus'].sum() / overlap['hearing_65plus'].sum()
         * 100),
        ('Spearman correlation of counts',
         rank_correlation(overlap['need_65plus'],
                          overlap['hearing_65plus'])),
        ('Spearman correlation of percentages',
         rank_correlation(overlap['need_pct_of_65plus'],
                          overlap['hearing_pct'])),
    ]
    return pd.DataFrame(measures, columns=['measure', 'value'])


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def read_clean(name):
    """
    Returns data/clean/<name>.csv as a DataFrame with GEOID as text.
    """
    return pd.read_csv(os.path.join(dc.CLEAN_DIR, name + '.csv'),
                       dtype={'GEOID': str})


def save(table, name):
    """
    Saves a result table to results/tables/<name>.csv and returns it.
    """
    table.to_csv(os.path.join(TABLE_DIR, name + '.csv'), index=False)
    print('Wrote', name, table.shape)
    return table


def load_tracts(shapefile):
    """
    Returns the King County 2020 census tracts as a GeoDataFrame in the
    metric coordinate system.
    """
    tracts = gpd.read_file(shapefile)
    tracts = tracts[tracts['COUNTYFP'] == dc.COUNTY]
    return tracts.to_crs(METRIC_CRS).reset_index(drop=True)


def run_rq1(county_tidy, tract_tidy, tract_need):
    """
    Computes and saves the RQ1 tables. Returns the broad-group summary
    and the tract totals.
    """
    save(county_overview(county_tidy), 'rq1_county_overview')
    summary = save(group_need_summary(county_tidy), 'rq1_group_need')
    save(pairwise_tests(summary, 'language', 'need_65plus', 'need_moe'),
         'rq1_pairwise_need_tests')
    save(pairwise_tests(summary, 'language', 'need_pct', 'need_pct_moe'),
         'rq1_pairwise_rate_tests')
    save(concentration(tract_need, 'need_65plus'), 'rq1_concentration')
    totals = save(tract_totals(tract_tidy), 'rq1_tract_totals')
    combined = totals.assign(language=ALL_LANGUAGES)
    save(pd.concat([reliability(tract_need, 'need_65plus'),
                    reliability(combined, 'need_65plus')],
                   ignore_index=True), 'rq1_reliability')
    return summary, totals


def run_rq2(sites, summary, detailed, tract_need, totals):
    """
    Computes and saves the RQ2 tables: coverage by detailed language
    (ages 5+) and by broad group (65+), and, when the tract boundaries
    and geocoded sites are available, distances to the nearest site.
    """
    pairs = site_language_pairs(sites)
    save(pairs.drop(columns=['language_source_url', 'site_source_url']),
         'rq2_site_language_pairs')
    save(site_overview(sites, pairs), 'rq2_site_overview')
    save(sites_by_city(sites, pairs), 'rq2_sites_by_city')
    save(coverage_table(detailed, site_counts(pairs, 'language'),
                        'language', 'need_5plus'), 'rq2_coverage_detailed')
    broad_counts = site_counts(pairs, 'broad_group').rename(
        columns={'broad_group': 'language'})
    save(coverage_table(summary, broad_counts, 'language', 'need_65plus'),
         'rq2_coverage_broad')
    if not (os.path.exists(TRACT_SHAPEFILE)
            and os.path.exists(GEOCODED_FILE)):
        print('Tract boundaries or geocoded sites not found; distance '
              'analysis skipped (see README).')
        return
    tracts = load_tracts(TRACT_SHAPEFILE)
    geocoded = pd.read_csv(GEOCODED_FILE, dtype={'GEOID': str})
    points = site_points(sites, geocoded)
    distances = nearest_site_km(tracts, points, pairs)
    save(distances, 'rq2_tract_distances')
    all_need = totals[['GEOID', 'need_65plus']].assign(language=ANY_SITE)
    need = pd.concat([tract_need[['GEOID', 'language', 'need_65plus']],
                      all_need], ignore_index=True)
    save(distance_summary(need, distances, 'need_65plus'),
         'rq2_distance_summary')


def main():
    os.makedirs(TABLE_DIR, exist_ok=True)
    county_tidy = read_clean('b16004_county_tidy')
    tract_tidy = read_clean('b16004_tract_tidy')
    tract_need = read_clean('b16004_tract_need65')
    summary, totals = run_rq1(county_tidy, tract_tidy, tract_need)

    detailed = save(detailed_summary(read_clean('c16001_county_tidy')),
                    'rq3_detailed_languages')
    save(broad_group_spread(detailed, summary), 'rq3_broad_group_spread')
    sites = load_sites(dc.SITE_FILE)
    save(site_language_visibility(sites), 'rq3_site_language_visibility')

    run_rq2(sites, summary, detailed, tract_need, totals)

    hearing_path = os.path.join(dc.CLEAN_DIR, 'b18102_tract_hearing.csv')
    if os.path.exists(hearing_path):
        hearing = pd.read_csv(hearing_path, dtype={'GEOID': str})
        overlap = save(barrier_overlap(totals, hearing),
                       'barrier_tract_overlap')
        save(overlap_summary(overlap), 'barrier_overlap_summary')
    else:
        print('Hearing difficulty table not found; overlap analysis '
              'skipped (see README).')


if __name__ == '__main__':
    main()
