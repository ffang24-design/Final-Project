"""
CSE 163 Final Project
Figures for the final report.

Reads the result tables written by analysis.py, the cleaned tables written
by data_cleaning.py, the geocoded sites, and the 2020 census tract
boundaries, and saves the report figures to results/figures/ (fig01 to
fig11). Maps are skipped with a message if the tract boundaries are not
available, and the barrier figure is skipped if the hearing table is not.

Run from the repository root (after analysis.py):
    python src/visualizations.py
"""

import os
import textwrap

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

import analysis
import data_cleaning as dc

FIGURE_DIR = os.path.join(dc.ROOT, 'results', 'figures')
GROUPS = ['Asian and Pacific Island languages',
          'Other Indo-European languages', 'Spanish', 'Other languages']
GROUP_COLORS = {
    'Asian and Pacific Island languages': '#1b9e77',
    'Other Indo-European languages': '#7570b3',
    'Spanish': '#d95f02',
    'Other languages': '#e7298a',
    analysis.ANY_SITE: '#555555',
    analysis.ALL_LANGUAGES: '#555555',
}
KIND_COLORS = {'own category': '#1b9e77',
               'named in a shared category': '#e6ab02',
               'residual category': '#d95f02'}
NO_LANGUAGE_COLOR = '#9e9e9e'
MULTIPLE_GROUPS = 'More than one language group'
MIN_POPULATION = 100    # tracts with fewer adults 65+ are greyed out on
#                         percentage maps because their rates are unstable


def read_table(name):
    """
    Returns results/tables/<name>.csv as a DataFrame with GEOID as text.
    """
    return pd.read_csv(os.path.join(analysis.TABLE_DIR, name + '.csv'),
                       dtype={'GEOID': str})


def wrap(labels, width=24):
    """
    Returns the labels as a list of strings wrapped to the given width.
    """
    return [textwrap.fill(str(label), width) for label in labels]


def save_figure(fig, filename):
    """
    Saves the figure to results/figures/<filename> and closes it.
    """
    fig.savefig(os.path.join(FIGURE_DIR, filename), dpi=200,
                bbox_inches='tight')
    plt.close(fig)
    print('Wrote', filename)


def barh_with_labels(ax, labels, values, colors, errors=None, fmt='{:,.0f}',
                     label_width=24):
    """
    Draws a horizontal bar chart on ax with the first row at the top, an
    optional error bar for each bar, and the value written at the end of
    each bar. Returns the bars.
    """
    values = np.asarray(values, dtype=float)
    positions = np.arange(len(values))
    bars = ax.barh(positions, values, color=colors, xerr=errors,
                   error_kw={'ecolor': '#333333', 'capsize': 3})
    ax.set_yticks(positions)
    ax.set_yticklabels(wrap(labels, label_width))
    ax.invert_yaxis()
    ends = values if errors is None else values + np.asarray(errors)
    limit = np.nanmax(ends) * 1.18
    ax.set_xlim(0, limit)
    for position, value, end in zip(positions, values, ends):
        ax.text(end + limit * 0.01, position, fmt.format(value),
                va='center', fontsize=9)
    ax.grid(axis='y', visible=False)
    return bars


def plot_need_by_group(summary):
    """
    Figure 1: adults 65+ who need English assistance by broad language
    group, as a count and as a percentage of the group's speakers, with
    90% margins of error.
    """
    colors = [GROUP_COLORS[name] for name in summary['language']]
    fig, axs = plt.subplots(1, 2, figsize=(13, 4.2))
    barh_with_labels(axs[0], summary['language'], summary['need_65plus'],
                     colors, summary['need_moe'])
    axs[0].set_title('Number needing English assistance')
    axs[0].set_xlabel('Adults 65+ (estimate, 90% margin of error)')
    barh_with_labels(axs[1], summary['language'], summary['need_pct'],
                     colors, summary['need_pct_moe'], fmt='{:.1f}%')
    axs[1].set_title('Percentage of the group needing assistance')
    axs[1].set_xlabel('% of adults 65+ who speak the language group')
    axs[1].set_yticklabels([])
    fig.suptitle('English Assistance Need Among King County Adults 65+ '
                 'by Language Group', fontsize=13)
    fig.tight_layout()
    save_figure(fig, 'fig01_need_by_group.png')


