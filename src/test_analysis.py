"""
CSE 163 Final Project
Tests for analysis.py and geocode_sites.py on small hand-made inputs whose
answers can be worked out by hand. No downloaded data or network access
is needed.

Run from the repository root:  python src/test_analysis.py
"""

import math

import geopandas as gpd
import pandas as pd
from shapely.geometry import Point, box

import analysis
import geocode_sites

SPANISH = 'Spanish'
ASIAN = 'Asian and Pacific Island languages'
OTHER = 'Other and unspecified languages'
SLAVIC = 'Russian, Polish, or other Slavic languages'


def close(actual, expected):
    """
    Returns True if two numbers are equal to within 0.01.
    """
    return math.isclose(actual, expected, abs_tol=0.01)


def make_b16004_tidy():
    """
    Returns a small tidy B16004 table for one county: 1,000 adults 65+,
    700 who speak only English, 100 Spanish speakers (60 need assistance)
    and 200 Asian and Pacific Island language speakers (150 need it).
    """
    rows = [
        ('Total', 'Total', 1000, None),
        ('Only English', 'Total', 700, 30),
        (SPANISH, 'Total', 100, 10),
        (SPANISH, 'very well', 40, 5),
        (SPANISH, 'well', 30, 3),
        (SPANISH, 'not well', 20, 4),
        (SPANISH, 'not at all', 10, 0),
        (ASIAN, 'Total', 200, 20),
        (ASIAN, 'very well', 50, 5),
        (ASIAN, 'well', 50, 6),
        (ASIAN, 'not well', 60, 8),
        (ASIAN, 'not at all', 40, 0),
    ]
    tidy = pd.DataFrame(rows, columns=['language', 'english_ability',
                                       'estimate', 'moe'])
    tidy['moe'] = tidy['moe'].astype(float)
    tidy['GEOID'] = '53033'
    tidy['NAME'] = 'Test County'
    tidy['age_group'] = '65 years and over'
    young = tidy.assign(age_group='18 to 64 years', estimate=999)
    return pd.concat([tidy, young], ignore_index=True)


def make_sites():
    """
    Returns a small site list: A (Spanish and Russian, stated, Seattle),
    B (Somali, inferred, Kent), C (no language, Seattle) and D (Spanish,
    inferred, Seattle).
    """
    return pd.DataFrame({
        'site_id': [0, 1, 2, 3],
        'site': ['A', 'B', 'C', 'D'],
        'city': ['Seattle', 'Kent', 'Seattle', 'Seattle'],
        'address': ['1 A St', '2 B St', '3 C St', '4 D St'],
        'languages': ['Spanish; Russian', 'Somali', None, 'spanish'],
        'language_basis': ['stated', 'inferred_from_community', 'none',
                           'inferred_from_community'],
        'meal_days_per_week': [3.0, 2.0, 5.0, 1.0],
    })


def test_difference_test():
    z, significant = analysis.difference_test(100, 16.45, 80, 16.45)
    assert close(z, 1.41) and not significant
    z, significant = analysis.difference_test(100, 16.45, 50, 16.45)
    assert close(z, 3.54) and significant
    z, significant = analysis.difference_test(5, 0, 3, 0)
    assert math.isnan(z) and not significant


def test_proportion_moe():
    assert close(analysis.proportion_moe(50, 100, 10, 10), 8.66)
    # term under the root is negative, so the ratio formula is used
    assert close(analysis.proportion_moe(90, 100, 5, 20), 18.68)
    assert math.isnan(analysis.proportion_moe(5, 0, 1, 1))
    series = analysis.proportion_moe(pd.Series([50, 90]),
                                     pd.Series([100, 100]),
                                     pd.Series([10, 5]),
                                     pd.Series([10, 20]))
    assert close(series.iloc[0], 8.66) and close(series.iloc[1], 18.68)


