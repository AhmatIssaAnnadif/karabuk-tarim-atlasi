"""Karabük tarım alanları | Python 3.10+ | Standart kütüphane."""
import csv
import json
import sqlite3
from collections import defaultdict
from pathlib import Path
from harita import sayfa_yaz

ROOT = Path(__file__).resolve().parent
DATA, OUT = ROOT / 'data', ROOT / 'outputs'


def oku(ad):
    with (DATA / ad).open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))


def hazirla(rows, kalemler):
    """Tarımsal alt toplamları ve kodları iki ayrı CSV üzerinden denetle."""
    detay = {k['kod']: k for k in kalemler}
    if len(detay) != len(kalemler):
        raise ValueError('Tekrarlı detay kodu')
    tablo = {}
    for row in rows:
        kod = row['kod']
        if kod in tablo or kod not in detay:
            raise ValueError('Tekrarlı veya eksik ilçe kodu')
        deger = {k:int(v) for k,v in row.items() if k.endswith('_da')}
        t,e,n,u = (deger[k] for k in ('toplam_da','ekim_da','nadas_da','ekilmeyen_da'))
        alt = {k:int(v) for k,v in detay[kod].items() if k!='kod'}
        if t<=0 or min(e,n,u,*alt.values())<0 or t!=e+u:
            raise ValueError('Alan toplamı hatalı: '+kod)
        if n!=alt['nadas'] or sum(alt.values())!=e:
            raise ValueError('Nadas veya ekim alt toplamı hatalı: '+kod)
        tablo[kod] = dict(kod=kod,ilce=row['ilce'],**deger,oran=100*u/t,
                          nadas_pct=100*n/t, sinif=sum(100*u/t>=s for s in (20,40,60)))
    if set(tablo)!=set(detay):
        raise ValueError('İlçe listeleri farklı')
    return tablo


def yaylari_ac(top):
    """TopoJSON'da yaylar farklarla kodlanır. Dönüşümden sonra sıra boylam, enlem."""
    sx,sy=top['transform']['scale']
    tx,ty=top['transform']['translate']
    yaylar=[]
    for yay in top['arcs']:
        x=y=0
        noktalar=[]
        for dx,dy in yay:
            x+=dx
            y+=dy
            noktalar.append([round(tx+x*sx,8),round(ty+y*sy,8)])
        yaylar.append(noktalar)
    return yaylar


def ozellik(attr,tip,coords):
    return dict(type='Feature',properties=attr,geometry=dict(type=tip,coordinates=coords))


def katmanlar(top,tablo):
    """Ortak yay varsa komşuluk kur. Sadece köşede buluşmak yeterli değildir."""
    yaylar=yaylari_ac(top)
    kodlar={r['ilce']:k for k,r in tablo.items()}
    sahip=defaultdict(set)
    yuzey, kullanilan=[], set()
    for g in top['objects']['ilce']['geometries']:
        ad=g['properties']['ilce_adi'].removeprefix('Karabük ')
        kod=kodlar[ad]
        if kod in kullanilan or g['type']!='Polygon':
            raise ValueError('Bu veri sürümünde ilçe başına bir poligon beklenir.')
        kullanilan.add(kod)
        halkalar=[]
        for ring in g['arcs']:
            coords=[]
            for ref in ring:
                # TopoJSON'da -1 sıfırıncı yayın ters yönünü gösterir.
                ix=ref if ref>=0 else ~ref
                yay=yaylar[ix] if ref>=0 else yaylar[ix][::-1]
                if coords and coords[-1]!=yay[0]:
                    raise ValueError('Yaylar birleşmiyor')
                coords.extend(yay[1:] if coords else yay)
                sahip[ix].add(kod)
            if coords[0]!=coords[-1] or len(coords)<4:
                raise ValueError('Geçersiz halka')
            # GeoJSON dış halka saat yönünün tersine olmalı.
            alan=sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(coords,coords[1:]))
            if (alan<0) == (len(halkalar)==0):
                coords.reverse()
            halkalar.append(coords)
        yuzey.append(ozellik(tablo[kod],'Polygon',halkalar))
    if kullanilan!=set(tablo):
        raise ValueError('Eşleştirilemeyen ilçe')
    kenarlar=defaultdict(list)
    for ix,kod in sahip.items():
        if len(kod)>2:
            raise ValueError('İkiden çok ilçeye ait yay')
        if len(kod)==2:
            kenarlar[tuple(sorted(kod))].append(yaylar[ix])
    cizgi=[]
    for (a,b),segments in kenarlar.items():
        p,q=tablo[a],tablo[b]
        attr=dict(a=a,b=b,ilce_a=p['ilce'],ilce_b=q['ilce'],fark_pp=abs(p['oran']-q['oran']))
        cizgi.append(ozellik(attr,'MultiLineString',segments))
    cizgi.sort(key=lambda f:-f['properties']['fark_pp'])
    return yuzey,cizgi


def veritabani(tablo,cift):
    conn=sqlite3.connect(OUT/'tarim.sqlite')
    with conn:
        conn.executescript("""
        PRAGMA foreign_keys=ON;
        DROP TABLE IF EXISTS komsu;
        DROP TABLE IF EXISTS tarim;
        DROP TABLE IF EXISTS ilce;
        CREATE TABLE ilce(kod TEXT NOT NULL PRIMARY KEY, ad TEXT UNIQUE NOT NULL);
        CREATE TABLE tarim(kod TEXT NOT NULL PRIMARY KEY REFERENCES ilce(kod),
          toplam_da INTEGER NOT NULL, ekim_da INTEGER NOT NULL, nadas_da INTEGER NOT NULL,
          ekilmeyen_da INTEGER NOT NULL, oran REAL NOT NULL CHECK(oran BETWEEN 0 AND 100),
          CHECK(toplam_da=ekim_da+ekilmeyen_da AND nadas_da BETWEEN 0 AND ekim_da));
        CREATE TABLE komsu(a TEXT NOT NULL REFERENCES ilce(kod), b TEXT NOT NULL REFERENCES ilce(kod),
          fark_pp REAL NOT NULL, PRIMARY KEY(a,b), CHECK(a<b));
        """)
        conn.executemany('INSERT INTO ilce VALUES(:kod,:ilce)',tablo.values())
        conn.executemany('INSERT INTO tarim VALUES(:kod,:toplam_da,:ekim_da,:nadas_da,:ekilmeyen_da,:oran)',tablo.values())
        conn.executemany('INSERT INTO komsu VALUES(:a,:b,:fark_pp)',cift)
    conn.close()


def main():
    OUT.mkdir(exist_ok=True)
    tablo=hazirla(oku('tarim.csv'),oku('kalemler.csv'))
    top=json.loads((DATA/'78.topo.json').read_text(encoding='utf-8'))
    polygons,edges=katmanlar(top,tablo)
    for name,features in [('ilceler',polygons),('ortak_sinirlar',edges)]:
        obj={'type':'FeatureCollection','features':features}
        (OUT/(name+'.geojson')).write_text(json.dumps(obj,ensure_ascii=False),encoding='utf8')
        with (OUT/(name+'.csv')).open('w',newline='',encoding='utf-8-sig') as f:
            w=csv.DictWriter(f,fieldnames=features[0]['properties'].keys(),lineterminator='\n')
            w.writeheader()
            w.writerows(item['properties'] for item in features)
    veritabani(tablo,[f['properties'] for f in edges])
    sayfa_yaz(ROOT,polygons,edges)
    print(len(polygons),'ilçe /',len(edges),'ortak sınır')
    print('En büyük fark',edges[0]['properties'])


if __name__=='__main__':
    main()
