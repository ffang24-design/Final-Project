"""
CSE 163 Final Project
Visualizations of English assistance needs in King County, WA.

Reads the tidy tables written by data_cleaning.py and the 2020 TIGER/Line
census tract boundaries, and saves six figures to results/figures/:
bar charts of older-adult (65+) need by broad language group (B16004),
bar charts of need by detailed language for ages 5+ (C16001), and tract
maps of both.

Run from the repository root (after data_cleaning.py):
    python src/visualizations.py
"""

import os

import geopandas as gpd
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

import data_cleaning as dc

FIGURE_DIR = os.path.join(dc.ROOT, 'results', 'figures')
TRACT_SHAPEFILE = os.path.join(dc.RAW_DIR, 'tl_2020_53_tract',
                               'tl_2020_53_tract.shp')
BROAD_LANGUAGES = [
    'Spanish',
    'Other Indo-European languages',
    'Asian and Pacific Island languages',
    'Other languages',
]


def read_clean(name):
    """
    Returns the cleaned table data/clean/<name>.csv as a DataFrame with
    GEOID stored as a string.
    """
    df = pd.read_csv(os.path.join(dc.CLEAN_DIR, name + '.csv'))
    df['GEOID'] = df['GEOID'].astype(str)
    return df


def load_tracts(shapefile):
    """
    Returns a GeoDataFrame of the 2020 census tracts in King County read
    from the given Washington tract shapefile.
    """
    tracts = gpd.read_file(shapefile)
    tracts['GEOID'] = tracts['GEOID'].astype(str)
    return tracts[tracts['GEOID'].str.startswith(dc.STATE + dc.COUNTY)]


def save_figure(filename):
    """
    Saves the current matplotlib figure to results/figures/<filename> and
    closes it.
    """
    plt.tight_layout()
    plt.savefig(os.path.join(FIGURE_DIR, filename))
    plt.close()


def plot_bar(data, column, color, title, xlabel, ylabel, rotation,
             filename):
    """
    Saves a bar chart of the given column for each language in data,
    sorted from largest to smallest, to results/figures/<filename>.
    """
    data = data.sort_values(column, ascending=False)
    sns.catplot(x='language', y=column, kind='bar', color=color, data=data)
    plt.title(title)
    plt.xlabel(xlabel)
    plt.ylabel(ylabel)
    plt.xticks(rotation=rotation, ha='right')
    save_figure(filename)


def plot_maps(tracts, tract_need, column, languages, title, filename):
    """
    Merges tract_need with the tract polygons on GEOID and saves a 2x2
    grid of choropleth maps of the given column, one map for each of the
    (up to four) given languages, to results/figures/<filename>.
    """
    map_data = tracts.merge(tract_need, on='GEOID', how='inner')
    fig, axs = plt.subplots(nrows=2, ncols=2, figsize=(16, 12))
    for language, ax in zip(languages, axs.flatten()):
        language_data = map_data[map_data['language'] == language]
        language_data.plot(column=column, cmap='OrRd', legend=True, ax=ax,
                           edgecolor='white')
        ax.set_title(language)
        ax.set_axis_off()
    plt.suptitle(title)
    save_figure(filename)


def top_languages(county_need, column, n):
    """
    Returns the n languages with the largest total of the given column
    in county_need, from largest to smallest.
    """
    totals = county_need.groupby('language')[column].sum()
    return list(totals.sort_values(ascending=False).head(n).index)


def main():
    sns.set_theme()
    os.makedirs(FIGURE_DIR, exist_ok=True)
    b16004_county = read_clean('b16004_county_need65')
    b16004_tract = read_clean('b16004_tract_need65')
    c16001_county = read_clean('c16001_county_need')
    c16001_tract = read_clean('c16001_tract_need')

    plot_bar(b16004_county, 'need_65plus', 'blue',
             'Older Adults By Language that Need English Assistance',
             'Language Group', 'Number of Older Adults', 45,
             'plot1_older_adult_need_count.png')
    plot_bar(b16004_county, 'need_pct', 'orange',
             'Percentage of Older Adults That Need English Assistance',
             'Language Group', 'Percentage That Need Assistance', 45,
             'plot2_older_adult_need_percentage.png')
    plot_bar(c16001_county, 'need_pct', 'purple',
             'Percentage That Need English Assistance by Detailed Language',
             'Detailed Language Group',
             'Percentage Needing Assistance (%)', 65,
             'plot4_detailed_language_percentage.png')
    plot_bar(c16001_county, 'need_5plus', 'teal',
             'Amount That Need English Assistance by Detailed Language',
             'Detailed Language Group',
             'Estimated Amount That Need Assistance', 65,
             'plot5_detailed_language_count.png')

    if not os.path.exists(TRACT_SHAPEFILE):
        print('Shapefile not found at', TRACT_SHAPEFILE,
              '- maps skipped (see README).')
        return
    tracts = load_tracts(TRACT_SHAPEFILE)
    plot_maps(tracts, b16004_tract, 'need_65plus', BROAD_LANGUAGES,
              'Geographic Distribution of Older Adults That Need '
              'English Assistance',
              'plot3_geographic_language_needs.png')
    plot_maps(tracts, c16001_tract, 'need_5plus',
              top_languages(c16001_county, 'need_5plus', 4),
              'Geographic Distribution of Detailed Language Assistance '
              'Needs',
              'plot6_detailed_language_maps.png')


if __name__ == '__main__':
    main()
