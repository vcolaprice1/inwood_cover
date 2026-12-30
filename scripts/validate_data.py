"""Check numerical identities, analytical geometry validity, exports and display bounds."""
import csv,gzip,json,pathlib,sys
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'.gis-deps'))
from shapely.geometry import shape
DATA=ROOT/'dist/data';cat=json.loads((DATA/'catalog.json').read_text(encoding='utf-8'))
assert len(cat['cases'])==4
cases=cat['cases'][:]
for parent in cat['cases']:
    scopes=parent.get('scopes',{})
    if not scopes: continue
    cases.extend([{**parent,**part} for part in scopes.values()])
    assert abs(sum(part['boundary_km2'] for part in scopes.values())-parent['boundary_km2'])<1e-6
    def pairs(d):
        yield d
        for group in ('sms','clc','strict'):
            yield from d[group]['comparisons'].values()
    for total,a,b in zip(pairs(parent),*(pairs(part) for part in scopes.values()),strict=True):
        for k in ('early','late','stable','gain','loss','net'):
            assert abs(a['stats'][k]+b['stats'][k]-total['stats'][k])<1e-6
checked={}
for c in cases + [{**case, **pair} for case in cases for group in ('sms','clc','strict') for pair in case.get(group,{}).get('comparisons',{}).values()]:
    assert -180<c['bounds'][0]<c['bounds'][2]<180
    assert -90<c['bounds'][1]<c['bounds'][3]<90
    assert c['available']
    for period in ['early','late']:
        inside=c['stats'][period]-c['outside_boundary_km2'][period]
        percent=100*inside/c['boundary_km2']
        assert 0<=percent<=100
        assert abs(c['coverage']['percent'][period]-percent)<1e-8
    s=c['stats']
    for lhs,rhs in [(s['early'],s['stable']+s['loss']),(s['late'],s['stable']+s['gain']),(s['net'],s['gain']-s['loss'])]: assert abs(lhs-rhs)<1e-6
    for k in ['early','late','stable','gain','loss']:
        stem=c.get('files',{}).get(k,c['id']+'-'+k)
        if stem in checked:
            assert abs(checked[stem]-s[k])<1e-6
            continue
        checked[stem]=s[k]
        with gzip.open(DATA/f'{stem}.full.geojson.gz','rt',encoding='utf-8') as f: full=json.load(f)
        assert abs(sum(f['properties']['area_km2'] for f in full['features'])-s[k])<1e-6
        assert all(shape(f['geometry']).is_valid for f in full['features'])
        display=json.loads((DATA/f'{stem}.geojson').read_text(encoding='utf-8'))
        assert all(f['properties']['area_ha']>=.0025 for f in display['features'])
        assert len(display['features'])<=len(full['features'])
    print(c['id'],': analytical exports and area identities OK')
assert len(json.loads((DATA/'municipalities.geojson').read_text(encoding='utf-8'))['features'])==3
assert all((ROOT/'dist'/p).exists() for p in ['index.html','style.css','app.js','vendor/leaflet.js','vendor/leaflet.css','data/natural.geojson'])
with (DATA/'forest-share.csv').open(encoding='utf-8-sig',newline='') as f:
    rows=list(csv.DictReader(f))
expected=sum(2+int('sms' in c)+int('clc' in c)+int('strict' in c) for c in cases)
assert len(rows)==expected
assert len({(r['case'],r['period']) for r in rows})==expected
print('All checks passed, including all study-area forest shares.')
