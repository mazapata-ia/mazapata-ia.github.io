"""PDF descargable de los textos largos (Lo extenso y Lo que se lee).

Lo llama generar.py al final. Cada PDF lleva la identidad de Ofrenda (logo, colores,
tipografías Newsreader y DM Mono), el autor, la fecha, el texto exactamente como está
publicado, sus recuadros e imágenes, la firma, las referencias y una página final con
cómo citar, los derechos de autor, un QR para ofrendar y el enlace al texto en línea.

Necesita Playwright con Chrome (ya instalado en el entorno de trabajo de Claude), qrcode
y pypdf/pikepdf. Si faltan, generar.py sigue y deja los PDF que ya existen.
"""
import base64
import html
import io
import pathlib
import re

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parent
FUENTES = AQUI / "pdf-fuentes"

VERDE, VERDE_OSC, PAPEL, PAPEL2, TINTA, TINTA2, LINEA = (
    "#4E6B67", "#2F4643", "#F2EEE8", "#E8E2D8", "#1B1A18", "#5E5A53", "#CDC6BA")
NARANJA = "#D9773A"


def _b64(ruta):
    return base64.b64encode(pathlib.Path(ruta).read_bytes()).decode()


def _fuentes_css():
    reglas = []
    for f in sorted(FUENTES.glob("*.woff2")):
        n = f.stem
        familia = "DM Mono" if n.startswith("dm-mono") else "Newsreader"
        peso = re.search(r"-(\d{3})-", n).group(1)
        estilo = "italic" if n.endswith("italic") else "normal"
        rango = ("U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+1E00-1EFF,U+2020,U+20A0-20AB,U+20AD-20C0"
                 if "-ext-" in n else
                 "U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD")
        reglas.append(f"@font-face{{font-family:'{familia}';font-style:{estilo};font-weight:{peso};"
                      f"src:url(data:font/woff2;base64,{_b64(f)}) format('woff2');unicode-range:{rango};}}")
    return "\n".join(reglas)


def _mono_css():
    f = FUENTES / "dm-mono-latin-400-normal.woff2"
    return f"@font-face{{font-family:'DM Mono';src:url(data:font/woff2;base64,{_b64(f)}) format('woff2');}}"


def _qr(url):
    import qrcode
    q = qrcode.QRCode(border=0, box_size=10, error_correction=qrcode.constants.ERROR_CORRECT_M)
    q.add_data(url)
    q.make(fit=True)
    img = q.make_image(fill_color=VERDE_OSC, back_color=PAPEL)
    b = io.BytesIO()
    img.save(b, format="PNG")
    return base64.b64encode(b.getvalue()).decode()


