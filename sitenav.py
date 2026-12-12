"""The one top navigation bar every page shares. Builders call nav("check.html") to mark the current page."""
from html import escape

LINKS = [
    ("index.html", "Overview", ""),
    ("city.html", "Citywide Map", ""),
    ("check.html", "Check My Block", ""),
    ("act.html", "Take Action", ""),
    ("toolkit.html", "Toolkit", ""),
    ("brief.html", "1-Page Brief", ""),
    ("methods.html", "Methods", ""),
    ("resumen.html", "Español", "es"),
]

STYLE = (
    "<style>"
    ".sitenav{container-type:inline-size;position:sticky;top:0;z-index:1001;background:#1a1a17;border-radius:6px;margin:0 0 16px;"
    "font:13px/1.2 system-ui,sans-serif;display:flex;align-items:center;gap:18px;padding:0 14px;min-height:44px}"
    ".sitenav .sitenav-brand{flex:none;color:#f3efe6;font:600 12px ui-monospace,monospace;letter-spacing:.04em;text-decoration:none;white-space:nowrap}"
    ".sitenav .sitenav-brand b{color:#ffe08a}"
    ".sitenav ul{display:flex;gap:16px;list-style:none;margin:0;padding:0;overflow-x:auto;white-space:nowrap;scrollbar-width:thin}"
    ".sitenav li{margin:0}"
    ".sitenav ul a{display:block;padding:14px 0 12px;color:#d9d3c5;text-decoration:none;border-bottom:2px solid transparent}"
    ".sitenav ul a:hover{color:#fff}"
    ".sitenav ul a[aria-current=page]{color:#fff;border-bottom-color:#ffe08a}"
    ".sitenav a:focus-visible{outline:2px solid #ffe08a;outline-offset:2px}"
    # Drop the wordmark when the bar itself is too narrow for it and all eight links (pages differ in width).
    "@container (max-width:980px){.sitenav .sitenav-brand{display:none}}"
    "@media print{.sitenav{display:none!important}}"
    "</style>"
)


def nav(current, bare=False):
    """Style plus nav markup. bare=True drops the rounded-bar background, for a page whose own header supplies it."""
    items = "".join(
        f"<li><a href='{href}'{f' lang={lang}' if lang else ''}{' aria-current=page' if href == current else ''}>{escape(label)}</a></li>"
        for href, label, lang in LINKS
    )
    cls = "sitenav sitenav-bare" if bare else "sitenav"
    extra = "<style>.sitenav-bare{position:static;background:none;margin:0;padding:0;border-radius:0;flex:1;justify-content:space-between}</style>" if bare else ""
    return (STYLE + extra + f"<nav class='{cls}' aria-label='Site'>"
            "<a class='sitenav-brand' href='index.html'>HOUSTON SEWER <b>FOLLOW-THROUGH</b></a>"
            f"<ul>{items}</ul></nav>")
