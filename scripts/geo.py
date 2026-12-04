"""Genera páginas fijas de cada propiedad, sitemap.xml y llms.txt desde la planilla de María.

Google y las IA (ChatGPT, Claude, Perplexity...) no ejecutan el JavaScript de la web, así que
no ven las propiedades. Este script las escribe como HTML simple. Lo corre GitHub Actions
(.github/workflows/geo.yml) cada 6 horas; también se puede correr a mano: python scripts/geo.py
"""
import csv, html, io, json, os, re, sys, unicodedata, urllib.parse, urllib.request
from datetime import date

SITE = 'https://mariamarquez.com.uy'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def sheet_id():
    # Lee el SHEET_ID de index.html, así hay un solo lugar donde cambiarlo.
    m = re.search(r"const SHEET_ID = '([\w-]+)'", open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read())
    if not m:
        sys.exit('No encontré SHEET_ID en index.html')
    return m.group(1)


def norm(s):  # igual que norm() de la web
    s = unicodedata.normalize('NFD', str(s or ''))
    return ''.join(c for c in s if not unicodedata.category(c).startswith('M')).lower().strip()


def key(s):
    return re.sub(r'[^a-z0-9]', '', norm(s))


def load(sid, tab):
    url = f'https://docs.google.com/spreadsheets/d/{sid}/gviz/tq?tqx=out:csv&headers=1&sheet={urllib.parse.quote(tab)}'
    rows = list(csv.reader(io.StringIO(urllib.request.urlopen(url, timeout=60).read().decode('utf-8'))))
    h = [key(x) for x in (rows[0] if rows else [])]
    return [{k: (r[i] if i < len(r) else '').strip() for i, k in enumerate(h)} for r in rows[1:] if any(v.strip() for v in r)]


def slugs(props):  # igual que slugs() de la web: el link tiene que coincidir
    seen = {}
    for p in props:
        s = re.sub(r'^-|-$', '', re.sub(r'[^a-z0-9]+', '-', norm(p['titulo']))) or 'propiedad'
        seen[s] = seen.get(s, 0) + 1
        p['slug'] = f'{s}-{seen[s]}' if seen[s] > 1 else s


def foto(u):  # link de Google Drive -> imagen directa, igual que la web
    m = re.search(r'/d/([\w-]{20,})|[?&]id=([\w-]{20,})', u)
    return f'https://lh3.googleusercontent.com/d/{m.group(1) or m.group(2)}=w1200' if m else u


def fotos(p):
    return [foto(u) for u in re.split(r'[\s,]+', p.get('fotos') or p.get('foto') or '')
            if re.match(r'https?://', u) or re.search(r'\.(jpe?g|png|webp)$', u, re.I)]


def precio(p):
    """(moneda, número) para los datos estructurados; None si no se puede saber la moneda."""
    t = p.get('precio', '')
    cur = 'USD' if re.search(r'USD|U\$S|US\$', t, re.I) else 'UYU' if re.search(r'UYU|\$U|\$', t) else None
    n = re.sub(r'[^\d]', '', t.split(',')[0])
    return (cur, int(n)) if cur and n else None


def write(rel, text):
    with open(os.path.join(ROOT, rel), 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)


e = lambda s: html.escape(str(s or ''), quote=True)
one_line = lambda s: re.sub(r'\s+', ' ', str(s or '')).strip()


def resumen(p):
    partes = [p.get('tipo'), 'en ' + p['barrio'] if p.get('barrio') else '', 'para ' + p['operacion'].lower() if p.get('operacion') else '']
    datos = [f"{p['dormitorios']} dorm." if p.get('dormitorios') else '', f"{p['banos']} baños" if p.get('banos') else '',
             f"{p['metros']} m²" if p.get('metros') else '']
    return one_line(' '.join(x for x in partes if x)) + (' · ' + ' · '.join(x for x in datos if x) if any(datos) else '')


CSS = """body{margin:0;font-family:Montserrat,system-ui,sans-serif;color:#262726;background:#fafaf7;line-height:1.6}
main,header,footer{max-width:960px;margin:0 auto;padding:1.2rem}
header a{font-weight:700;color:#262726;text-decoration:none}
h1{font-size:clamp(1.7rem,4vw,2.6rem);line-height:1.15;margin:.6rem 0}
.price{font-size:1.4rem;font-weight:700;color:#5a7300}
.facts{display:flex;flex-wrap:wrap;gap:.5rem 1.4rem;padding:0;list-style:none;font-weight:600}
.btn{display:inline-block;margin:.4rem .6rem .4rem 0;padding:.8rem 1.3rem;border-radius:999px;background:#A5CF00;color:#262726;font-weight:700;text-decoration:none}
.btn.alt{background:none;border:1px solid #262726}
.gal{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:10px;margin:1.4rem 0}
.gal img{width:100%;aspect-ratio:4/3;object-fit:cover;border-radius:12px;background:#eee}
ul.list{padding:0;list-style:none}ul.list li{padding:.8rem 0;border-bottom:1px solid #e3e3dc}
ul.list a{font-weight:700;color:#262726}
a:focus-visible{outline:3px solid #5a7300;outline-offset:2px}
footer{color:#5c5d58;font-size:.9rem}"""


