"""Shared HTXSewer header, footer and styles for every page in docs/.

Builders call apply(html, page) before writing a page. It is safe to run more than once:
earlier shell blocks are removed first. Static pages: python3 shell.py docs/act.html act
"""
import re
import sys
from pathlib import Path

from sitenav import LINKS

REPO = "https://github.com/Blindspot-Hackathon/Blindspot-Hackathon"
FAVICON = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='7' "
           "fill='%230d2a52'/%3E%3Cpath d='M16 6c4 6 7 10 7 13.5a7 7 0 0 1-14 0C9 16 12 12 16 6z' fill='%231b8fd2'/%3E%3C/svg%3E")
HEAD = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
        '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wght@600;700&family=IBM+Plex+Mono:wght@500&'
        'family=Public+Sans:wght@400;500;600&family=Source+Serif+4:ital,opsz,wght@0,8..60,400;0,8..60,600;0,8..60,700;1,8..60,400&display=swap">'
        f'<link rel="icon" type="image/png" href="assets/favicon.png"><link rel="apple-touch-icon" href="assets/apple-touch-icon.png"><link rel="stylesheet" href="assets/htx.css"><link rel="stylesheet" href="assets/editorial.css"><script src="assets/view3d.js"></script><script src="assets/lang.js" defer></script><script src="assets/tips.js" defer></script>')
ARROW = ('<svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><path d="M3 8h10M9 4l4 4-4 4" fill="none" '
         'stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>')
LINK_ICON = ('<svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true"><path d="M10 14a5 5 0 0 0 7 0l3-3a5 5 0 0 0-7-7l-1 1'
             'M14 10a5 5 0 0 0-7 0l-3 3a5 5 0 0 0 7 7l1-1" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg>')


def nav_links(active):
    """The links in sitenav.LINKS. The brief also has a button in the wide header, so its link shows only on narrow screens."""
    out = []
    for href, label, lang in LINKS:
        cls = "nav-brief" if href == "brief.html" else ""
        attrs = (f' class="{cls}"' if cls else "") + (f' lang="{lang}"' if lang else "") + (" aria-current=page" if href == f"{active}.html" else "")
        out.append(f'<a href="{href}"{attrs}>{label}</a>')
    return "".join(out)


def header(active):
    return (f'<a class="skip" href="#main">Skip to content</a>'
            f'<header class="site-head" lang="en"><div class="wrap head-row">'
            f'<a class="brand notranslate" href="index.html"><img src="assets/htxsewer.png" alt="HTXSewer" width="163" height="30">'
            f'<span class="tag">Sewer<br>follow-through</span></a>'
            f'<nav class="site-nav" aria-label="Main">{nav_links(active)}</nav>'
            f'<a class="lang notranslate" lang="es" href="#" data-lang-toggle aria-label="Español" title="Español">\U0001F1EA\U0001F1F8</a>'
            f'<a class="btn btn-sm" href="brief.html">Read the brief {ARROW}</a>'
            f'</div></header>')


FOOTER = (f'<footer class="site-foot"><div class="wrap foot-row">'
          f'<p class="receipt">{LINK_ICON} Every figure links back to the city report and page.</p>'
          f'<p>Sources: Houston Public Works consent decree reports, City of Houston GIS, US Census, NOAA, TCEQ and USGS. '
          f'<a href="methods.html">Methods and limits</a> · <a href="{REPO}">Data and code</a> · <a href="brief.html">Printable brief</a></p>'
          f'<p class="fine">An independent public-records project, not affiliated with the City of Houston.</p>'
          f'</div></footer>')

HEADISH = re.compile(r"^(?:\s*(?:<!doctype[^>]*>|<html[^>]*>|<head>|<meta[^>]*>|<title>.*?</title>|<link[^>]*>|"
                     r"<script[^>]*>.*?</script>|<style[^>]*>.*?</style>|<!--.*?-->))*", re.I | re.S)


def apply(html, active, full=False):
    """Add the shared head links, header, main landmark and footer. full=True leaves the width to the page."""
    html = re.sub(r"<!--htx:\w+-->.*?<!--/htx-->", "", html, flags=re.S)
    head = f"<!--htx:head-->{HEAD}<!--/htx-->"
    top = (f'<!--htx:top-->{header(active)}'
           f'<main id="main" class="{"full" if full else "page"}"><!--/htx-->')
    foot = f"<!--htx:foot--></main>{FOOTER}<!--/htx-->"
    m = re.search(r"<body[^>]*>", html)
    if m:
        body = m.group(0)
        new = re.sub(r'\sclass="([^"]*)"', lambda c: f' class="{c.group(1)} htx"' if "htx" not in c.group(1) else c.group(0), body) \
            if "class=" in body else body[:-1] + ' class="htx">'
        html = html[:m.start()] + new + top + html[m.end():]
    else:
        at = HEADISH.match(html).end()
        html = html[:at] + '<body class="htx">' + top + html[at:]
    # shared styles go first in the head, so each page's own styles can override them
    c = re.search(r"<meta charset[^>]*>|<head>", html, re.I)
    at = c.end() if c and c.start() < html.find('<body class="') else 0
    html = html[:at] + head + html[at:]
    return html.replace("</body>", foot + "</body>", 1) if "</body>" in html else html + foot + "</body>"


if __name__ == "__main__":
    for path, page in zip(sys.argv[1::2], sys.argv[2::2]):
        p = Path(path)
        p.write_text(apply(p.read_text(encoding="utf-8"), page), encoding="utf-8")
        print("shell applied to", path)
