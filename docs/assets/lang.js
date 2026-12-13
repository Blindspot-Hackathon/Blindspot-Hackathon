/* Header language toggle. Pages are written in English. The Spain flag turns on Google's in-page translator, which
   translates in the browser (so it works on any host, localhost included) and stays on from page to page until
   the US flag turns it off. The Take Action page has its own Spanish text, so there the toggle switches that instead. */
(function () {
  const COOKIE = "googtrans";
  const isOn = () => /(?:^|;\s*)googtrans=\/en\/es/.test(document.cookie);
  const setCookie = (value, maxAge) => {
    // Google's script reads the cookie from the page's host and from its parent domain, so set and clear both
    const parts = location.hostname.split(".");
    const domains = ["", ...(parts.length > 1 ? ["." + parts.slice(-2).join("."), "." + location.hostname] : [])];
    for (const d of domains) document.cookie = `${COOKIE}=${value};path=/;max-age=${maxAge}${d ? ";domain=" + d : ""}`;
  };

  function startTranslator() {
    const host = document.createElement("div");
    host.id = "gt-host";
    host.hidden = true;
    document.body.appendChild(host);
    window.htxTranslateInit = () => {
      new google.translate.TranslateElement({ pageLanguage: "en", includedLanguages: "es", autoDisplay: false }, "gt-host");
    };
    const s = document.createElement("script");
    s.src = "https://translate.google.com/translate_a/element.js?cb=htxTranslateInit";
    s.onerror = () => { setCookie("", 0); wire(); };   // blocked or offline: fall back to English quietly
    document.head.appendChild(s);
    document.documentElement.classList.add("htx-es");
  }

  function wire() {
    const own = document.getElementById("lang");   // Take Action's built-in switch
    const ownEs = own && new URLSearchParams(location.search).get("lang") === "es";
    const spanish = own ? ownEs : isOn();
    for (const a of document.querySelectorAll("[data-lang-toggle]")) {
      a.textContent = spanish ? "\u{1F1FA}\u{1F1F8}" : "\u{1F1EA}\u{1F1F8}";   // US flag back to English, Spain flag for Spanish
      a.setAttribute("aria-label", spanish ? "English" : "Español");
      a.lang = spanish ? "en" : "es";
      a.classList.add("notranslate");
      if (own) {
        a.href = `${location.pathname}${ownEs ? "" : "?lang=es"}${location.hash}`;
        a.onclick = () => { if (ownEs) setCookie("", 0); else setCookie("/en/es", 60 * 60 * 24 * 30); };   // other pages follow
      } else {
        a.href = "#";
        a.title = spanish ? "English" : "Español (Google Translate)";
        a.onclick = (e) => {
          e.preventDefault();
          if (isOn()) setCookie("", 0); else setCookie("/en/es", 60 * 60 * 24 * 30);
          location.reload();
        };
      }
    }
  }

  function boot() {
    const own = document.getElementById("lang");
    if (own) {
      // Take Action has its own Spanish: use it instead of machine translation when Spanish is on
      if (isOn() && new URLSearchParams(location.search).get("lang") !== "es") {
        location.replace(`${location.pathname}?lang=es${location.hash}`);
        return;
      }
    } else if (isOn()) startTranslator();
    wire();
    watchFit();
  }
  // Translated labels run longer than English. If the header links no longer fit, they move to their own row.
  function fit() {
    const root = document.documentElement, nav = document.querySelector(".site-nav");
    if (!nav) return;
    root.classList.remove("nav-tight");
    const row = nav.parentElement;
    if (nav.scrollWidth > nav.clientWidth + 1 || row.scrollWidth > row.clientWidth + 1) root.classList.add("nav-tight");
    // in the swipe row, start with the current page's link in view
    const here = nav.querySelector("[aria-current=page]");
    if (here && nav.scrollWidth > nav.clientWidth) {
      const n = nav.getBoundingClientRect(), h = here.getBoundingClientRect();
      if (h.left < n.left || h.right > n.right - 24) nav.scrollLeft += h.left + h.width / 2 - (n.left + n.width / 2);
    }
  }
  function watchFit() {
    const nav = document.querySelector(".site-nav");
    if (!nav) return;
    let t;
    const soon = () => { clearTimeout(t); t = setTimeout(fit, 120); };
    new MutationObserver(soon).observe(nav, { subtree: true, characterData: true, childList: true });
    addEventListener("resize", soon);
    fit();
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot); else { boot(); }
  addEventListener("hashchange", wire);
})();