def test_weighted_median():
    assert analysis.weighted_median([1, 2, 3], [1, 1, 1]) == 2
    assert analysis.weighted_median([1, 10], [3, 1]) == 1
    assert analysis.weighted_median([1, 10], [1, 3]) == 10
    assert math.isnan(analysis.weighted_median([1, 2], [0, 0]))


def test_county_overview():
    overview = analysis.county_overview(make_b16004_tidy())
    values = overview.set_index('measure')['value']
    assert values['Adults 65+'] == 1000
    assert values['Speak another language at home'] == 300
    assert values['Speak English less than very well (need)'] == 210
    # sqrt(3^2 + 4^2 + 0 + 6^2 + 8^2 + 0) = sqrt(125)
    assert close(values['Need margin of error (90%)'], 11.18)
    assert close(values['Need as % of all adults 65+'], 21.0)
    assert close(values['Need as % of 65+ who speak another language'],
                 70.0)


def test_group_need_summary():
    summary = analysis.group_need_summary(make_b16004_tidy())
    assert list(summary['language']) == [ASIAN, SPANISH]
    asian = summary.iloc[0]
    assert asian['need_65plus'] == 150 and close(asian['need_moe'], 10)
    assert close(asian['need_pct'], 75.0)
    assert close(asian['need_low'], 140) and close(asian['need_high'], 160)
    assert close(asian['share_of_all_need_pct'], 71.43)
    # sqrt(10^2 - 0.75^2 * 20^2) / 200 * 100 = sqrt(100 - 225) -> ratio
    # formula: sqrt(100 + 225) / 200 * 100 = 9.01
    assert close(asian['need_pct_moe'], 9.01)
    spanish = summary.iloc[1]
    assert spanish['need_65plus'] == 60 and close(spanish['need_moe'], 5)
    # sqrt(5^2 - 0.6^2 * 10^2) is negative under the root as well:
    # sqrt(25 + 36) / 100 * 100 = 7.81
    assert close(spanish['need_pct_moe'], 7.81)


def test_pairwise_tests():
    summary = analysis.group_need_summary(make_b16004_tidy())
    tests = analysis.pairwise_tests(summary, 'language', 'need_65plus',
                                    'need_moe')
    assert len(tests) == 1
    row = tests.iloc[0]
    assert row['group_a'] == ASIAN and row['group_b'] == SPANISH
    assert row['difference'] == 90
    # 90 / sqrt((10 / 1.645)^2 + (5 / 1.645)^2) = 13.24
    assert close(row['z'], 13.24) and row['significant_90']


def test_tract_totals():
    tidy = make_b16004_tidy()
    totals = analysis.tract_totals(tidy)
    assert len(totals) == 1
    row = totals.iloc[0]
    assert row['pop_65plus'] == 1000 and row['need_65plus'] == 210
    assert row['other_language_65plus'] == 300
    assert close(row['need_moe'], 11.18)
    assert close(row['need_pct_of_65plus'], 21.0)


def test_concentration():
    assert analysis.tracts_for_share([50, 30, 20], 0.5) == 1
    assert analysis.tracts_for_share([40, 30, 30], 0.5) == 2
    assert math.isnan(analysis.tracts_for_share([0, 0], 0.5))
    assert close(analysis.top_share([10] * 10, 0.1), 10.0)
    assert close(analysis.top_share([91] + [1] * 9, 0.1), 91.0)
    tract_need = pd.DataFrame({
        'GEOID': ['1', '2', '3', '4'] * 2,
        'language': [SPANISH] * 4 + [ASIAN] * 4,
        'need': [60, 20, 20, 0, 10, 10, 10, 10],
    })
    table = analysis.concentration(tract_need, 'need').set_index('language')
    assert table.loc[SPANISH, 'tracts_with_need'] == 3
    assert table.loc[SPANISH, 'tracts_holding_half'] == 1
    assert table.loc[ASIAN, 'tracts_holding_half'] == 2
    # combined tracts hold 70, 30, 30, 10 of 140
    assert table.loc[analysis.ALL_LANGUAGES, 'tracts_holding_half'] == 1
    assert close(table.loc[analysis.ALL_LANGUAGES, 'top_20pct_share'], 50.0)


