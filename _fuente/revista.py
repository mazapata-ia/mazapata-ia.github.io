"""Revista digital descargable de cada cuaderno de poesía (EPUB 3 de páginas fijas).

La llama generar.py al final. Cada revista lleva: portada con el grabado completo de
Ofrenda, apertura con el dibujo del hilo, página de título, un poema por página (texto
exactamente como está publicado), cierre con derechos y contraportada.

Necesita Playwright con Chrome (para medir cada poema y elegir el tamaño de letra),
Pillow, fonttools y brotli. Si faltan, generar.py sigue y deja las revistas que ya existen.
"""
import html
import io
import pathlib
import re
import uuid
import zipfile

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parent
FUENTES = AQUI / "pdf-fuentes"
ANCHO, ALTO = 1000, 1500
TAMANOS = (46, 42, 38, 35)           # letra de los poemas, de mayor a menor
ARRIBA, ABAJO = 176, 130             # aire superior e inferior de la hoja

LETRAS = {"newsreader-latin-400-normal": ("Newsreader", 400, "normal"),
          "newsreader-latin-400-italic": ("Newsreader", 400, "italic"),
          "newsreader-latin-500-normal": ("Newsreader", 500, "normal"),
          "dm-mono-latin-400-normal": ("DM Mono", 400, "normal")}

CSS = "".join(f"@font-face{{font-family:'{f}';font-weight:{p};font-style:{s};src:url('letras/{n}.ttf');}}\n"
              for n, (f, p, s) in LETRAS.items()) + f"""
* {{ box-sizing: border-box; }}
html, body {{ margin: 0; padding: 0; width: {ANCHO}px; height: {ALTO}px; overflow: hidden; }}
body {{ position: relative; background: #F2EEE8; color: #1B1A18; font-family: 'Newsreader', Georgia, serif; -webkit-text-size-adjust: 100%; }}
p, h1, h2 {{ margin: 0; font-weight: 400; }}
a {{ color: inherit; }}
.mono {{ font-family: 'DM Mono', Menlo, monospace; font-size: 23px; letter-spacing: .16em; text-transform: uppercase; line-height: 1.6; }}

/* Portada: el grabado entero, sin nada encima */
.portada {{ background: #2F4643; color: #F2EEE8; }}
.portada img {{ display: block; width: 1000px; height: 1333px; }}
.portada .banda {{ position: absolute; left: 0; right: 0; top: 1333px; height: 167px; padding: 0 56px; }}
.portada .marca {{ position: absolute; left: 52px; top: 30px; font-style: italic; font-size: 92px; line-height: 1.1; }}
.portada .datos {{ position: absolute; right: 56px; top: 41px; text-align: right; font-size: 36px; line-height: 44px; }}
.portada .datos strong {{ font-weight: 700; }}

/* Apertura */
.apertura img {{ position: absolute; left: 190px; top: 110px; width: 611px; height: 1239px; }}
.apertura .credito {{ position: absolute; left: 0; right: 0; bottom: 58px; text-align: center; color: #5E5A53; font-size: 20px; }}
.titulo .num {{ position: absolute; left: 90px; top: 250px; font-size: 330px; line-height: 1; color: #4E6B67; }}
.titulo h1 {{ position: absolute; left: 96px; right: 90px; top: 690px; font-style: italic; font-size: 104px; line-height: 1.04; }}
.titulo .autor {{ position: absolute; left: 98px; top: 955px; font-size: 52px; font-weight: 500; }}
.titulo .meta {{ position: absolute; left: 98px; right: 90px; bottom: 110px; padding-top: 30px; border-top: 2px solid #1B1A18; color: #5E5A53; }}

/* Poemas: la misma hoja rayada del sitio */
.cabeza {{ position: absolute; left: 130px; right: 64px; top: 62px; color: #5E5A53; font-size: 20px; }}
.cabeza .der {{ position: absolute; right: 0; top: 0; }}
.folio {{ position: absolute; right: 64px; bottom: 54px; color: #4E6B67; font-size: 28px; letter-spacing: .08em; }}
.sigue {{ position: absolute; left: 130px; bottom: 56px; color: #5E5A53; font-size: 20px; }}
.hoja {{ background-color: #FBF8F3; }}
.hoja .margen {{ position: absolute; left: 92px; top: 0; width: 2px; height: {ALTO}px; background: #9DADA9; }}
.hoja .raya {{ position: absolute; left: 0; width: {ANCHO}px; height: 1px; background: #E4E0DA; }}
.poema {{ position: absolute; left: 130px; width: 806px; }}
.poema p {{ white-space: pre-wrap; }}
.plena {{ background: #2F4643; color: #F2EEE8; }}
.plena .cabeza, .plena .folio, .plena .sigue {{ color: #C3CECA; }}

/* Cierre */
.cierre .caja {{ position: absolute; left: 96px; right: 96px; top: 190px; }}
.cierre h2 {{ font-style: italic; font-size: 82px; line-height: 1.08; margin: 26px 0 40px; }}
.cierre .caja p {{ font-size: 38px; line-height: 1.46; margin: 0 0 26px; }}
.cierre .caja p.mono {{ font-size: 23px; margin: 0; color: #4E6B67; }}
.cierre .boton {{ display: inline-block; margin: 14px 0 0; padding: 22px 46px; background: #4E6B67; color: #F2EEE8; text-decoration: none; border-radius: 60px; }}
.cierre .legal {{ position: absolute; left: 96px; right: 96px; bottom: 100px; padding-top: 28px; border-top: 2px solid #CDC6BA; font-size: 28px; line-height: 1.45; color: #5E5A53; }}
.contra {{ background: #1B1A18; color: #F2EEE8; text-align: center; }}
.contra img {{ position: absolute; left: 350px; top: 420px; width: 300px; height: 400px; }}
.contra .marca {{ position: absolute; left: 0; right: 0; top: 870px; font-style: italic; font-size: 92px; line-height: 1.1; }}
.contra .mono {{ position: absolute; left: 0; right: 0; top: 1000px; color: #C9C3B8; }}
"""


