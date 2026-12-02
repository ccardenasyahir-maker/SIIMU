// Mini mapa para marcar un punto con un toque. Llena los campos lat y lng.
(function () {
    const CENTRO = [15.4019, -87.7958];
    const lat = document.getElementById("lat"), lng = document.getElementById("lng");
    const tiene = lat.value && lng.value;
    const mapa = L.map("mini").setView(tiene ? [lat.value, lng.value] : CENTRO, tiene ? 17 : 14);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        maxZoom: 19, attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
    }).addTo(mapa);
    let marcador = tiene ? L.marker([lat.value, lng.value]).addTo(mapa) : null;

    function poner(p) {
        lat.value = p.lat.toFixed(6); lng.value = p.lng.toFixed(6);
        if (marcador) marcador.setLatLng(p); else marcador = L.marker(p).addTo(mapa);
    }
    mapa.on("click", (e) => poner(e.latlng));
    // Si escriben las coordenadas a mano, el pin se mueve
    [lat, lng].forEach((c) => c.addEventListener("change", () => {
        const a = parseFloat(lat.value), b = parseFloat(lng.value);
        if (!isNaN(a) && !isNaN(b)) { poner(L.latLng(a, b)); mapa.setView([a, b]); }
    }));
})();