def plot_concentration(tract_need, totals):
    """
    Figure 2: concentration curves. For each language group, tracts are
    ordered from the largest need to the smallest and the cumulative
    share of need is plotted against the share of tracts.
    """
    fig, ax = plt.subplots(figsize=(7, 5.5))
    series = [(name, tract_need.loc[tract_need['language'] == name,
                                    'need_65plus']) for name in GROUPS]
    series.append((analysis.ALL_LANGUAGES, totals['need_65plus']))
    for name, values in series:
        ordered = np.sort(values.to_numpy(dtype=float))[::-1]
        share = np.concatenate([[0], np.cumsum(ordered) / ordered.sum()])
        tracts = np.linspace(0, 100, len(share))
        style = '--' if name == analysis.ALL_LANGUAGES else '-'
        ax.plot(tracts, share * 100, style, color=GROUP_COLORS[name],
                label=name, linewidth=2)
    ax.plot([0, 100], [0, 100], ':', color='#aaaaaa',
            label='Evenly spread')
    ax.set_xlabel('% of census tracts (largest need first)')
    ax.set_ylabel('Cumulative % of need')
    ax.set_title('How Concentrated Is Older-Adult Language Need?')
    ax.legend(fontsize=8, loc='lower right')
    save_figure(fig, 'fig02_concentration.png')


def draw_map(ax, tracts, column, vmax, title, cmap='OrRd', legend=False,
             label=None):
    """
    Draws a choropleth of the given column on ax with a colour scale from
    0 to vmax. Tracts with a missing value are drawn in light grey.
    """
    kwargs = {'legend': legend}
    if legend:
        kwargs['legend_kwds'] = {'label': label, 'shrink': 0.6}
    tracts.plot(column=column, cmap=cmap, vmin=0, vmax=vmax, ax=ax,
                edgecolor='white', linewidth=0.2,
                missing_kwds={'color': '#dddddd'}, **kwargs)
    ax.set_title(title)
    ax.set_axis_off()


def plot_group_maps(tracts, tract_need, column, title, label, filename,
                    mask=None):
    """
    Saves a 2x2 grid of tract maps of the given column, one per broad
    language group, drawn on one shared colour scale so the panels can be
    compared. If mask is given, tracts whose GEOID is in mask are greyed.
    """
    data = tract_need.copy()
    if mask is not None:
        data.loc[data['GEOID'].isin(mask), column] = np.nan
    vmax = data[column].quantile(0.995)
    fig, axs = plt.subplots(2, 2, figsize=(15, 13))
    for name, ax in zip(GROUPS, axs.flatten()):
        merged = tracts.merge(data[data['language'] == name], on='GEOID',
                              how='left')
        draw_map(ax, merged, column, vmax, name, legend=True, label=label)
    fig.suptitle(title, fontsize=15)
    fig.tight_layout()
    save_figure(fig, filename)


def plot_total_maps(tracts, totals):
    """
    Figure 4: all language groups together, as the number of adults 65+
    who need English assistance and as a percentage of all adults 65+ in
    the tract (tracts with few older adults are greyed).
    """
    data = totals.copy()
    small = data['pop_65plus'] < MIN_POPULATION
    data['pct_shown'] = data['need_pct_of_65plus'].mask(small)
    merged = tracts.merge(data, on='GEOID', how='left')
    fig, axs = plt.subplots(1, 2, figsize=(17, 8))
    draw_map(axs[0], merged, 'need_65plus',
             data['need_65plus'].quantile(0.995),
             'Number needing English assistance', legend=True,
             label='Adults 65+')
    draw_map(axs[1], merged, 'pct_shown', data['pct_shown'].quantile(0.995),
             'Percentage of all adults 65+ in the tract', cmap='PuBu',
             legend=True, label='% of adults 65+')
    fig.suptitle('Adults 65+ Who Need English Assistance, All Language '
                 'Groups, by Census Tract', fontsize=15)
    fig.tight_layout()
    save_figure(fig, 'fig04_need_total_maps.png')


