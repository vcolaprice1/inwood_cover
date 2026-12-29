import argparse, hashlib, json, sqlite3
from pathlib import Path
from add_sms import OUT, combined, read, clean, save, Transformer, s, sms, export, update_csv

def main(root, strict=False):
    key='strict' if strict else 'clc'
    base=root/'Perehinsko_case'
    src=base/'Copertura/Dolina_CLC18.gpkg'
    catalog=json.loads((OUT/'catalog.json').read_text(encoding='utf8'))
    d=next(x for x in catalog['cases'] if x['id']=='dolina')
    boundary=combined(read(base/'Dolyna_District.geojson'))
    empire=combined(read(root/'Historical Basemaps/Austro-Hungarian Empire 1910/Austro_Hungarian_Empire_Lands.shp'))
    project=Transformer.from_crs(32635,3035,always_xy=True).transform
    with sqlite3.connect(src.resolve().as_uri()+'?mode=ro', uri=True) as db:
        assert db.execute("SELECT srs_id FROM gpkg_geometry_columns WHERE table_name='ritagliato_da_maschera'").fetchone()==(32635,)
        records=db.execute('SELECT CODE_18,geom FROM ritagliato_da_maschera').fetchall()
    codes=sorted(set(code for code,_ in records))
    assert codes==[311,312,313,324]
    if strict:
        codes.remove(324)
        records=[r for r in records if r[0] in codes]
    parts=[s.from_wkb(b[8+[0,32,48,48,64][(b[3]>>1)&7]:]) for _,b in records]
    # Dissolve shared boundaries before reprojection.
    union=clean(s.union_all(s.make_valid(parts)))
    b=clean(s.transform(union,project,interleaved=False))
    total=b.area/1e6
    inside=b.intersection(boundary).area/1e6
    share=inside*100/d['boundary_km2']
    imperial=b.intersection(empire).area/1e6
    print(len(parts),total,inside,share,imperial,flush=True)
    label='CLC 2018'
    note='CORINE Land Cover 2018. The project groups classes 311, 312, 313 and 324 as forest, including transitional woodland and shrub. Differences from historical maps may partly reflect classification and scale.'
    if strict:
        note='CORINE Land Cover 2018. Only classes 311, 312 and 313 are included. Transitional woodland and shrub (324) are excluded.'
    d[key]=dict(label=label,note=note,comparisons={},codes=codes,layer='ritagliato_da_maschera')
    export('dolina-'+key,b,key)
    rows=[['Dolina',key,total*100,total]]
    sms_path=base/'Copertura/Dolina_SMS_cover.gpkg'
    assert hashlib.sha256(sms_path.read_bytes()).hexdigest()==d['sms']['sha256']
    for i,k in enumerate(['sms','early','late']):
        ref=d['sms']['comparisons']['early'] if not i else d
        period='late' if i==2 else 'early'
        a=sms(sms_path) if not i else combined(read(base/'Copertura'/d['sources'][i-1]))
        assert abs(a.area/1e6-ref['stats'][period])<1e-5
        changes=dict(stable=clean(a.intersection(b)),gain=clean(b.difference(a)),loss=clean(a.difference(b)))
        stats=dict(early=a.area/1e6,late=total,**{j:g.area/1e6 for j,g in changes.items()})
        stats['net']=total-stats['early']
        stats['net_pct']=100*stats['net']/stats['early']
        assert abs(stats['net']-stats['gain']+stats['loss'])<1e-6
        assert abs(stats['early']-stats['stable']-stats['loss'])<1e-6
        print(k,stats,flush=True)
        files=dict(early='dolina-'+k,late='dolina-'+key)
        for j,g in changes.items():
            name=k+'-'+key+'-'+j
            files[j]='dolina-'+name
            export(files[j],g,j)
            rows.append(['Dolina',name,g.area/1e4,g.area/1e6])
        rows.append(['Dolina',k+'-'+key+'-net',stats['net']*100,stats['net']])
        cov=ref['coverage']
        d[key]['comparisons'][k+'-clc']=dict(labels=[ref['labels'][1 if period=='late' else 0],label],files=files,stats=stats,
            date_note=[d['sms']['note'],d['early_note'],d['late_note']][i]+' '+note,
            outside_boundary_km2=dict(early=ref['outside_boundary_km2'][period],late=total-inside),
            inside_empire_km2=dict(early=ref['inside_empire_km2'][period],late=imperial),
            coverage=dict(forest_inside_km2=dict(early=cov['forest_inside_km2'][period],late=inside),
              percent=dict(early=cov['percent'][period],late=share),change_percentage_points=share-cov['percent'][period]))
    update_csv('areas.csv',rows)
    update_csv('forest-share.csv',[['Dolina',key,label,d['boundary_km2']*100,d['boundary_km2'],inside*100,inside,share]])
    save('catalog.json',catalog)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('gis_root',type=Path)
    root=parser.parse_args().gis_root
    main(root)
    main(root,strict=True)