CSS = f"""
@page {{ size: Letter; margin: 0; }}
* {{ box-sizing: border-box; }}
html, body {{ margin: 0; background: {PAPEL}; color: {TINTA}; }}
body {{ font-family: 'Newsreader', Georgia, serif; -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
.mono {{ font-family: 'DM Mono', ui-monospace, monospace; }}
a {{ color: {VERDE}; text-decoration: underline; text-decoration-thickness: .5pt; text-underline-offset: 2pt; }}

/* Portada */
.portada {{ width: 8.5in; height: 11in; position: relative; overflow: hidden; background: {PAPEL}; }}
.franja {{ background: {VERDE_OSC}; color: {PAPEL}; padding: .55in .75in .45in; display: flex; align-items: center; gap: 16pt; }}
.franja img {{ width: 34pt; height: auto; display: block; border: 1pt solid rgba(242,238,232,.35); }}
.franja .marca {{ font-size: 25pt; letter-spacing: .01em; }}
.franja .lema {{ margin-left: auto; font-size: 7.5pt; letter-spacing: .22em; text-transform: uppercase; opacity: .8; text-align: right; line-height: 1.6; }}
.degradado {{ height: 6pt; background: linear-gradient(90deg, #B8442C, {NARANJA} 50%, #E7B04A); }}
.portada-cuerpo {{ padding: .7in .75in 0; width: 5.3in; }}
.seccion {{ font-size: 8.5pt; letter-spacing: .24em; text-transform: uppercase; color: {VERDE}; margin: 0 0 18pt; }}
.titulo {{ font-size: 33pt; line-height: 1.08; font-weight: 400; font-style: italic; margin: 0 0 26pt; letter-spacing: -.005em; }}
.titulo.largo {{ font-size: 28pt; }}
.autor {{ font-size: 17pt; margin: 0; }}
.datos {{ margin: 22pt 0 0; padding: 14pt 0 0; border-top: 1pt solid {TINTA}; display: grid; grid-template-columns: auto auto; gap: 8pt 24pt; justify-content: start; }}
.datos dt {{ font-size: 7.5pt; letter-spacing: .2em; text-transform: uppercase; color: {TINTA2}; }}
.datos dd {{ margin: 0; font-size: 11.5pt; }}
.dibujo {{ position: absolute; right: .6in; bottom: .9in; height: 6.1in; width: auto; }}
.portada-pie {{ position: absolute; left: .75in; right: .75in; bottom: .45in; display: flex; justify-content: space-between; font-size: 7.5pt; letter-spacing: .14em; text-transform: uppercase; color: {TINTA2}; }}

/* Texto */
.texto {{ padding: 0; }}
.prose p {{ font-size: 11.6pt; line-height: 1.62; margin: 0 0 10pt; text-align: left; hyphens: manual; orphans: 3; widows: 3; }}
.prose.drop > p:first-child::first-letter {{ float: left; font-size: 46pt; line-height: .82; padding: 4pt 6pt 0 0; color: {VERDE}; font-weight: 400; }}
.prose strong {{ font-weight: 600; }}
.marca-recuadro {{ font-family: 'DM Mono', monospace; font-size: 7pt; color: {NARANJA}; vertical-align: super; margin-left: 1pt; }}
.recuadro {{ break-inside: avoid; margin: 16pt 0 18pt; padding: 14pt 16pt 12pt; background: {PAPEL}; border-top: 3pt solid {NARANJA}; }}
.recuadro .et {{ font-size: 7pt; letter-spacing: .2em; text-transform: uppercase; color: {TINTA2}; margin: 0 0 6pt; }}
.recuadro .rt {{ font-style: italic; font-size: 13pt; line-height: 1.3; margin: 0 0 10pt; }}
.recuadro img {{ display: block; max-width: 100%; max-height: 6.2in; margin: 0 auto; }}
.recuadro .fuente {{ font-size: 8.5pt; line-height: 1.45; color: {TINTA2}; margin: 9pt 0 0; }}
.firma {{ margin: 22pt 0 0; font-style: italic; font-size: 12pt; line-height: 1.5; text-align: right; }}
.referencias h2, .referencias h2 + p {{ break-after: avoid; break-inside: avoid; }}
.referencias {{ margin-top: 26pt; padding-top: 12pt; border-top: 1pt solid {LINEA}; }}
.referencias h2 {{ font-family: 'DM Mono', monospace; font-weight: 400; font-size: 8pt; letter-spacing: .22em; text-transform: uppercase; color: {VERDE}; margin: 0 0 10pt; }}
.referencias p {{ font-size: 9pt; line-height: 1.5; margin: 0 0 7pt; padding-left: 16pt; text-indent: -16pt; word-break: break-word; overflow-wrap: anywhere; }}

/* Cierre */
.cierre {{ break-before: page; }}
.cierre h2 {{ font-weight: 400; font-style: italic; font-size: 22pt; margin: 0 0 4pt; }}
.cierre .bloque {{ padding: 13pt 0; border-bottom: 1pt solid {LINEA}; break-inside: avoid; }}
.cierre .et {{ font-size: 7.5pt; letter-spacing: .22em; text-transform: uppercase; color: {VERDE}; margin: 0 0 6pt; }}
.cierre p {{ font-size: 10pt; line-height: 1.55; margin: 0 0 5pt; }}
.cita {{ font-size: 10pt; padding: 9pt 12pt; background: {PAPEL}; border-left: 3pt solid {VERDE}; overflow-wrap: anywhere; }}
.ofrendar {{ display: flex; gap: 18pt; align-items: center; background: {VERDE_OSC}; color: {PAPEL}; padding: 18pt 20pt; margin-top: 16pt; break-inside: avoid; }}
.ofrendar img {{ width: 1.15in; height: 1.15in; background: {PAPEL}; padding: 6pt; }}
.ofrendar .frase {{ font-style: italic; font-size: 17pt; line-height: 1.25; margin: 0 0 8pt; }}
.ofrendar p {{ color: rgba(242,238,232,.85); margin: 0; }}
.ofrendar a {{ color: #F2C35B; }}
.version {{ margin-top: 14pt; font-size: 8pt; letter-spacing: .12em; text-transform: uppercase; color: {TINTA2}; }}
"""

PIE = """<style>{fuente}</style>""" + f"""<div style="width:100%;font-family:'DM Mono',monospace;font-size:7px;letter-spacing:.12em;text-transform:uppercase;color:{TINTA2};
padding:0 .75in;display:flex;justify-content:space-between;-webkit-print-color-adjust:exact;">
<span>Ofrenda · {{autor}}</span><span>{{corto}}</span><span><span class="pageNumber"></span> / <span class="totalPages"></span></span></div>"""
CABEZA = f"""<div style="width:100%;padding:0 .75in;-webkit-print-color-adjust:exact;"><div style="height:2px;background:{VERDE};"></div></div>"""