def plot_coverage(coverage):
    """
    Figure 6: need (ages 5+) and documented sites for each detailed
    language category. Site bars are split into languages stated on a web
    page and languages inferred from the community named.
    """
    coverage = coverage.sort_values('need_5plus', ascending=False)
    colors = [GROUP_COLORS[name] for name in coverage['broad_group']]
    fig, axs = plt.subplots(1, 2, figsize=(13, 6.5))
    barh_with_labels(axs[0], coverage['language'], coverage['need_5plus'],
                     colors, coverage['need_moe'], label_width=26)
    axs[0].set_title('People needing English assistance (ages 5+)')
    axs[0].set_xlabel('Estimate, 90% margin of error')
    positions = np.arange(len(coverage))
    stated = coverage['n_sites_stated'].to_numpy()
    inferred = coverage['n_sites'].to_numpy() - stated
    axs[1].barh(positions, stated, color='#333333',
                label='Language stated on a web page')
    axs[1].barh(positions, inferred, left=stated, color='#bbbbbb',
                label='Language inferred from community')
    for position, count in zip(positions, coverage['n_sites']):
        text = str(count) if count > 0 else '0 documented'
        axs[1].text(count + 0.15, position, text, va='center', fontsize=9)
    axs[1].set_yticks(positions)
    axs[1].set_yticklabels([])
    axs[1].invert_yaxis()
    axs[1].set_xlim(0, coverage['n_sites'].max() + 2.5)
    axs[1].set_title('Sites documented for the language')
    axs[1].set_xlabel('Number of Community Dining sites')
    axs[1].legend(fontsize=8, loc='lower right')
    axs[1].grid(axis='y', visible=False)
    fig.suptitle('Language Need Compared With Documented Sound Generations '
                 'Community Dining Sites', fontsize=13)
    fig.tight_layout()
    save_figure(fig, 'fig06_coverage.png')


def plot_sites_map(tracts, totals, points, pairs):
    """
    Figure 7: the sites drawn over the number of adults 65+ who need
    English assistance in each tract, zoomed to the area that holds the
    sites. Sites are coloured by the broad group of their language; sites
    with no language information are grey.
    """
    merged = tracts.merge(totals, on='GEOID', how='left')
    fig, ax = plt.subplots(figsize=(11, 12))
    draw_map(ax, merged, 'need_65plus',
             totals['need_65plus'].quantile(0.995), '', cmap='Greys',
             legend=True, label='Adults 65+ needing English assistance')
    known = pairs.dropna(subset=['broad_group']).groupby('site_id')
    group_of = known['broad_group'].first().where(
        known['broad_group'].nunique() == 1, MULTIPLE_GROUPS)
    points = points.assign(group=points['site_id'].map(group_of))
    unknown = points[points['group'].isna()]
    unknown.plot(ax=ax, color=NO_LANGUAGE_COLOR, edgecolor='black',
                 markersize=45, marker='o',
                 label='No language information (' + str(len(unknown)) + ')')
    several = points[points['group'] == MULTIPLE_GROUPS]
    several.plot(ax=ax, color='#ffd92f', edgecolor='black', markersize=260,
                 marker='*', label=MULTIPLE_GROUPS + ' ('
                 + str(len(several)) + ')')
    for name in GROUPS:
        subset = points[points['group'] == name]
        subset.plot(ax=ax, color=GROUP_COLORS[name], edgecolor='black',
                    markersize=90, marker='^',
                    label=name + ' (' + str(len(subset)) + ')')
    west, south, east, north = points.total_bounds
    margin = 6000
    ax.set_xlim(west - margin, east + margin)
    ax.set_ylim(south - margin, north + margin)
    ax.legend(title='Sites by language group', fontsize=9,
              loc='upper right')
    ax.set_title('Sound Generations Community Dining Sites and '
                 'Older-Adult Language Need', fontsize=14)
    save_figure(fig, 'fig07_sites_map.png')


