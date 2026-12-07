"""Avisa a Bing (y a los demás buscadores que usan IndexNow) qué páginas cambiaron en el último commit.

Lo corre .github/workflows/geo.yml después de guardar cambios. La clave tiene que estar publicada
en la raíz de la web como <KEY>.txt, con la clave adentro; si no, Bing ignora el aviso.
"""
import json, subprocess, sys, urllib.request

SITE = 'https://mariamarquez.com.uy'
KEY = '876fb96409f6ae6879732c847a28084d'


def url_de(archivo):
    if archivo == 'index.html':
        return SITE + '/'
    if archivo.startswith('propiedades/') and archivo.endswith('.html') and archivo != 'propiedades/index.html':
        return f'{SITE}/{archivo}'  # el listado tiene noindex: no se avisa
    if archivo in ('sitemap.xml', 'llms.txt'):
        return f'{SITE}/{archivo}'
    return None


def main():
    cambios = subprocess.run(['git', 'diff', '--name-only', 'HEAD~1', 'HEAD'], capture_output=True, text=True, check=True).stdout.split()
    urls = sorted({u for u in map(url_de, cambios) if u})  # también las borradas: así Bing sabe que ya no están
    if not urls:
        print('Nada para avisar')
        return
    cuerpo = json.dumps({'host': 'mariamarquez.com.uy', 'key': KEY, 'keyLocation': f'{SITE}/{KEY}.txt', 'urlList': urls}).encode()
    pedido = urllib.request.Request('https://api.indexnow.org/indexnow', data=cuerpo, headers={'Content-Type': 'application/json; charset=utf-8'})
    try:
        r = urllib.request.urlopen(pedido, timeout=30)
        print(f'Avisadas {len(urls)} páginas a IndexNow: HTTP {r.status}')
    except urllib.error.HTTPError as e:
        # 403 = la clave no está publicada; 422 = alguna URL no es de este sitio. No frena la tarea.
        print(f'IndexNow respondió {e.code}: {e.read().decode(errors="replace")[:200]}', file=sys.stderr)


if __name__ == '__main__':
    main()
