"""Rebuild Belluno from the original surveys and two disjoint masks."""
from add_sms import OUT, combined, read, clean, save, Transformer, s, export, TO_WEB
import csv, json, sqlite3, sys, hashlib
from pathlib import Path

root=Path(sys.argv[1])
src=root/'Piave/Copertura'
data=root/'Piave/Dati'
catalog=json.loads((OUT/'catalog.json').read_text(encoding='utf8'))
base=next(c for c in catalog['cases'] if c['id']=='belluno')
towns=combined([(g,r) for g,r in read(data/'Comuni_Belluno_1991.geojson')
                if r['COMUNE'].startswith(('Cortina','Livinallongo','Colle Santa Lucia'))])
province=combined(read(data/'Provincia_Belluno_1881.geojson'))
total=clean(province.union(towns))
old=clean(total.difference(towns))
assert abs(total.area-base['boundary_km2']*1e6)<1
empire=combined(read(root/'Historical Basemaps/Austro-Hungarian Empire 1910/Austro_Hungarian_Empire_Lands.shp'))
audit={}
def load(name,mask,clc=False):
    path=src/(name+'.gpkg')
    with sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True) as db:
        table,epsg=db.execute('SELECT table_name,srs_id FROM gpkg_geometry_columns').fetchone()
        assert table.lower()==name.lower()
        records=db.execute('SELECT geom,'+('Code_18' if clc else 'NULL')+' FROM "'+table+'"').fetchall()
    geo=[(s.from_wkb(b[8+[0,32,48,48,64][(b[3]>>1)&7]:]),str(c)) for b,c in records]
    if clc: assert set(c for g,c in geo)=={'311','312','313','324'}
    project=Transformer.from_crs(epsg,3035,always_xy=True).transform
    result={}
    for k in (['clc','strict'] if clc else ['sms']):
        g=clean(s.union_all(s.make_valid([g for g,c in geo if k!='strict' or c!='324'])))
        g=clean(s.transform(g,project,interleaved=False))
        result[k]=clean(g.intersection(mask))
        audit[name+'_'+k]=dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),epsg=epsg,
                              source_km2=g.area/1e6,retained_km2=result[k].area/1e6)
    return result

historical={k:combined(read(src/f)) for k,f in zip(['early','late'],base['sources'])}
sets={}
for key,mask,a,b in [('province',old,'BL_SMS_BL','BL_CLC18'),('towns',towns,'BL_SMS_3comuni','BL_CLC18_3comuni')]:
    sets[key]={**load(a,mask),**{k:clean(v.intersection(mask)) for k,v in historical.items()},**load(b,mask,True)}
sets['all']={k:clean(g.union(sets['towns'][k])) for k,g in sets['province'].items()}
note='Second Military Survey. Lombardy–Venetia: reported publication range 1820–1824. Some Belluno sheets bear 1826 or 1827 survey and drawing dates. The three Tyrolean municipalities were surveyed in 1816–1820, with 1816 and 1817 on some sheets (“aufgenommen und gezeichnet”). The discrepancy remains unresolved. The combined interval spans the reported dates.'
areas=[]
shares=[]
scopes={}
for scope,mask,title,date in [('all',total,'Belluno','1816–1827'),('province',old,'Belluno · historical province','1820–1827'),('towns',towns,'Belluno · three municipalities','1816–1820')]:
    layers=sets[scope]
    prefix='belluno-'+scope+'-'
    d=dict(name=title,boundary_km2=mask.area/1e6,bounds=s.transform(mask,TO_WEB,interleaved=False).bounds)
    labels=dict(sms=date,early=base['periods'][0],late=base['periods'][1],clc='2018',strict='2018')
    notes=dict(sms=note,early=base['early_note'],late=base['late_note'],clc='CORINE 2018 includes classes 311, 312, 313 and 324.',strict='CORINE 2018 includes classes 311, 312 and 313 only.')
    for k in ['sms','clc','strict']:
        d[k]=dict(label=labels[k],note=notes[k],comparisons={})
    inside={}
    def write(k,g):
        export(prefix+k,g,k.split('-')[-1],title)
        areas.append([title,k,g.area/1e4,g.area/1e6])
    for k,g in layers.items():
        print(scope,k,g.area/1e4,flush=True)
        if scope=='all':
            assert abs(g.area-sets['province'][k].area-sets['towns'][k].area)<1
        write(k,g)
        inside[k]=g.intersection(empire).area/1e6
        shares.append([title,k,labels[k],mask.area/1e4,mask.area/1e6,g.area/1e4,g.area/1e6,100*g.area/mask.area])
    for x,y in [('early','late'),('sms','early'),('sms','late')]+[(a,b) for a in ('sms','early','late') for b in ('clc','strict')]:
        print(scope,x,y,flush=True)
        a,b=layers[x],layers[y]
        stem=x+'-'+y+'-'
        files=dict(early=prefix+x,late=prefix+y)
        stats=dict(early=a.area/1e6,late=b.area/1e6,net=(b.area-a.area)/1e6,net_pct=(b.area-a.area)*100/a.area)
        for k,g in [('stable',a.intersection(b)),('gain',b.difference(a)),('loss',a.difference(b))]:
            g=clean(g)
            stats[k]=g.area/1e6
            files[k]=prefix+stem+k
            write(stem+k,g)
        assert abs(stats['stable']+stats['loss']-stats['early'])<1e-6 and abs(stats['net']-stats['gain']+stats['loss'])<1e-6
        areas.append([title,stem+'net',stats['net']*100,stats['net']])
        pair=dict(labels=[labels[x],labels[y]],files=files,stats=stats,date_note=notes[x]+' '+notes[y],
                  outside_boundary_km2=dict(early=0,late=0),inside_empire_km2=dict(early=inside[x],late=inside[y]),
                  coverage=dict(forest_inside_km2=dict(early=stats['early'],late=stats['late']),
                    percent=dict(early=a.area*100/mask.area,late=b.area*100/mask.area),
                    change_percentage_points=(b.area-a.area)*100/mask.area))
        if y in ('clc','strict'): d[y]['comparisons'][x+'-clc']=pair
        elif x=='sms': d['sms']['comparisons'][y]=pair
        else: d.update(pair)
    scopes[scope]=d
base.update(scopes.pop('all'))
base.update(scopes=scopes,source_audit=audit,overlap_assigned_to_towns_km2=province.intersection(towns).area/1e6,
            subtitle='Historical province and three Tyrolean municipalities')
for file,rows in [('areas.csv',areas),('forest-share.csv',shares)]:
    path=OUT/file
    with path.open(encoding='utf-8-sig',newline='') as f: keep=[r for r in csv.reader(f) if not r[0].startswith('Belluno')]
    with path.open('w',encoding='utf-8-sig',newline='') as f: csv.writer(f).writerows(keep+rows)
catalog['method']['boundary_clipping_by_case']={'belluno':True,'dolina':False,'haromszek':False,'szeben':False}
catalog['method'].pop('boundary_clipping',None)
save('catalog.json',catalog)
