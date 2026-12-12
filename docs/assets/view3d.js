/* "View in 3D" for any Leaflet map on the site.
   Call htx3d(map, {height, caption, describe}); height(layer) returns 0 to 1 and is scaled to the view after creating the map. A button appears on the map; clicking it
   loads CesiumJS (only then), opens a full-screen 3D view at the same place and copies what the map is showing:
   shaded areas become columns (height from opts.height), dots become points, outlines and the search ring stay.
   Without a Cesium ion token it uses the site's basemap on a flat globe. With window.HTX_ION_TOKEN set
   (assets/ion-token.js, written at deploy time) it adds Cesium's 3D buildings. */
(function () {
  const CESIUM = "https://cdn.jsdelivr.net/npm/cesium@1.147.0/Build/Cesium/";
  const BASEMAP = "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}";
  let loading = null;

  function loadCesium() {
    if (window.Cesium) return Promise.resolve(window.Cesium);
    if (loading) return loading;
    window.CESIUM_BASE_URL = CESIUM;
    loading = new Promise((ok, fail) => {
      const css = document.createElement("link");
      css.rel = "stylesheet"; css.href = CESIUM + "Widgets/widgets.css";
      document.head.appendChild(css);
      const tok = document.createElement("script");
      tok.src = "assets/ion-token.js"; // optional; a 404 is fine
      const js = document.createElement("script");
      js.src = CESIUM + "Cesium.js";
      js.onload = () => ok(window.Cesium);
      js.onerror = () => { loading = null; fail(new Error("3D library could not load")); };
      tok.onload = tok.onerror = () => document.head.appendChild(js);
      document.head.appendChild(tok);
    });
    return loading;
  }

  function webgl() {
    try { const c = document.createElement("canvas"); return !!(c.getContext("webgl2") || c.getContext("webgl")); } catch (e) { return false; }
  }

  function overlay(map, title, caption) {
    // the 3D view covers the 2D map in the same box; Leaflet must not see its mouse or touch events
    const box = document.createElement("div");
    box.className = "htx3d";
    box.setAttribute("role", "region");
    box.setAttribute("aria-label", title);
    box.innerHTML = `<div class="htx3d-bar"><span class="htx3d-cap"></span>
      <span class="htx3d-tools"><button type="button" class="htx3d-tilt" aria-pressed="false">Top down</button><button type="button" class="htx3d-close btn btn-sm">Back to 2D</button></span></div>
      <div class="htx3d-stage"><p class="htx3d-msg" role="status">Loading the 3D view</p></div>`;
    box.querySelector(".htx3d-cap").textContent = caption || title;
    L.DomEvent.disableClickPropagation(box);
    L.DomEvent.disableScrollPropagation(box);
    for (const t of ["pointerdown", "mousedown", "touchstart", "dblclick", "contextmenu", "keydown"]) L.DomEvent.on(box, t, L.DomEvent.stopPropagation);
    map.getContainer().appendChild(box);
    return box;
  }

  const color = (C, css, alpha) => {
    try { return C.Color.fromCssColorString(css || "#0d2a52").withAlpha(alpha); } catch (e) { return C.Color.GRAY.withAlpha(alpha); }
  };

  function rings(latlngs) {
    // Leaflet gives [ring], [outer, hole...] or [[outer, hole...], ...]; return [[outer, holes...], ...]
    if (!latlngs.length) return [];
    if (latlngs[0] && latlngs[0].lat !== undefined) return [[latlngs]];
    if (latlngs[0][0] && latlngs[0][0].lat !== undefined) return [latlngs];
    return latlngs;
  }

  function copyLayers(C, viewer, map, o, tallest) {
    const points = viewer.scene.primitives.add(new C.PointPrimitiveCollection());
    const flat = (ll) => C.Cartesian3.fromDegreesArray(ll.flatMap((p) => [p.lng, p.lat]));
    let n = 0;
    // With columns on the map, thousands of single dots bury them: keep dots in 2D unless there are only a few.
    let dots = 0;
    map.eachLayer((l) => { if (l instanceof L.CircleMarker && !(l instanceof L.Circle)) dots++; });
    const skipDots = !!o.height && dots > 300;
    map.eachLayer((l) => {
      if (l instanceof L.TileLayer || (l instanceof L.LayerGroup && !(l instanceof L.Path))) return;
      const opt = l.options || {};
      const describe = o.describe ? o.describe(l) : (l.getPopup && l.getPopup() ? l.getPopup().getContent() : null);
      const text = typeof describe === "function" ? describe(l) : describe;
      if (l instanceof L.Polygon) {
        const h = o.height ? Math.sqrt(Math.min(1, Math.max(0, +o.height(l) || 0))) * tallest : 0;
        const fill = opt.fill !== false && opt.fillOpacity !== 0;
        for (const [outer, ...holes] of rings(l.getLatLngs())) {
          if (!outer || outer.length < 3) continue;
          if (!fill) {
            viewer.entities.add({ polyline: { positions: flat([...outer, outer[0]]), width: opt.weight || 2, clampToGround: true,
              material: opt.dashArray ? new C.PolylineDashMaterialProperty({ color: color(C, opt.color, 1) }) : color(C, opt.color, 1) } });
            continue;
          }
          viewer.entities.add({
            name: o.title || "Area", description: text || undefined,
            polygon: {
              hierarchy: new C.PolygonHierarchy(flat(outer), holes.map((hh) => new C.PolygonHierarchy(flat(hh)))),
              material: color(C, opt.fillColor || opt.color, h ? (tallest < 1500 ? 0.45 : 0.92) : Math.max(opt.fillOpacity || 0.4, 0.35)),
              extrudedHeight: h || undefined, height: 0,
              outline: false,
            },
          });
          n++;
        }
      } else if (l instanceof L.Circle) {
        const c = l.getLatLng();
        viewer.entities.add({ position: C.Cartesian3.fromDegrees(c.lng, c.lat),
          ellipse: { semiMajorAxis: l.getRadius(), semiMinorAxis: l.getRadius(), material: color(C, opt.color, 0.08),
            outline: true, outlineColor: color(C, opt.color, 0.9), height: 0 } });
      } else if (l instanceof L.CircleMarker) {
        if (skipDots) return;
        const c = l.getLatLng();
        points.add({ position: C.Cartesian3.fromDegrees(c.lng, c.lat, 30), pixelSize: Math.max(5, (l.getRadius() || 3) * 1.6),
          color: color(C, opt.fillColor || opt.color, 0.95), outlineColor: C.Color.WHITE.withAlpha(0.7), outlineWidth: 1,
          disableDepthTestDistance: 2e5 });
        n++;
      } else if (l instanceof L.Marker) {
        const c = l.getLatLng(), icon = l.options.icon && l.options.icon.options;
        const label = icon && icon.html ? String(icon.html).replace(/<[^>]+>/g, "") : "";
        viewer.entities.add({ position: C.Cartesian3.fromDegrees(c.lng, c.lat, 60),
          point: { pixelSize: 22, color: color(C, "#0d2a52", 1), outlineColor: C.Color.WHITE, outlineWidth: 2, disableDepthTestDistance: Infinity },
          label: label ? { text: label, font: "600 12px IBM Plex Mono, monospace", fillColor: C.Color.WHITE, disableDepthTestDistance: Infinity,
            verticalOrigin: C.VerticalOrigin.CENTER, horizontalOrigin: C.HorizontalOrigin.CENTER } : undefined });
      }
    });
    return n;
  }

  async function open(map, o, trigger) {
    const box = overlay(map, o.title || "3D view", o.caption);
    const stage = box.querySelector(".htx3d-stage"), msg = box.querySelector(".htx3d-msg");
    let viewer = null, spin = null;
    const close = () => {
      if (spin) spin();
      if (viewer && !viewer.isDestroyed()) viewer.destroy();
      box.remove();
      box.removeEventListener("keydown", key);
      trigger && trigger.focus();
    };
    const key = (e) => { if (e.key === "Escape") close(); };
    box.addEventListener("keydown", key);
    box.querySelector(".htx3d-close").addEventListener("click", close);
    box.querySelector(".htx3d-close").focus();
    if (!webgl()) { msg.textContent = "This browser or device cannot show 3D maps. The 2D map has the same information."; return; }
    let C;
    try { C = await loadCesium(); } catch (e) { msg.textContent = "The 3D view could not load. Check your connection; the 2D map still works."; return; }
    if (!box.isConnected) return;
    const token = (window.HTX_ION_TOKEN || "").trim();
    if (token) C.Ion.defaultAccessToken = token;
    const el = document.createElement("div");
    el.className = "htx3d-globe";
    stage.appendChild(el);
    viewer = new C.Viewer(el, {
      baseLayer: new C.ImageryLayer(new C.UrlTemplateImageryProvider({ url: BASEMAP, maximumLevel: 16,
        credit: "Tiles © Esri, HERE, Garmin, © OpenStreetMap contributors" })),
      baseLayerPicker: false, geocoder: false, homeButton: false, sceneModePicker: false, navigationHelpButton: false,
      animation: false, timeline: false, fullscreenButton: false, selectionIndicator: false, infoBox: true,
      requestRenderMode: true, maximumRenderTimeChange: Infinity,
    });
    viewer.scene.globe.baseColor = C.Color.fromCssColorString("#e8edf3");
    viewer.scene.skyAtmosphere.show = true;
    viewer.scene.globe.depthTestAgainstTerrain = false;
    msg.remove();
    if (token) {
      try {
        const b = await C.createOsmBuildingsAsync();
        b.style = new C.Cesium3DTileStyle({ color: "color('#ffffff', 0.92)" });
        viewer.scene.primitives.add(b);
      } catch (e) { /* buildings are a bonus */ }
    }
    // camera: same centre as the 2D map, tilted, flying in
    const c = map.getCenter(), z = map.getZoom(), px = map.getSize().y;
    const range = Math.min(9e5, Math.max(1500, 156543.03 * Math.cos((c.lat * Math.PI) / 180) / 2 ** z * px * 1.25));
    copyLayers(C, viewer, map, o, Math.min(6000, Math.max(250, range * 0.06)));
    const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
    const target = C.Cartesian3.fromDegrees(c.lng, c.lat, 0);
    const tiltedView = (dur) => viewer.camera.flyToBoundingSphere(new C.BoundingSphere(target, range / 3),
      { offset: new C.HeadingPitchRange(C.Math.toRadians(-20), C.Math.toRadians(-42), range), duration: still ? 0 : dur });
    const topView = (dur) => viewer.camera.flyTo({ destination: C.Cartesian3.fromDegrees(c.lng, c.lat, range),
      orientation: { heading: 0, pitch: C.Math.toRadians(-90), roll: 0 }, duration: still ? 0 : dur });
    viewer.camera.setView({ destination: C.Cartesian3.fromDegrees(c.lng, c.lat, range * 3) });
    tiltedView(2.4);
    let tilted = true;
    box.querySelector(".htx3d-tilt").addEventListener("click", (e) => {
      viewer.camera.cancelFlight();
      tilted = !tilted; (tilted ? tiltedView : topView)(1.2);
      e.target.textContent = tilted ? "Top down" : "Tilted";
      e.target.setAttribute("aria-pressed", String(!tilted));
    });
    viewer.scene.requestRender();
  }

  window.htx3d = function (map, o = {}) {
    if (!window.L || !map) return;
    const Ctl = L.Control.extend({
      options: { position: "topright" },
      onAdd() {
        const b = L.DomUtil.create("button", "htx3d-btn");
        b.type = "button";
        b.innerHTML = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" aria-hidden="true"><path d="M12 2 3 7v10l9 5 9-5V7z"/><path d="M3 7l9 5 9-5M12 12v10"/></svg>View in 3D';
        L.DomEvent.disableClickPropagation(b);
        L.DomEvent.on(b, "click", (e) => { L.DomEvent.stop(e); open(map, typeof o === "function" ? o() : o, b); });
        return b;
      },
    });
    new Ctl().addTo(map);
  };
})();