def _texto_html(x):
    """El cuerpo tal como está publicado. Los enlaces a recuadros quedan como texto con una
    marca; el recuadro se coloca después del párrafo que lo menciona."""
    cuerpo = x["cuerpo_html"]
    vent = {V["id"]: V for V in x.get("ventanas", [])}
    puestos = []

    def marca(m):
        vid = m.group(1)
        puestos.append(vid)
        return f'{m.group(2)}<span class="marca-recuadro">[recuadro {len(puestos)}]</span>'

    cuerpo = re.sub(r'<a class="enlace-ventana"[^>]*data-ventana="([^"]+)"[^>]*>(.*?)</a>', marca, cuerpo, flags=re.S)
    partes = re.split(r"(</p>)", cuerpo)
    salida, pendientes, n = [], [], 0
    for trozo in partes:
        salida.append(trozo)
        for k in range(len(puestos)):
            if f"[recuadro {k + 1}]" in trozo:
                pendientes.append(k)
        if trozo == "</p>" and pendientes:
            for k in pendientes:
                V = vent[puestos[k]]
                imgs = [i for i in V.get("imagenes", []) if i.get("idioma") == "es"] or V.get("imagenes", [])[:1]
                img = (f'<img src="data:image/png;base64,{_b64(RAIZ / imgs[0]["src"])}" alt="">' if imgs else "")
                salida.append(f'<figure class="recuadro"><p class="et mono">Recuadro {k + 1}</p>'
                              f'<p class="rt">{html.escape(V["titulo"])}</p>{img}'
                              f'<p class="fuente">Fuente: {html.escape(V.get("fuente", ""))}</p></figure>')
            pendientes = []
    return "".join(salida)


def _documento(x, sitio, fecha_larga, minutos, url, cuerpo_html_tal_cual):
    autor = x.get("autor", sitio["autora"])
    seccion = {"largos": "Lo extenso", "lecturas": "Lo que se lee"}.get(x["seccion"], "Ofrenda")
    genero = (x.get("genero") or "").capitalize()
    fecha = fecha_larga(x["fecha"])
    anio = x["fecha"][:4]
    logo = _b64(RAIZ / "assets/logo-mini.png")
    dibujo = _b64(RAIZ / "assets/dibujo-hilo.png")
    firma = "<br>".join(html.escape(l) for l in x.get("firma", []))
    refs = (f'<section class="referencias"><h2>{html.escape(x.get("referencias_titulo", "Referencias"))}</h2>'
            f'{x["referencias_html"]}</section>' if x.get("referencias_html") else "")
    ape = autor.split()[-1]
    ini = autor.split()[0][0]
    cita_apa = (f"{html.escape(ape)}, {ini}. ({anio}, {fecha.rsplit(' de ', 1)[0]}). <i>{html.escape(x['titulo'])}</i>. "
                f"Ofrenda. {url}")
    qr = _qr(sitio["url"] + "/ofrendar/")
    titulo_cls = "titulo largo" if len(x["titulo"]) > 70 else "titulo"
    portada = f"""<!doctype html><html lang="es"><head><meta charset="utf-8"><title>{html.escape(x['titulo'])}</title>
<style>{_fuentes_css()}{CSS}</style></head><body>
<section class="portada">
  <div class="franja"><img src="data:image/png;base64,{logo}" alt=""><span class="marca">Ofrenda</span>
    <span class="lema mono">Mariana Zapata<br>y voces invitadas</span></div>
  <div class="degradado"></div>
  <div class="portada-cuerpo">
    <p class="seccion mono">{seccion}{" · " + html.escape(genero) if genero else ""}</p>
    <h1 class="{titulo_cls}">{html.escape(x['titulo'])}</h1>
    <p class="autor">{html.escape(autor)}</p>
    <dl class="datos"><dt class="mono">Publicado</dt><dd>{fecha}</dd><dt class="mono">Lectura</dt><dd>{minutos(x)} minutos</dd></dl>
  </div>
  <img class="dibujo" src="data:image/png;base64,{dibujo}" alt="">
  <div class="portada-pie mono"><span>{sitio['url'].replace('https://', '')}</span><span>© {anio} {html.escape(autor)}</span></div>
</section></body></html>"""
    texto = f"""<!doctype html><html lang="es"><head><meta charset="utf-8"><title>{html.escape(x['titulo'])}</title>
<style>{_fuentes_css()}{CSS}@page {{ margin: .9in 1.05in .85in; }} html, body {{ background: #fff; }}</style></head><body>
<main class="texto">
  <div class="prose{" drop" if x['seccion'] == 'largos' else ""}">{cuerpo_html_tal_cual}</div>
  {f'<p class="firma">{firma}</p>' if firma else ""}
  {refs}
  <section class="cierre">
    <p class="et mono">Para quien lee</p>
    <h2>Gracias por llevar este texto contigo</h2>
    <div class="bloque"><p class="et mono">Léelo y coméntalo en línea</p>
      <p>La versión en línea tiene los recuadros en tamaño completo y un espacio para conversar con quien lo escribió: <a href="{url}">{url}</a></p></div>
    <div class="bloque"><p class="et mono">Cómo citar este texto (APA)</p><p class="cita">{cita_apa}</p></div>
    <div class="bloque"><p class="et mono">Derechos de autor</p>
      <p>© {anio} {html.escape(autor)}. Todos los derechos reservados. Puedes leer, guardar e imprimir este archivo para tu uso personal, compartir el enlace del texto y citar pasajes breves mencionando autor, título y Ofrenda.</p>
      <p>Para reproducirlo completo o en parte sustancial, usarlo con fines comerciales, traducirlo, adaptarlo o usarlo para entrenar sistemas de inteligencia artificial necesitas autorización escrita de su autor (Ley 23 de 1982). Política completa: <a href="{sitio['url']}/derechos-de-autor/">{sitio['url']}/derechos-de-autor/</a></p></div>
    <div class="ofrendar"><img src="data:image/png;base64,{qr}" alt="">
      <div><p class="frase">Ofrendando cada mes, este espacio sigue escribiéndose.</p>
      <p>Escanea el código o entra a <a href="{sitio['url']}/ofrendar/">{sitio['url'].replace('https://', '')}/ofrendar</a></p></div></div>
    <p class="version mono">Versión publicada el {fecha} · Descargado de Ofrenda</p>
  </section>
</main></body></html>"""
    return portada, texto