def _pagina(titulo, clase, cuerpo, css="../estilo.css"):
    return (f'<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE html>\n'
            f'<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="es" xml:lang="es">'
            f'<head><title>{html.escape(titulo)}</title><meta name="viewport" content="width={ANCHO}, height={ALTO}"/>'
            f'<link rel="stylesheet" type="text/css" href="{css}"/></head>\n<body class="{clase}">{cuerpo}</body></html>')


def _jpg(ruta, ancho, calidad):
    from PIL import Image
    im = Image.open(ruta).convert("RGB")
    im = im.resize((ancho, round(im.height * ancho / im.width)), Image.LANCZOS)
    b = io.BytesIO()
    im.save(b, "JPEG", quality=calidad, optimize=True)
    return b.getvalue()


def _letra(nombre):
    from fontTools.ttLib import TTFont
    f = TTFont(FUENTES / f"{nombre}.woff2", recalcTimestamp=False)
    f.flavor = None
    b = io.BytesIO()
    f.save(b)
    return b.getvalue()


def _bloques(texto):
    """Las mismas estrofas que muestra el sitio."""
    return [q for q in re.split(r"\n[ \t]*\n", texto) if q]


def _estrofas(bloques, alto):
    return "".join(f'<p style="margin-bottom:{alto if i < len(bloques) - 1 else 0}px">{html.escape(q, quote=False)}</p>'
                   for i, q in enumerate(bloques))


class _Medidor:
    def __init__(self, pg):
        self.pg = pg
        import base64
        css = CSS
        for n in LETRAS:
            css = css.replace(f"letras/{n}.ttf", "data:font/ttf;base64," + base64.b64encode(_letra(n)).decode())
        pg.set_content(f"<style>{css} html,body{{overflow:visible}}</style><div class='poema' id='m'></div>"
                       "<i style='font-family:Newsreader'>a</i><b style='font-family:Newsreader;font-weight:400'>a</b>")
        pg.evaluate("document.fonts.ready")

    def renglones(self, bloques, tam):
        alto = round(tam * 1.46)
        return self.pg.evaluate("""([h, t, a]) => { const m = document.getElementById('m');
            m.style.fontSize = t + 'px'; m.style.lineHeight = a + 'px'; m.innerHTML = h;
            return Math.round(m.getBoundingClientRect().height / a); }""", [_estrofas(bloques, alto), tam, alto])


