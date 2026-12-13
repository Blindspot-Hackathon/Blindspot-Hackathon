/* Plain-language tooltips. The first time a hard term appears in the page text, it gets a dotted underline.
   Hover, keyboard focus or a tap shows a short definition. Escape or a tap elsewhere closes it.
   Links, buttons, headings, forms, maps and charts are left alone. */
(() => {
  const TERMS = [
    ["decree", /consent decrees?/i, "A legal agreement between Houston, the federal government and Texas, approved by a judge in 2021. It requires the city to fix its sewer system over 15 years.", "Un acuerdo legal entre Houston, el gobierno federal y Texas, aprobado por un juez en 2021. Obliga a la ciudad a arreglar su sistema de alcantarillado en 15 años."],
    ["overflow", /sewer overflows?|sanitary sewer overflows?|\boverflows?\b|\bSSOs?\b/i, "Sewage that spills out of the pipes before it reaches a treatment plant. It can come out of manholes, drains or backed-up lines.", "Aguas negras que se salen de las tuberías antes de llegar a una planta de tratamiento. Pueden salir por alcantarillas, desagües o tuberías tapadas."],
    ["station", /\b(?:lift|pump)[ -]stations?\b/i, "A pump that pushes sewage uphill through the pipes. If one fails or is overwhelmed, sewage can spill.", "Una bomba que empuja las aguas negras cuesta arriba por las tuberías. Si una falla o se satura, pueden derramarse aguas negras."],
    ["capacity", /\bcapacity areas?\b/i, "A part of the city where the pipes cannot carry the flow during heavy rain. The consent decree lists areas to fix.", "Una zona de la ciudad donde las tuberías no aguantan el caudal en lluvias fuertes. El decreto de consentimiento enumera zonas por arreglar."],
    ["area", /\b(?:pump-station|service) areas?\b/i, "The part of the city whose sewage flows to one pump station.", "La parte de la ciudad cuyas aguas negras llegan a una misma estación de bombeo."],
    ["geocode", /\bgeocod(?:er|ed|ing|e)\b/i, "Turning a street address into a spot on the map.", "Convertir una dirección en un punto en el mapa."],
    ["zero", /\b0 gallons\b|\bzero-gallon\b/i, "The city writes 0 when an overflow had already stopped when crews arrived, so the amount was never worked out. It is not a measurement of zero.", "La ciudad anota 0 cuando el derrame ya se había detenido al llegar el personal, así que nunca se calculó la cantidad. No es una medición de cero."],
    ["ecoli", /E\. coli/, "A bacteria found in human and animal waste. High levels in water can mean waste got in.", "Una bacteria presente en desechos humanos y de animales. Niveles altos en el agua pueden indicar que entraron desechos."],
    ["random", /\brandom groups?\b/i, "We pick groups of other areas by chance and see how often they change as much as a finished project's area. If that is common, the change may be luck.", "Elegimos al azar grupos de otras zonas y vemos con qué frecuencia cambian tanto como la zona de un proyecto terminado. Si es común, el cambio puede ser casualidad."],
    ["wet", /\bwet days?\b/i, "A day with 0.5 inches or more of rain over that day and the two days before.", "Un día con 0.5 pulgadas o más de lluvia en ese día y los dos días anteriores."],
    ["private", /\bprivate (?:property|system)\b/i, "Sewer pipes on a homeowner's or business's land. The owner is generally responsible for repairs.", "Tuberías de alcantarillado en el terreno de un propietario o negocio. Por lo general, el dueño es responsable de repararlas."],
    ["ledger", /\bpromise ledger\b/i, "Our table of every numbered consent decree project and the dates the city listed for it, report by report.", "Nuestra tabla de cada proyecto numerado del decreto de consentimiento y las fechas que la ciudad anotó, informe por informe."],
    ["tceq", /\bTCEQ\b/, "Texas Commission on Environmental Quality, the state environmental agency.", "La Comisión de Calidad Ambiental de Texas, la agencia ambiental del estado."],
    ["noaa", /\bNOAA\b/, "The National Oceanic and Atmospheric Administration, the US weather agency.", "La Administración Nacional Oceánica y Atmosférica, la agencia del clima de EE. UU."],
    ["epa", /\bEPA\b/, "The US Environmental Protection Agency.", "La Agencia de Protección Ambiental de EE. UU."],
    ["bcw", /Bayou City Waterkeeper/, "A Houston nonprofit that watches over the city's bayous and water quality.", "Una organización sin fines de lucro de Houston que vigila los bayous y la calidad del agua de la ciudad."],
  ];
  const SKIP = "a,button,summary,code,pre,textarea,select,option,label,input,svg,script,style,noscript,h1,h2,header,footer,nav," +
    "#map,.leaflet-container,.marquee,.tip,.notranslate,[contenteditable],[aria-hidden=true],.noprint,.ed-bar,.toplist .rk";
  const used = new Set();
  const big = new RegExp(TERMS.map(t => "(" + t[1].source + ")").join("|"), "gi");

  // Spanish when the header toggle is on (Google's translator cookie) or the page asks for it
  const isEs = () => /(?:^|;\s*)googtrans=\/en\/es/.test(document.cookie) || new URLSearchParams(location.search).get("lang") === "es";
  const textOf = el => (isEs() && el.dataset.tipEs) || el.dataset.tip;

  let bubble, current;
  function ensureBubble() {
    if (bubble) return bubble;
    bubble = document.createElement("div");
    bubble.id = "tip-bubble"; bubble.setAttribute("role", "tooltip"); bubble.hidden = true;
    document.body.appendChild(bubble);
    return bubble;
  }
  function show(el) {
    const b = ensureBubble();
    current = el; b.textContent = textOf(el); b.hidden = false;
    el.setAttribute("aria-describedby", "tip-bubble");
    const r = el.getBoundingClientRect(), w = Math.min(300, innerWidth - 16);
    b.style.maxWidth = w + "px";
    const bw = b.offsetWidth, bh = b.offsetHeight;
    let left = Math.max(8, Math.min(innerWidth - bw - 8, r.left + r.width / 2 - bw / 2));
    let top = r.top - bh - 10;
    if (top < 8) top = r.bottom + 10;
    b.style.left = left + "px"; b.style.top = top + "px";
  }
  function hide() {
    if (bubble) bubble.hidden = true;
    if (current) current.removeAttribute("aria-describedby");
    current = null;
  }
  document.addEventListener("mouseover", e => { const t = e.target.closest?.("[data-tip]"); if (t) show(t); });
  document.addEventListener("mouseout", e => { if (e.target.closest?.("[data-tip]") && !(e.relatedTarget && e.relatedTarget.closest?.("[data-tip]"))) hide(); });
  document.addEventListener("focusin", e => { const t = e.target.closest?.("[data-tip]"); if (t) show(t); });
  document.addEventListener("focusout", e => { if (e.target.closest?.("[data-tip]")) hide(); });
  document.addEventListener("click", e => {
    const t = e.target.closest?.("[data-tip]");
    if (t) { current === t && !bubble.hidden ? hide() : show(t); } else hide();
  });
  document.addEventListener("keydown", e => { if (e.key === "Escape") hide(); });
  addEventListener("scroll", hide, { passive: true });

  function wrap(root) {
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, {
      acceptNode: n => !n.nodeValue.trim() || n.parentElement.closest(SKIP) ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT,
    });
    const nodes = []; while (walker.nextNode()) nodes.push(walker.currentNode);
    for (const node of nodes) {
      const text = node.nodeValue; big.lastIndex = 0;
      let m, last = 0, frag = null;
      while ((m = big.exec(text))) {
        const i = m.slice(1).findIndex(Boolean), [key, , tip, tipEs] = TERMS[i];
        if (used.has(key)) continue;
        used.add(key);
        frag ||= document.createDocumentFragment();
        frag.append(text.slice(last, m.index));
        const s = document.createElement("span");
        s.className = "tip"; s.tabIndex = 0; s.dataset.tip = tip; s.dataset.tipEs = tipEs; s.textContent = m[0];
        frag.append(s); last = m.index + m[0].length;
      }
      if (frag) { frag.append(text.slice(last)); node.replaceWith(frag); }
    }
  }
  function run() {
    const main = document.getElementById("main");
    if (main) wrap(main);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", run); else run();
  // pages that fill in text after load (Take Action, Check My Block, Toolkit)
  let timer;
  const main = () => document.getElementById("main");
  addEventListener("load", () => {
    const m = main(); if (!m) return;
    new MutationObserver(() => { clearTimeout(timer); timer = setTimeout(() => wrap(m), 300); }).observe(m, { childList: true, subtree: true });
  });
})();