def crear(escritos, sitio, fecha_larga, minutos, url_de, nombre_de, corto_de):
    try:
        from playwright.sync_api import sync_playwright
        from pypdf import PdfWriter, PdfReader
        import pikepdf
        import qrcode  # noqa: F401
    except ImportError as err:
        print(f"PDF: no se generaron ({err}); se conservan los existentes.")
        return
    destino = RAIZ / "descargas"
    destino.mkdir(exist_ok=True)
    hechos = 0
    with sync_playwright() as p:
        nav = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        pg = nav.new_page()
        for x in escritos:
            url = url_de(x)
            autor = x.get("autor", sitio["autora"])
            portada, texto = _documento(x, sitio, fecha_larga, minutos, url, _texto_html(x))
            pg.set_content(portada, wait_until="load")
            pdf_portada = pg.pdf(width="8.5in", height="11in", print_background=True, tagged=True)
            pg.set_content(texto, wait_until="load")
            pie = PIE.replace("{fuente}", _mono_css()).replace("{autor}", html.escape(autor)).replace("{corto}", html.escape(corto_de(x)))
            pdf_texto = pg.pdf(width="8.5in", height="11in", print_background=True, tagged=True, outline=True,
                               display_header_footer=True, header_template=CABEZA, footer_template=pie,
                               margin={"top": "0.85in", "bottom": "0.8in", "left": "1.05in", "right": "1.05in"})
            w = PdfWriter()
            for b in (pdf_portada, pdf_texto):
                for pag in PdfReader(io.BytesIO(b)).pages:
                    w.add_page(pag)
            tmp = io.BytesIO()
            w.write(tmp)
            tmp.seek(0)
            ruta = destino / nombre_de(x)
            with pikepdf.open(tmp) as doc:
                doc.Root.Lang = pikepdf.String("es-CO")
                with doc.open_metadata(set_pikepdf_as_editor=False) as m:
                    m["dc:title"] = x["titulo"]
                    m["dc:creator"] = [autor]
                    m["dc:description"] = f"Texto publicado en Ofrenda el {fecha_larga(x['fecha'])}. {url}"
                    m["dc:rights"] = f"© {x['fecha'][:4]} {autor}. Todos los derechos reservados."
                    m["dc:language"] = ["es-CO"]
                    m["pdf:Keywords"] = "Ofrenda, " + autor + ", " + (x.get("genero") or "")
                    m["xmp:CreatorTool"] = "Ofrenda"
                    m["pdf:Producer"] = "Ofrenda"
                    m["xmpRights:Marked"] = "True"
                    m["xmpRights:WebStatement"] = sitio["url"] + "/derechos-de-autor/"
                doc.docinfo["/Title"] = x["titulo"]
                doc.docinfo["/Author"] = autor
                doc.docinfo["/Subject"] = f"Ofrenda · {fecha_larga(x['fecha'])}"
                doc.docinfo["/Creator"] = "Ofrenda"
                doc.docinfo["/Producer"] = "Ofrenda"
                doc.save(ruta, deterministic_id=True)
            hechos += 1
        nav.close()
    print(f"PDF: {hechos} textos descargables en descargas/.")