def _caben(tam):
    return (ALTO - ARRIBA - ABAJO) // round(tam * 1.46)


def _componer(med, bloques):
    """[(bloques, tamaño, renglones)]: una página; dos si el poema no cabe con letra legible."""
    escritos = sum(len(q.split("\n")) for q in bloques) + len(bloques) - 1
    mejor = None
    for tam in TAMANOS:
        r = med.renglones(bloques, tam)
        if r <= _caben(tam):
            if r == escritos:                       # ningún verso se parte
                return [(bloques, tam, r)]
            mejor = mejor or (bloques, tam, r)
    if mejor:
        # versos que se parten: en prosa poética es natural; en verso, letra menor
        largos = max(len(l) for q in bloques for l in q.split("\n"))
        if largos < 70:
            r = med.renglones(bloques, TAMANOS[-1])
            return [(bloques, TAMANOS[-1], r)]
        return [mejor]
    if len(bloques) == 1:
        raise SystemExit("Revista: hay un poema muy largo sin estrofas; revisa cómo partirlo.")
    k = min(range(1, len(bloques)), key=lambda k: abs(med.renglones(bloques[:k], TAMANOS[-1]) - med.renglones(bloques[k:], TAMANOS[-1])))
    tam = next((t for t in TAMANOS if all(med.renglones(b, t) == sum(len(q.split("\n")) for q in b) + len(b) - 1
                                          and med.renglones(b, t) <= _caben(t) for b in (bloques[:k], bloques[k:]))), TAMANOS[-1])
    salida = [(b, tam, med.renglones(b, tam)) for b in (bloques[:k], bloques[k:])]
    if any(r > _caben(tam) for _, _, r in salida):
        raise SystemExit("Revista: un poema no cabe en dos páginas.")
    return salida