def page(title, desc, path, body, ld):
    return f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc[:160])}">
<link rel="canonical" href="{SITE}{path}">
<link rel="icon" href="/favicon.ico" sizes="48x48">
<meta property="og:type" content="website">
<meta property="og:site_name" content="María Márquez Propiedades">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc[:200])}">
<meta property="og:url" content="{SITE}{path}">
<meta property="og:locale" content="es_UY">
<link href="https://fonts.googleapis.com/css2?family=Montserrat:wght@400;600;700&display=swap" rel="stylesheet">
<style>{CSS}</style>
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
</head>
<body>
<header><a href="/">María Márquez Propiedades</a> · <a href="/propiedades/">Todas las propiedades</a></header>
<main>
{body}
</main>
<footer>María Márquez Propiedades · Inmobiliaria en Montevideo y Ciudad de la Costa · <a href="/">mariamarquez.com.uy</a></footer>
</body>
</html>
"""


def ficha(p, contacto):
    url = f"/propiedades/{p['slug']}.html"
    imgs = fotos(p)
    desc = one_line(p.get('descripcion')) or resumen(p)
    tipo = norm(p.get('tipo'))
    lugar = {'@type': 'PostalAddress', 'addressLocality': p.get('barrio') or 'Montevideo', 'addressCountry': 'UY'}
    if p.get('ubicacion'):
        lugar['streetAddress'] = one_line(p['ubicacion'])
    item = {'@type': 'House' if 'casa' in tipo else 'Apartment' if 'apart' in tipo else 'Accommodation',
            'name': p['titulo'], 'address': lugar}
    if p.get('dormitorios', '').isdigit(): item['numberOfBedrooms'] = int(p['dormitorios'])
    if p.get('banos', '').isdigit(): item['numberOfBathroomsTotal'] = int(p['banos'])
    m2 = re.sub(r'[^\d.]', '', p.get('metros', '').replace(',', '.'))
    if m2: item['floorSize'] = {'@type': 'QuantitativeValue', 'value': m2, 'unitCode': 'MTK'}
    ld = {'@context': 'https://schema.org', '@type': 'RealEstateListing', 'name': p['titulo'], 'url': SITE + url,
          'description': desc, 'about': item,
          'provider': {'@type': 'RealEstateAgent', 'name': 'María Márquez Propiedades', 'url': SITE + '/', 'telephone': contacto['tel']}}
    if imgs: ld['image'] = imgs[:6]
    pr = precio(p)
    if pr:
        ld['offers'] = {'@type': 'Offer', 'priceCurrency': pr[0], 'price': pr[1],
                        'businessFunction': 'http://purl.org/goodrelations/v1#LeaseOut' if 'alq' in norm(p.get('operacion')) else 'http://purl.org/goodrelations/v1#Sell'}
    hechos = ''.join(f'<li>{e(x)}</li>' for x in [p.get('operacion'), p.get('tipo'), p.get('barrio'),
                     f"{p['dormitorios']} dormitorios" if p.get('dormitorios') else '', f"{p['banos']} baños" if p.get('banos') else '',
                     f"{p['metros']} m²" if p.get('metros') else '', p.get('estado')] if x)
    parrafos = ''.join(f'<p>{e(x)}</p>' for x in re.split(r'\n+', p.get('descripcion', '')) if x.strip())
    amen = [a.strip() for a in re.split(r'[,;\n]+', p.get('amenities', '')) if a.strip()]  # igual que la web
    wa = f"https://wa.me/{contacto['wa']}?text=" + urllib.parse.quote(f"Hola María, me interesa \"{p['titulo']}\".") if contacto['wa'] else ''
    body = f"""<h1>{e(p['titulo'])}</h1>