def plot_distance(distance):
    """
    Figure 8: the percentage of older-adult need that lives within 5 km
    and within 10 km of a site documenting a matching language, by broad
    group, with the need-weighted median distance written on each row.
    """
    order = GROUPS + [analysis.ANY_SITE]
    distance = distance.set_index('language').loc[order].reset_index()
    positions = np.arange(len(distance))
    fig, ax = plt.subplots(figsize=(9.5, 4.8))
    colors = [GROUP_COLORS[name] for name in distance['language']]
    ax.barh(positions, distance['pct_within_10km'], color=colors,
            alpha=0.35, label='Within 10 km')
    ax.barh(positions, distance['pct_within_5km'], color=colors,
            label='Within 5 km')
    for position, row in zip(positions, distance.itertuples()):
        ax.text(row.pct_within_10km + 1.5, position,
                'median ' + '{:.1f}'.format(row.median_km) + ' km',
                va='center', fontsize=9)
    labels = [name if name != analysis.ANY_SITE
              else 'Any site (all need, any language)'
              for name in distance['language']]
    ax.set_yticks(positions)
    ax.set_yticklabels(wrap(labels))
    ax.invert_yaxis()
    ax.set_xlim(0, 118)
    ax.set_xlabel('% of adults 65+ needing assistance who live within the '
                  'distance')
    ax.set_title('Distance From Older-Adult Language Need to the Nearest\n'
                 'Site Documenting a Matching Language')
    ax.legend(fontsize=8, loc='upper right')
    ax.grid(axis='y', visible=False)
    save_figure(fig, 'fig08_distance.png')


def plot_detailed(detailed):
    """
    Figure 9: the twelve detailed language categories (ages 5+) grouped
    and coloured by their broad group, as a need count and a
    within-language need percentage with 90% margins of error.
    """
    order = pd.Categorical(detailed['broad_group'], categories=GROUPS,
                           ordered=True)
    detailed = (detailed.assign(order=order)
                .sort_values(['order', 'need_5plus'],
                             ascending=[True, False]))
    colors = [GROUP_COLORS[name] for name in detailed['broad_group']]
    fig, axs = plt.subplots(1, 2, figsize=(13, 6.5))
    barh_with_labels(axs[0], detailed['language'], detailed['need_5plus'],
                     colors, detailed['need_moe'], label_width=26)
    axs[0].set_title('Number needing English assistance')
    axs[0].set_xlabel('People ages 5+ (estimate, 90% margin of error)')
    barh_with_labels(axs[1], detailed['language'], detailed['need_pct'],
                     colors, detailed['need_pct_moe'], fmt='{:.1f}%')
    axs[1].set_yticklabels([])
    axs[1].set_title('Percentage of speakers needing assistance')
    axs[1].set_xlabel('% of speakers ages 5+')
    handles = [plt.Rectangle((0, 0), 1, 1, color=GROUP_COLORS[name])
               for name in GROUPS]
    axs[0].legend(handles, GROUPS, title='Broad group (B16004)',
                  fontsize=8, loc='lower right')
    fig.suptitle('What the Four Broad Groups Hide: Detailed Language '
                 'Categories, All Ages 5+ (Not Only Older Adults)',
                 fontsize=13)
    fig.tight_layout()
    save_figure(fig, 'fig09_detailed_languages.png')


def plot_visibility(visibility):
    """
    Figure 10: the languages documented for sites, by number of sites,
    coloured by whether the census gives the language its own category,
    names it in a shared category, or folds it into a residual category.
    """
    visibility = visibility.sort_values('n_sites', ascending=False)
    colors = [KIND_COLORS[kind] for kind in visibility['visibility']]
    fig, ax = plt.subplots(figsize=(8.5, 6))
    barh_with_labels(ax, visibility['site_language'],
                     visibility['n_sites'], colors)
    handles = [plt.Rectangle((0, 0), 1, 1, color=color)
               for color in KIND_COLORS.values()]
    labels = ['Has its own census category',
              'Named in a shared census category',
              'Only inside a residual "other" category']
    ax.legend(handles, labels, fontsize=9, loc='lower right')
    ax.set_xlabel('Number of sites documenting the language')
    ax.set_title('Languages Documented at Sites and Their Visibility in\n'
                 'Census Table C16001')
    save_figure(fig, 'fig10_site_language_visibility.png')


