"""Shapes of the five empires (historical-basemaps by Andre Ourednik) -> g/m.pkl for sample.py. Run in the work folder."""
import json, os, pickle, urllib.request
from shapely.geometry import shape
from shapely.ops import unary_union
os.makedirs('g', exist_ok=True)
def load(y):
    f = 'g/w%s.json' % y
    if not os.path.exists(f): urllib.request.urlretrieve('https://raw.githubusercontent.com/aourednik/historical-basemaps/master/geojson/world_%s.geojson' % y, f)
    return [(x['properties'], shape(x['geometry']).buffer(0)) for x in json.load(open(f))['features'] if x['geometry']]
BR = {'Australia', 'Canada', 'New Zealand', 'Union of South Africa', 'Ceylon', 'Nigeria', 'Kenya', 'Uganda', 'Sudan', 'Ghana', 'Gambia, The', 'Sierra Leone', 'Botswana', 'Lesotho', 'Swaziland', 'Zambia', 'Zimbabwe', 'Malawi', 'Tanzania, United Republic of', 'Malaysia', 'Brunei', 'Papua New Guinea', 'Fiji', 'Samoa', 'Tonga', 'Jamaica', 'Barbados', 'Trinidad', 'Belize', 'Guyana', 'Grenada', 'Dominica', 'Saint Lucia', 'Saint Vincent and the Grenadines', 'Antigua and Barbuda', 'Saint Kitts and Nevis', 'Montserrat', 'Anguilla', 'Niue'}
Q = {'spain': ('1800', lambda p: p.get('SUBJECTO') == 'Spain'), 'qing': ('1800', lambda p: p.get('SUBJECTO') == 'Qing Empire'), 'russia': ('1900', lambda p: p.get('SUBJECTO') == 'Russian Empire'),
     'mongol': ('1279', lambda p: 'Mongol' in str(p.get('SUBJECTO')) + str(p.get('PARTOF')) or 'Khanate' in str(p.get('NAME')) or p.get('NAME') == 'Ilkhanate'), 'britain': ('1920', lambda p: str(p.get('SUBJECTO')).startswith('United Kingdom') or p.get('NAME') in BR)}
R = {k: unary_union([g for p, g in load(y) if f(p)]) for k, (y, f) in Q.items()}
pickle.dump((R, unary_union([g for _, g in load('1920')])), open('g/m.pkl', 'wb')); print({k: len(getattr(v, 'geoms', [v])) for k, v in R.items()})