def test_reliability():
    tract_need = pd.DataFrame({
        'language': [SPANISH] * 4,
        'need': [100, 50, 10, 0],
        'need_cv': [20.0, 30.0, 80.0, float('nan')],
    })
    row = analysis.reliability(tract_need, 'need').iloc[0]
    assert row['tract_estimates'] == 4 and row['zero_estimates'] == 1
    assert row['cv_over_30'] == 1 and row['cv_30_or_less'] == 2
    assert close(row['pct_of_estimates_reliable'], 50.0)
    assert close(row['pct_of_need_in_reliable'], 93.75)


def test_site_tables():
    sites = make_sites()
    pairs = analysis.site_language_pairs(sites)
    found = set(zip(pairs['site_id'], pairs['language']))
    assert found == {(0, SPANISH), (0, SLAVIC), (1, OTHER), (2, 'Unknown'),
                     (3, SPANISH)}
    counts = analysis.site_counts(pairs, 'language').set_index('language')
    assert counts.loc[SPANISH, 'n_sites'] == 2
    assert counts.loc[SPANISH, 'n_sites_stated'] == 1
    assert counts.loc[SPANISH, 'site_days_per_week'] == 4
    assert counts.loc[OTHER, 'n_sites_stated'] == 0
    assert 'Unknown' not in counts.index

    need = pd.DataFrame({'language': [SPANISH, 'Arabic'],
                         'need_5plus': [100, 50]})
    coverage = analysis.coverage_table(
        need, counts.reset_index(), 'language',
        'need_5plus').set_index('language')
    assert coverage.loc[SPANISH, 'need_per_site'] == 50
    assert coverage.loc[SPANISH, 'need_per_site_day'] == 25
    assert coverage.loc[SPANISH, 'status'] == 'stated'
    assert coverage.loc['Arabic', 'n_sites'] == 0
    assert coverage.loc['Arabic', 'status'] == 'no documented site'
    assert math.isnan(coverage.loc['Arabic', 'need_per_site'])
    assert close(coverage.loc['Arabic', 'need_share_pct'], 33.33)

    cities = analysis.sites_by_city(sites, pairs).set_index('language')
    assert cities.loc[analysis.ANY_SITE, 'sites'] == 4
    assert cities.loc[analysis.ANY_SITE, 'sites_in_seattle'] == 3
    assert cities.loc['Other languages', 'pct_sites_in_seattle'] == 0

    overview = analysis.site_overview(sites, pairs).set_index(
        'measure')['value']
    assert overview['Sites with no language information'] == 1
    assert overview['Distinct languages named'] == 4


def test_site_language_visibility():
    table = analysis.site_language_visibility(make_sites())
    table = table.set_index(table['site_language'].str.lower())
    assert table.loc['spanish', 'n_sites'].sum() == 2
    assert (table.loc['spanish', 'visibility'] == 'own category').all()
    assert table.loc['russian', 'visibility'] == 'named in a shared category'
    assert table.loc['somali', 'visibility'] == 'residual category'