def _opf(C, titulo, uid, paginas, url):
    autor = html.escape(C["autor"])
    man = "".join(f'<item id="{i}" href="paginas/{i}.xhtml" media-type="application/xhtml+xml"/>' for i, *_ in paginas)
    man += "".join(f'<item id="letra{k}" href="letras/{n}.ttf" media-type="font/ttf"/>' for k, n in enumerate(LETRAS))
    lomo = "".join(f'<itemref idref="{i}" properties="page-spread-{"right" if k % 2 else "left"}"/>'
                   for k, (i, *_) in enumerate(paginas, 1))
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid" xml:lang="es" prefix="rendition: http://www.idpf.org/vocab/rendition/#">
<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
<dc:identifier id="uid">urn:uuid:{uid}</dc:identifier><dc:title>{html.escape(titulo)}</dc:title><dc:language>es</dc:language>
<dc:creator id="autor">{autor}</dc:creator><meta refines="#autor" property="role" scheme="marc:relators">aut</meta>
<dc:publisher>Ofrenda</dc:publisher><dc:date>{C['fecha']}</dc:date><dc:subject>Poesía</dc:subject><dc:source>{url}</dc:source>
<dc:rights>© {C['fecha'][:4]} {autor}. Todos los derechos reservados.</dc:rights>
<meta property="dcterms:modified">{C['fecha']}T12:00:00Z</meta>
<meta property="rendition:layout">pre-paginated</meta><meta property="rendition:orientation">auto</meta><meta property="rendition:spread">landscape</meta>
<meta name="cover" content="img-portada"/>
</metadata>
<manifest><item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/><item id="css" href="estilo.css" media-type="text/css"/>
<item id="img-portada" href="imagenes/portada.jpg" media-type="image/jpeg" properties="cover-image"/>
<item id="img-grabado" href="imagenes/grabado.jpg" media-type="image/jpeg"/>
<item id="img-hilo" href="imagenes/hilo.png" media-type="image/png"/>{man}</manifest>
<spine page-progression-direction="ltr">{lomo}</spine></package>"""


def crear(cuadernos, sitio, url_de, nombre_de, archivo_de, romano_de, limpiar, mes_anio, maximo):
    try:
        from playwright.sync_api import sync_playwright
        from PIL import Image  # noqa: F401
        from fontTools.ttLib import TTFont  # noqa: F401
        import brotli  # noqa: F401
    except ImportError as err:
        print(f"ATENCIÓN · Revistas: no se generaron ({err}). Las publicadas quedarían sin los poemas nuevos: instala lo que falta y vuelve a generar.")
        return
    destino = RAIZ / "descargas"
    destino.mkdir(exist_ok=True)
    letras = {n: _letra(n) for n in LETRAS}
    grabado = _jpg(AQUI / "grabado-portada-original.png", 1500, 86)
    hilo = (RAIZ / "assets/dibujo-hilo.png").read_bytes()
    web = sitio["url"].replace("https://", "")
    esc = html.escape
    with sync_playwright() as p:
        nav_ = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        pg = nav_.new_page(viewport={"width": ANCHO, "height": ALTO})
        med = _Medidor(pg)
        for C in cuadernos:
            autor, nombre, url, num = C["autor"], nombre_de(C), url_de(C), romano_de(C)
            n, anios = len(C["poemas"]), C.get("anios", [])
            cuantos = ("1 poema" if n == 1 else f"{n} poemas")
            en_curso = n < maximo
            paginas = []      # (id, título para el índice o None, xhtml)

            def poner(ident, indice, clase, cuerpo):
                paginas.append((ident, indice, _pagina(nombre, clase, cuerpo)))

            poner("portada", "Portada", "portada",
                  f'<img src="../imagenes/grabado.jpg" alt="Grabado de Ofrenda: una misma persona sentada, en grande y en pequeño, bajo una corriente de trazos."/>'
                  f'<div class="banda"><p class="marca">Ofrenda</p><p class="datos">Cuaderno de Poesía{" " + num if num else ""}<br/><strong>{esc(autor)}</strong></p></div>')
            poner("apertura", None, "apertura",
                  '<img src="../imagenes/hilo.png" alt="Dibujo en línea verde: una persona sostiene un hilo que termina en un enredo."/>'
                  f'<p class="credito mono">Dibujo de {esc(sitio["autora"])}</p>')
            poner("titulo", "Cuaderno", "titulo",
                  (f'<p class="num">{num}</p>' if num else "") +
                  f'<h1>Cuaderno<br/>de Poesía</h1><p class="autor">{esc(autor)}</p>'
                  f'<p class="meta mono">{cuantos}{" · en curso" if en_curso else ""}<br/>{mes_anio(C["fecha"])}</p>')
            antes_plena = False
            for i, t in enumerate(C["poemas"], 1):
                partes = _componer(med, _bloques(limpiar(t)))
                anio = anios[i - 1] if i <= len(anios) else C["fecha"][:4]
                # ritmo de revista: los poemas más breves van a color, nunca dos seguidos
                plena = len(partes) == 1 and partes[0][2] <= 7 and not antes_plena
                antes_plena = plena
                for k, (bl, tam, r) in enumerate(partes):
                    alto = round(tam * 1.46)
                    libres = _caben(tam) - r
                    salto = max(0, libres * 2 // 5) if len(partes) == 1 else 0
                    y = ARRIBA + salto * alto
                    rayas = "" if plena else '<div class="margen"></div>' + "".join(
                        f'<div class="raya" style="top:{yy}px"></div>' for yy in range(ARRIBA - alto + alto - 1, ALTO, alto))
                    poner(f"poema-{i:02d}" + ("b" if k else ""), None if k else f"Poema {i}", "plena" if plena else "hoja",
                          f'{rayas}<p class="cabeza mono">Ofrenda<span class="der">{esc(autor)} · {anio}</span></p>'
                          f'<div class="poema" style="top:{y}px;font-size:{tam}px;line-height:{alto}px">{_estrofas(bl, alto)}</div>'
                          + ('<p class="sigue mono">Sigue →</p>' if k < len(partes) - 1 else "") +
                          f'<p class="folio mono">{i}</p>')
            sigue = (f'<p>Este cuaderno sigue escribiéndose: va en {n} de {maximo} poemas. Para leer los nuevos, vuelve a descargarlo en <a href="{url}">Ofrenda</a>.</p>'
                     if en_curso else "")
            poner("cierre", "Fin del cuaderno", "cierre",
                  f'<div class="caja"><p class="mono">Fin del cuaderno</p><h2>Si este cuaderno te acompañó</h2>'
                  f'<p>Leer en Ofrenda es libre. Ofrendando, este espacio sigue escribiéndose.</p>{sigue}'
                  f'<a class="boton mono" href="{sitio["url"]}/ofrendar/">Ofrendar</a></div>'
                  f'<p class="legal">© {C["fecha"][:4]} {esc(autor)}. Todos los derechos reservados. Puedes guardar esta revista para tu lectura personal y compartir el enlace del cuaderno. '
                  f'Para reproducir los poemas necesitas autorización escrita de quien los firma: <a href="{sitio["url"]}/derechos-de-autor/">derechos de autor</a>.</p>')
            poner("contraportada", None, "contra",
                  f'<img src="../imagenes/grabado.jpg" alt=""/><p class="marca">Ofrenda</p><p class="mono">{web}</p>')

            # la portada completa también como imagen, para la biblioteca del lector
            import base64
            vista = paginas[0][2].replace("../imagenes/grabado.jpg", "data:image/jpeg;base64," + base64.b64encode(grabado).decode())
            css = CSS
            for nl, dat in letras.items():
                css = css.replace(f"letras/{nl}.ttf", "data:font/ttf;base64," + base64.b64encode(dat).decode())
            vista = re.sub(r"<\?xml.*?\?>", "", vista).replace('<link rel="stylesheet" type="text/css" href="../estilo.css"/>', f"<style>{css}</style>")
            pg2 = nav_.new_page(viewport={"width": ANCHO, "height": ALTO})
            pg2.set_content(vista, wait_until="load")
            pg2.evaluate("document.fonts.ready")
            tapa = pg2.screenshot(type="jpeg", quality=86)
            pg2.close()

            lista = "".join(f'<li><a href="paginas/{i}.xhtml">{esc(tt)}</a></li>' for i, tt, _ in paginas if tt)
            indice = (f'<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE html>\n<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="es" xml:lang="es">'
                      f'<head><title>{esc(nombre)}</title></head><body><nav epub:type="toc"><h1>Índice</h1><ol>{lista}</ol></nav></body></html>')
            uid = uuid.uuid5(uuid.NAMESPACE_URL, url)
            archivos = [
                ("META-INF/container.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="OEBPS/revista.opf" media-type="application/oebps-package+xml"/></rootfiles></container>'),
                ("META-INF/com.apple.ibooks.display-options.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<display_options><platform name="*"><option name="fixed-layout">true</option><option name="specified-fonts">true</option><option name="open-to-spread">false</option></platform></display_options>'),
                ("META-INF/LICENCIA-newsreader.txt", (FUENTES / "LICENCIA-newsreader.txt").read_bytes()),
                ("META-INF/LICENCIA-dm-mono.txt", (FUENTES / "LICENCIA-dm-mono.txt").read_bytes()),
                ("OEBPS/revista.opf", _opf(C, f"{nombre} · Ofrenda", uid, paginas, url)),
                ("OEBPS/nav.xhtml", indice), ("OEBPS/estilo.css", CSS),
                ("OEBPS/imagenes/portada.jpg", tapa), ("OEBPS/imagenes/grabado.jpg", grabado), ("OEBPS/imagenes/hilo.png", hilo),
            ] + [(f"OEBPS/letras/{nl}.ttf", dat) for nl, dat in letras.items()] \
              + [(f"OEBPS/paginas/{i}.xhtml", x) for i, _, x in paginas]
            with zipfile.ZipFile(destino / archivo_de(C), "w") as z:
                # fecha fija: si el cuaderno no cambia, el archivo tampoco
                for ruta, dat in [("mimetype", "application/epub+zip")] + archivos:
                    zi = zipfile.ZipInfo(ruta, (2026, 1, 1, 0, 0, 0))
                    zi.compress_type = zipfile.ZIP_STORED if ruta == "mimetype" else zipfile.ZIP_DEFLATED
                    zi.external_attr = 0o644 << 16
                    z.writestr(zi, dat)
        nav_.close()
    print(f"Revistas: {len(cuadernos)} cuadernos descargables en descargas/.")