def plot_barrier(tracts, overlap, points):
    """
    Figure 11: language need and hearing difficulty among adults 65+ by
    tract, and the tracts in the top quarter of both, with the sites.
    """
    merged = tracts.merge(overlap, on='GEOID', how='left')
    fig, axs = plt.subplots(1, 3, figsize=(21, 8))
    draw_map(axs[0], merged, 'need_65plus',
             overlap['need_65plus'].quantile(0.995),
             'Need English assistance', legend=True, label='Adults 65+')
    draw_map(axs[1], merged, 'hearing_65plus',
             overlap['hearing_65plus'].quantile(0.995),
             'Have a hearing difficulty', cmap='PuBu', legend=True,
             label='Adults 65+')
    merged.plot(ax=axs[2], color='#eeeeee', edgecolor='white',
                linewidth=0.2)
    both = merged[merged['high_both'].fillna(False).astype(bool)]
    both.plot(ax=axs[2], color='#6a3d9a', edgecolor='white', linewidth=0.2)
    points.plot(ax=axs[2], color='black', markersize=14)
    axs[2].set_title('Top quarter of both (' + str(len(both))
                     + ' tracts), with sites')
    axs[2].set_axis_off()
    fig.suptitle('Where Language Need and Hearing Difficulty Overlap '
                 'Among Adults 65+', fontsize=15)
    fig.tight_layout()
    save_figure(fig, 'fig11_barrier_overlap.png')


def make_charts():
    """
    Saves the figures that do not need the tract boundaries.
    """
    summary = read_table('rq1_group_need')
    tract_need = analysis.read_clean('b16004_tract_need65')
    totals = read_table('rq1_tract_totals')
    plot_need_by_group(summary)
    plot_concentration(tract_need, totals)
    plot_coverage(read_table('rq2_coverage_detailed'))
    plot_detailed(read_table('rq3_detailed_languages'))
    plot_visibility(read_table('rq3_site_language_visibility'))
    distance_path = os.path.join(analysis.TABLE_DIR,
                                 'rq2_distance_summary.csv')
    if os.path.exists(distance_path):
        plot_distance(pd.read_csv(distance_path))


def make_maps():
    """
    Saves the figures that need the tract boundaries.
    """
    tracts = analysis.load_tracts(analysis.TRACT_SHAPEFILE)
    tracts = tracts[tracts['ALAND'] > 0]
    tract_need = analysis.read_clean('b16004_tract_need65')
    totals = read_table('rq1_tract_totals')
    plot_group_maps(
        tracts, tract_need, 'need_65plus',
        'Adults 65+ Who Need English Assistance by Language Group '
        '(shared colour scale)', 'Adults 65+',
        'fig03_need_maps_count.png')
    plot_total_maps(tracts, totals)
    population = totals.set_index('GEOID')['pop_65plus']
    share = tract_need.assign(pct_of_65plus=dc.percent(
        tract_need['need_65plus'],
        tract_need['GEOID'].map(population)))
    small = set(totals.loc[totals['pop_65plus'] < MIN_POPULATION, 'GEOID'])
    plot_group_maps(
        tracts, share, 'pct_of_65plus',
        'Adults 65+ Who Need English Assistance as a Percentage of All '
        'Adults 65+ in the Tract (shared colour scale)',
        '% of adults 65+', 'fig05_need_maps_pct.png', mask=small)
    if os.path.exists(analysis.GEOCODED_FILE):
        sites = analysis.load_sites(dc.SITE_FILE)
        geocoded = pd.read_csv(analysis.GEOCODED_FILE,
                               dtype={'GEOID': str})
        points = analysis.site_points(sites, geocoded)
        pairs = analysis.site_language_pairs(sites)
        plot_sites_map(tracts, totals, points, pairs)
        overlap_path = os.path.join(analysis.TABLE_DIR,
                                    'barrier_tract_overlap.csv')
        if os.path.exists(overlap_path):
            plot_barrier(tracts, read_table('barrier_tract_overlap'),
                         points)


def main():
    sns.set_theme(style='whitegrid')
    os.makedirs(FIGURE_DIR, exist_ok=True)
    make_charts()
    if os.path.exists(analysis.TRACT_SHAPEFILE):
        make_maps()
    else:
        print('Shapefile not found at', analysis.TRACT_SHAPEFILE,
              '- maps skipped (see README).')


if __name__ == '__main__':
    main()
