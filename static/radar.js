/* Radar card for ski.vexoapp.ai (Ryan 12/20: "super good and not janky").
   Leaflet (self-hosted) + CARTO dark basemap + RainViewer past-radar frames, animated by fading pre-loaded layers
   (no flicker). Free RainViewer API: personal use, max zoom 7, 100 req/min/IP, so we keep 7 frames of 512 px tiles
   and only start when the card scrolls into view. If the API fails we fall back to the NWS Spokane (KOTX) loop. */
(function () {
  const PIN = [48.3796, -116.6327];               // Schweitzer summit
  const tz = {timeZone: 'America/Los_Angeles', hour: 'numeric', minute: '2-digit'};
  function el(t, c, txt) { const e = document.createElement(t); if (c) e.className = c; if (txt != null) e.textContent = txt; return e; }
  function fallback(box) {
    box.querySelector('.rd-map').replaceChildren();
    const img = el('img'); img.alt = 'NWS Spokane radar loop'; img.loading = 'lazy';
    img.src = 'https://radar.weather.gov/ridge/standard/KOTX_loop.gif'; img.className = 'rd-gif';
    box.querySelector('.rd-map').append(img);
    box.querySelector('.rd-ctl').hidden = true;
    box.querySelector('.rd-src').textContent = 'NWS Spokane radar loop (live radar feed unavailable)';
  }
  async function start(box) {
    const mapEl = box.querySelector('.rd-map');
    if (!window.L) return fallback(box);
    let meta;
    try { meta = await (await fetch('https://api.rainviewer.com/public/weather-maps.json', {cache: 'no-store'})).json(); }
    catch (e) { return fallback(box); }
    const frames = ((meta.radar || {}).past || []).slice(-7);
    if (!frames.length) return fallback(box);
    const map = L.map(mapEl, {center: [48.05, -117.0], zoom: 7, minZoom: 5, maxZoom: 8, zoomControl: false,
      scrollWheelZoom: false, attributionControl: true, fadeAnimation: true});
    L.control.zoom({position: 'topright'}).addTo(map);
    map.attributionControl.setPrefix(false);
    L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_nolabels/{z}/{x}/{y}{r}.png',
      {subdomains: 'abcd', maxZoom: 19, attribution: '© OpenStreetMap · © CARTO · Radar © RainViewer'}).addTo(map);
    map.createPane('labels'); map.getPane('labels').style.zIndex = 450; map.getPane('labels').style.pointerEvents = 'none';
    const layers = frames.map(f => L.tileLayer(meta.host + f.path + '/512/{z}/{x}/{y}/2/1_1.png',
      {tileSize: 512, zoomOffset: -1, maxNativeZoom: 7, maxZoom: 8, opacity: 0, zIndex: 300}).addTo(map));
    L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_only_labels/{z}/{x}/{y}{r}.png', {subdomains: 'abcd', pane: 'labels'}).addTo(map);
    const pin = L.divIcon({className: 'rd-pin', html: '<i></i><b>Schweitzer</b>', iconSize: [0, 0]});
    L.marker(PIN, {icon: pin, keyboard: false, interactive: false}).addTo(map);
    // tap/click to let the map take gestures; otherwise the page scrolls straight past it (no scroll traps on phones)
    map.dragging.disable(); map.touchZoom.disable();
    mapEl.addEventListener('click', () => { map.dragging.enable(); map.touchZoom.enable(); box.classList.add('live'); }, {once: true});

    const play = box.querySelector('.rd-play'), bar = box.querySelector('.rd-bar'), lab = box.querySelector('.rd-time');
    bar.max = frames.length - 1;
    let i = frames.length - 1, timer = null;
    function show(k) {
      layers.forEach((l, j) => l.setOpacity(j === k ? 0.78 : 0));
      i = k; bar.value = k;
      const t = new Date(frames[k].time * 1000), ago = Math.round((Date.now() - t) / 60000);
      lab.textContent = t.toLocaleTimeString('en-US', tz) + ' PT' + (k === frames.length - 1 ? ' · latest' : ' · ' + ago + ' min ago');
    }
    function step() { show((i + 1) % frames.length); timer = setTimeout(step, i === frames.length - 1 ? 1600 : 550); }
    function toggle(on) { clearTimeout(timer); timer = null; play.classList.toggle('on', on); play.setAttribute('aria-label', on ? 'Pause' : 'Play'); if (on) step(); }
    play.addEventListener('click', () => toggle(!timer));
    bar.addEventListener('input', () => { toggle(false); show(+bar.value); });
    show(i);
    // start animating once the first frame's tiles are in, so it never plays over blank tiles
    let started = false; const go = () => { if (!started) { started = true; toggle(true); } };
    layers[layers.length - 1].once('load', go); setTimeout(go, 2500);
  }
  window.initRadar = function (box) {
    if (!box) return;
    const io = 'IntersectionObserver' in window ? new IntersectionObserver(es => { if (es.some(e => e.isIntersecting)) { io.disconnect(); start(box); } }, {rootMargin: '200px'}) : null;
    io ? io.observe(box) : start(box);
  };
})();