<p class="price">{e(p.get('precio') or 'Consultar precio')}</p>
<ul class="facts">{hechos}</ul>
{f'<p>{e(one_line(p["ubicacion"]))}</p>' if p.get('ubicacion') else ''}
<p><a class="btn" href="/#/propiedad/{e(p['slug'])}">Ver fotos y agendar visita</a>{f'<a class="btn alt" href="{e(wa)}">Consultar por WhatsApp</a>' if wa else ''}</p>
{parrafos}
{('<h2>Amenities</h2><ul>' + ''.join(f'<li>{e(a)}</li>' for a in amen) + '</ul>') if amen else ''}
{('<div class="gal">' + ''.join(f'<img src="{e(u)}" alt="{e(p["titulo"])}, foto {i + 1}" loading="lazy">' for i, u in enumerate(imgs[:6])) + '</div>') if imgs else ''}"""
    titulo = f"{p['titulo']} · {resumen(p)} | María Márquez Propiedades"
    return url, page(titulo, desc, url, body, ld)


def main():
    sid = sheet_id()
    rows = load(sid, 'Propiedades')
    if not rows:
        sys.exit('La planilla vino vacía: no toco nada para no borrar las páginas.')  # evita dejar el sitio sin propiedades
    datos = {key(r.get('campo')): r.get('valor', '') for r in load(sid, 'Datos') if r.get('campo')}
    props = [p for p in rows if p.get('titulo') and norm(p.get('estado')) != 'oculta']
    slugs(props)
    tel = datos.get('telefono', '')
    wa = re.sub(r'\D', '', datos.get('whatsapp') or tel).lstrip('0')
    contacto = {'tel': tel, 'wa': (wa if wa.startswith('598') else '598' + wa) if len(wa) >= 8 else '', 'email': datos.get('email', '')}

    out = os.path.join(ROOT, 'propiedades')
    os.makedirs(out, exist_ok=True)
    for f in os.listdir(out):  # borra las páginas de propiedades que ya no están
        if f.endswith('.html'):
            os.remove(os.path.join(out, f))
    urls = []
    for p in props:
        suelta = os.path.join(ROOT, p['slug'] + '.html')  # shortcut: limpia páginas subidas por error a la raíz; se puede borrar después
        if os.path.exists(suelta):
            os.remove(suelta)
        url, doc = ficha(p, contacto)
        write(url.lstrip('/'), doc)
        urls.append((url, p))

    items = ''.join(f'<li><a href="{e(u)}">{e(p["titulo"])}</a><br>{e(resumen(p))} · {e(one_line(p.get("precio")) or "Consultar")}</li>' for u, p in urls)
    lista_ld = {'@context': 'https://schema.org', '@type': 'ItemList', 'name': 'Propiedades de María Márquez Propiedades',
                'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'url': SITE + u, 'name': p['titulo']} for i, (u, p) in enumerate(urls)]}
    write('propiedades/index.html', page(
        'Propiedades en venta y alquiler en Montevideo y Ciudad de la Costa | María Márquez Propiedades',
        f'{len(urls)} casas y apartamentos en venta y alquiler en Montevideo y Ciudad de la Costa, con asesoramiento personal de María Márquez.',
        '/propiedades/', f'<h1>Propiedades en venta y alquiler</h1><p>{len(urls)} propiedades disponibles en Montevideo y Ciudad de la Costa.</p><ul class="list">{items}</ul>',
        lista_ld))

    hoy = date.today().isoformat()
    locs = ['/', '/propiedades/'] + [u for u, _ in urls]
    write('sitemap.xml',
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + ''.join(f'  <url><loc>{SITE}{u}</loc><lastmod>{hoy}</lastmod></url>\n' for u in locs) + '</urlset>\n')

    sobre = one_line(datos.get('sobremi'))
    lineas = [f'- [{p["titulo"]}]({SITE}{u}): {resumen(p)} · {one_line(p.get("precio")) or "Consultar"}' for u, p in urls]
    write('llms.txt', f"""# María Márquez Propiedades

> Inmobiliaria en Montevideo y Ciudad de la Costa (Uruguay). Compra, venta y alquiler de casas y apartamentos, tasaciones y asesoramiento personal. Atiende en español, inglés y portugués.

{sobre}

## Contacto

- Teléfono / WhatsApp: {tel}
- Email: {contacto['email']}
- Instagram: https://www.instagram.com/mmpropiedades/
- Web: {SITE}/

## Servicios

- Venta: valuación, fotos profesionales y publicación en los principales portales.
- Alquiler: búsqueda de inquilinos, gestión de garantías y acompañamiento durante el contrato.
- Tasación: valor de mercado basado en ventas reales de la zona.
- Asesoramiento: trámites, documentación, créditos hipotecarios y escribanía.
- Visitas: se agendan desde la página de cada propiedad.

## Propiedades disponibles ({len(urls)}, actualizado {hoy})

""" + '\n'.join(lineas) + '\n')
    print(f'{len(urls)} propiedades escritas')


if __name__ == '__main__':
    main()