def test_distances():
    # two 2 km x 2 km tracts; interior points at (1000, 1000), (9000, 1000)
    tracts = gpd.GeoDataFrame(
        {'GEOID': ['1', '2']},
        geometry=[box(0, 0, 2000, 2000), box(8000, 0, 10000, 2000)],
        crs=analysis.METRIC_CRS)
    sites = make_sites()
    pairs = analysis.site_language_pairs(sites)
    points = gpd.GeoDataFrame(
        sites, geometry=[Point(1000, 5000), Point(9000, 1000),
                         Point(1000, 1000), Point(4000, 5000)],
        crs=analysis.METRIC_CRS)
    distances = analysis.nearest_site_km(tracts, points, pairs)
    table = distances.set_index(['language', 'GEOID'])['nearest_km']
    assert close(table[(analysis.ANY_SITE, '1')], 0.0)
    assert close(table[(SPANISH, '1')], 4.0)       # site A, straight up
    assert close(table[(SPANISH, '2')], 6.40)      # site D: sqrt(25 + 16)
    assert close(table[('Other languages', '1')], 8.0)
    assert close(table[('Other languages', '2')], 0.0)

    need = pd.DataFrame({'GEOID': ['1', '2'], 'language': [SPANISH] * 2,
                         'need': [30, 10]})
    summary = analysis.distance_summary(need, distances, 'need').iloc[0]
    assert summary['need'] == 40
    assert close(summary['median_km'], 4.0)
    assert close(summary['mean_km'], 4.6)
    assert close(summary['pct_within_5km'], 75.0)
    assert close(summary['pct_within_10km'], 100.0)


def test_barrier_overlap():
    tract_need = pd.DataFrame({
        'GEOID': ['1', '2', '3', '4'],
        'need_65plus': [100, 50, 10, 0],
        'need_pct_of_65plus': [40.0, 20.0, 5.0, 0.0],
    })
    hearing = pd.DataFrame({
        'GEOID': ['1', '2', '3', '4'],
        'universe_65plus': [250, 250, 200, 100],
        'hearing_65plus': [60, 10, 30, 5],
        'hearing_moe': [9.0, 9.0, 9.0, 9.0],
        'hearing_pct': [24.0, 4.0, 15.0, 5.0],
    })
    overlap = analysis.barrier_overlap(tract_need, hearing)
    assert list(overlap['high_both']) == [True, False, False, False]
    values = analysis.overlap_summary(overlap).set_index('measure')['value']
    assert values['Tracts high in both'] == 1
    assert close(values['% of language need in tracts high in both'], 62.5)
    assert close(values['% of hearing difficulty in tracts high in both'],
                 57.14)
    # ranks: need 4, 3, 2, 1 and hearing 4, 2, 3, 1
    assert close(values['Spearman correlation of counts'], 0.8)


def test_geocode_sites():
    sites = pd.DataFrame({'site': ['A', 'B', 'C'],
                          'address': ['1 Main St', None, '9 Pine St'],
                          'city': ['Seattle', None, 'Renton'],
                          'zip': ['98101', None, '98057']})
    batch = geocode_sites.build_batch(sites)
    assert batch.splitlines() == ['0,1 Main St,Seattle,WA,98101',
                                  '2,9 Pine St,Renton,WA,98057']
    text = ('"2","9 Pine St, Renton, WA, 98057","No_Match"\n'
            '"0","1 Main St, Seattle, WA, 98101","Match","Exact",'
            '"1 MAIN ST, SEATTLE, WA, 98101","-122.33,47.60","123","L",'
            '"53","033","008100","1000"\n')
    results = geocode_sites.parse_results(text)
    assert list(results['id']) == [0, 2]
    assert list(results['match']) == [True, False]
    assert close(results['lon'].iloc[0], -122.33)
    assert close(results['lat'].iloc[0], 47.60)
    assert results['GEOID'].iloc[0] == '53033008100'
    assert pd.isna(results['lon'].iloc[1])
    assert pd.isna(results['GEOID'].iloc[1])


def main():
    test_difference_test()
    test_proportion_moe()
    test_weighted_median()
    test_county_overview()
    test_group_need_summary()
    test_pairwise_tests()
    test_tract_totals()
    test_concentration()
    test_reliability()
    test_site_tables()
    test_site_language_visibility()
    test_distances()
    test_barrier_overlap()
    test_geocode_sites()
    print('All analysis tests passed.')


if __name__ == '__main__':
    main()
