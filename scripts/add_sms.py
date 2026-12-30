import argparse, csv, gzip, hashlib, json, sqlite3
from pathlib import Path
from prepare_data import OUT, combined, read, clean, save, TO_WEB
from pyproj import Transformer
import shapely as s

def sms(path):
    project = Transformer.from_crs(32635,3035,always_xy=True).transform
    with sqlite3.connect(path.resolve().as_uri()+'?mode=ro', uri=True) as db:
        assert db.execute("SELECT srs_id FROM gpkg_geometry_columns WHERE table_name='parti_singole'").fetchone()==(32635,)
        parts = [s.from_wkb(b[8+[0,32,48,48,64][(b[3]>>1)&7]:]) for b, in db.execute('SELECT geom FROM parti_singole')]
    return clean(s.union_all(s.transform(s.make_valid(parts),project,interleaved=False)))

def export(name, geom, key, case='Dolina'):
    parts = list(s.get_parts(geom))
    for display in (True,False):
        features=[]
        for i,p in enumerate(parts,1):
            if display and p.area<25: continue
            q=s.transform(p.simplify(5) if display else p, TO_WEB, interleaved=False)
            if not q.is_valid: q=clean(q)
            props=dict(case=case,component=i,area_ha=p.area/1e4,area_km2=p.area/1e6)
            props['class']=key
            features.append('{"type":"Feature","properties":'+json.dumps(props)+',"geometry":'+s.to_geojson(q)+'}')
        data=('{"type":"FeatureCollection","features":['+','.join(features)+']}').encode()
        if display: (OUT/(name+'.geojson')).write_bytes(data)
        else: (OUT/(name+'.full.geojson.gz')).write_bytes(gzip.compress(data,compresslevel=6,mtime=0))

def update_csv(file, rows):
    path=OUT/file
    with path.open(encoding='utf-8-sig',newline='') as f:
        keep=[r for r in csv.reader(f) if r[:2] not in [x[:2] for x in rows]]
    with path.open('w',encoding='utf-8-sig',newline='') as f: csv.writer(f).writerows(keep+rows)

def main(root):
    base=root/'Perehinsko_case'
    src=base/'Copertura/Dolina_SMS_cover.gpkg'
    catalog=json.loads((OUT/'catalog.json').read_text(encoding='utf8'))
    d=next(x for x in catalog['cases'] if x['id']=='dolina')
    boundary=combined(read(base/'Dolyna_District.geojson'))
    empire=combined(read(root/'Historical Basemaps/Austro-Hungarian Empire 1910/Austro_Hungarian_Empire_Lands.shp'))
    a=sms(src)
    inside=a.intersection(boundary).area/1e6
    share=inside*100/d['boundary_km2']
    imperial=a.intersection(empire).area/1e6
    print(a.area/1e6,inside,share,imperial,flush=True)
    label='1861–1864'
    note='Second Military Survey (SMS) · Galicia, published 1861–1864.'
    d['sms']=dict(label=label,note=note,comparisons={},sha256=hashlib.sha256(src.read_bytes()).hexdigest(),layer='parti_singole')
    export('dolina-sms',a,'sms')
    rows=[['Dolina','sms',a.area/1e4,a.area/1e6]]
    for i,k in enumerate(['early','late']):
        b=combined(read(base/'Copertura'/d['sources'][i]))
        assert abs(b.area/1e6-d['stats'][k])<1e-5
        changes=dict(stable=clean(a.intersection(b)),gain=clean(b.difference(a)),loss=clean(a.difference(b)))
        stats=dict(early=a.area/1e6,late=b.area/1e6,**{j:g.area/1e6 for j,g in changes.items()})
        stats['net']=stats['late']-stats['early']
        stats['net_pct']=100*stats['net']/stats['early']
        assert abs(stats['net']-stats['gain']+stats['loss'])<1e-6
        assert abs(stats['early']-stats['stable']-stats['loss'])<1e-6
        print(k,stats,flush=True)
        files=dict(early='dolina-sms',late='dolina-'+k)
        for j,g in changes.items():
            name='sms-'+k+'-'+j
            files[j]='dolina-'+name
            export(files[j],g,j)
            rows.append(['Dolina',name,g.area/1e4,g.area/1e6])
        rows.append(['Dolina','sms-'+k+'-net',stats['net']*100,stats['net']])
        cov=d['coverage']
        d['sms']['comparisons'][k]=dict(labels=[label,d['labels'][i]],files=files,stats=stats,
            date_note=note+(' '+d['date_note'] if i else ''),
            outside_boundary_km2=dict(early=stats['early']-inside,late=d['outside_boundary_km2'][k]),
            inside_empire_km2=dict(early=imperial,late=d['inside_empire_km2'][k]),
            coverage=dict(forest_inside_km2=dict(early=inside,late=cov['forest_inside_km2'][k]),
              percent=dict(early=share,late=cov['percent'][k]),change_percentage_points=cov['percent'][k]-share))
    update_csv('areas.csv',rows)
    update_csv('forest-share.csv',[['Dolina','sms',label,d['boundary_km2']*100,d['boundary_km2'],inside*100,inside,share]])
    save('catalog.json',catalog)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('gis_root',type=Path)
    main(parser.parse_args().gis_root)
