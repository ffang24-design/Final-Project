"""
CSE 163 Final Project
Geocodes the Sound Generations site list.

Sends the street addresses in data/raw/sound_generations_sites.csv to the
U.S. Census Bureau batch geocoder (no API key needed) and saves the
longitude, latitude, and 2020 census tract of every matched address to
data/raw/sites_geocoded.csv. The saved file is committed so the rest of
the analysis can be rerun without network access; delete it to geocode
again.

Run from the repository root:  python src/geocode_sites.py
"""

import io
import os

import pandas as pd
import requests

import data_cleaning as dc

GEOCODER_URL = ('https://geocoding.geo.census.gov/geocoder/geographies/'
                'addressbatch')
GEOCODED_FILE = os.path.join(dc.RAW_DIR, 'sites_geocoded.csv')
RESULT_COLUMNS = ['id', 'input_address', 'match', 'match_type',
                  'matched_address', 'lon_lat', 'tiger_line', 'side',
                  'state', 'county', 'tract', 'block']


def build_batch(sites):
    """
    Takes the site list DataFrame and returns the text of a batch file for
    the Census geocoder: one line per site that has a street address, in
    the form id,street,city,state,zip with no header. The id is the row
    position of the site in the site list.
    """
    rows = sites[sites['address'].notna()
                 & (sites['address'].astype(str).str.strip() != '')]
    batch = pd.DataFrame({
        'id': rows.index,
        'street': rows['address'].astype(str).str.strip(),
        'city': rows['city'].fillna('').astype(str).str.strip(),
        'state': 'WA',
        'zip': rows['zip'].fillna('').astype(str).str.strip(),
    })
    return batch.to_csv(index=False, header=False)


def parse_results(text):
    """
    Takes the CSV text returned by the Census batch geocoder and returns a
    DataFrame with one row per submitted address: id, match (True/False),
    matched_address, lon, lat, and the 11-digit tract GEOID. Unmatched
    addresses have missing lon, lat, and GEOID.
    """
    results = pd.read_csv(io.StringIO(text), header=None,
                          names=RESULT_COLUMNS, dtype=str)
    matched = results['match'] == 'Match'
    lon_lat = results['lon_lat'].where(matched).str.split(',', expand=True)
    if lon_lat.shape[1] < 2:
        lon_lat = pd.DataFrame({0: [None] * len(results),
                                1: [None] * len(results)})
    geoid = (results['state'].str.zfill(2) + results['county'].str.zfill(3)
             + results['tract'].str.zfill(6)).where(matched)
    return pd.DataFrame({
        'id': results['id'].astype(int),
        'match': matched,
        'matched_address': results['matched_address'].where(matched),
        'lon': pd.to_numeric(lon_lat[0]),
        'lat': pd.to_numeric(lon_lat[1]),
        'GEOID': geoid,
    }).sort_values('id').reset_index(drop=True)


def geocode(sites):
    """
    Geocodes the sites with the Census batch geocoder and returns the site
    list columns site, address, city, zip joined to the geocoding result
    (match, matched_address, lon, lat, GEOID). Sites without an address
    are kept with match False.
    """
    files = {'addressFile': ('sites.csv', build_batch(sites), 'text/csv')}
    data = {'benchmark': 'Public_AR_Current',
            'vintage': 'Census2020_Current'}
    response = requests.post(GEOCODER_URL, files=files, data=data,
                             timeout=300)
    response.raise_for_status()
    results = parse_results(response.text).set_index('id')
    merged = sites[['site', 'address', 'city', 'zip']].join(results)
    merged['match'] = merged['match'].fillna(False).astype(bool)
    return merged


def main():
    if os.path.exists(GEOCODED_FILE):
        print(GEOCODED_FILE, 'already exists - skipped.')
        return
    sites = pd.read_csv(dc.SITE_FILE, dtype=str)
    geocoded = geocode(sites)
    geocoded.to_csv(GEOCODED_FILE, index=False)
    print('Matched', int(geocoded['match'].sum()), 'of', len(geocoded),
          'sites. Wrote', GEOCODED_FILE)
    print(geocoded.loc[~geocoded['match'], ['site', 'address']])


if __name__ == '__main__':
    main()
