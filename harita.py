"""Ölçüleri alan tablosundan gelen çevrimdışı tematik harita."""
from math import cos, radians
import json

RENK=['#e7efce','#afd4a6','#60a78c','#145749']
ETIKET={'YEN':(32.316,41.18),'ESK':(32.56,40.94),'MER':(32.625,41.16),
        'OVA':(32.938,41.052),'EFL':(32.99,41.44),'SAF':(32.736,41.325)}


def konum(x,y):
    return (310+(x-32.62)*655*cos(radians(41.2)),287-(y-41.19)*655)


def yol(coords):
    return 'M'+' '.join('%.2f,%.2f'%konum(*p) for p in coords)


def svg_harita(alanlar,kenarlar):
    s=['''<svg xmlns="http://www.w3.org/2000/svg" width="620" height="588" viewBox="0 0 620 588" aria-label="Karabük’te ekim yapılmayan tarım alanının payı" style="font-family:Arial,sans-serif">
    <rect width="620" height="588" rx="12" fill="#f6f7ef"/>
    <g fill="#153e35"><text x="29" y="40" font-size="15" font-weight="bold" letter-spacing="2">KARABÜK</text>
    <text x="29" y="61" font-size="13">Ekilmeyen alanın payı</text>
    <text x="572" y="38" font-size="14" font-weight="bold">K</text><path d="M577 45l-9 32 9-6 9 6Z"/></g>''']
    for f in alanlar:
        p=f['properties']
        path=' '.join(yol(r)+'Z' for r in f['geometry']['coordinates'])
        s.append(f"""<path class="ilce" role="button" tabindex="0" aria-label="{p['ilce']} %{p['oran']:.2f}" data-id="{p['kod']}" d="{path}" fill="{RENK[p['sinif']]}" stroke="#4e7764" stroke-width="1.4"><title>{p['ilce']}</title></path>""")
    for i,f in enumerate(kenarlar):
        d=' '.join(yol(r) for r in f['geometry']['coordinates'])
        show='inline' if f['properties']['fark_pp']>=40 else 'none'
        s.append(f'<path class="sinir" data-idx="{i}" pointer-events="none" d="{d}" display="{show}" fill="none" stroke="#e56921" stroke-linejoin="round" stroke-width="4.3"/>')
    for f in alanlar:
        p=f['properties']
        x,y=konum(*ETIKET[p['kod']])
        fill='#ffffff' if p['sinif']==3 else '#102f29'
        pct=("%.2f"%p['oran']).replace('.',',')
        s.append(f'''<g pointer-events="none" fill="{fill}" text-anchor="middle">
          <text x="{x}" y="{y-2}" font-size="15" font-weight="bold">{p['ilce']}</text>
          <text x="{x}" y="{y+17}" font-size="15">%{pct}</text></g>''')
    uzunluk=655*10/111.195
    s.append(f'<path d="M35 483v6h{uzunluk}v-6" stroke="#153e35" stroke-width="2" fill="none"/><text x="43" y="507" fill="#153e35" font-size="13">10 km</text>')
    for i,desc in enumerate(['%0 – &lt;20','%20 – &lt;40','%40 – &lt;60','%60 – 100']):
        x=25+144*i
        s.append(f'<rect x="{x}" y="549" width="22" height="14" fill="{RENK[i]}" stroke="#698573" rx="3"/><text x="{x+29}" y="561" fill="#173f36" font-size="14">{desc}</text>')
    return ''.join(s)+'</svg>'


def sayfa_yaz(root,polygons,edges):
    svg=svg_harita(polygons,edges)
    (root/'docs/karabuk.svg').write_text(svg,encoding='utf8')
    ilceler=[f['properties'] for f in polygons]
    komsular=[f['properties'] for f in edges]
    data=json.dumps({'places':ilceler,'pairs':komsular},ensure_ascii=False).replace('<',r'\u003c')
    src=root/'src'
    html=(src/'sayfa.html').read_text(encoding='utf8')
    for a,b in [('__MAP__',svg),('__DATA__',data),('__CSS__',(src/'stil.css').read_text(encoding='utf8')),('__JS__',(src/'uygulama.js').read_text(encoding='utf8'))]:
        html=html.replace(a,b)
    (root/'index.html').write_text(html,encoding='utf8')
