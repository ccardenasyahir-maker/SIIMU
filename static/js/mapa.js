// Mapa de SIIMU: incidencias como pins de color por departamento.
// Si hay filtros en la pagina (solo admin), se pueden buscar incidencias.
const CENTRO_EL_PROGRESO = [15.4019, -87.7958];
const ROL = document.body.dataset.rol;
const ENLACES = {
    admin: ["/actividad/", "Ver reportes"],
    inspector: ["/actividad/", "Ver reportes"],
    empleado: ["/actividad/", "Ver reportes"],
};

// El control de zoom va a la derecha: la lupa del admin ocupa la esquina izquierda
const mapa = L.map("mapa", { zoomControl: false }).setView(CENTRO_EL_PROGRESO, 15);
L.control.zoom({ position: "topright" }).addTo(mapa);
L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
}).addTo(mapa);
const capa = L.layerGroup().addTo(mapa);
let incidencias = [];

function escapar(texto) {
    const d = document.createElement("div");
    d.textContent = texto ?? "";
    return d.innerHTML;
}

function iconoPin(color) {
    return L.divIcon({
        className: "pin", iconSize: [30, 40], iconAnchor: [15, 38], popupAnchor: [0, -34],
        html: `<svg width="30" height="40" viewBox="0 0 30 40"><path d="M15 2C8 2 3 7.5 3 14c0 9 12 24 12 24s12-15 12-24C27 7.5 22 2 15 2z" fill="#fff" stroke="${color}" stroke-width="3"/><circle cx="15" cy="14" r="5" fill="none" stroke="${color}" stroke-width="3"/></svg>`,
    });
}

// Globo al tocar un pin. Muestra la actividad y el resumen de reportes vinculados.
function fichaHTML(i) {
    const filas = [["Actividad", i.id], ["Categoría", i.tipo], ["Zona", i.zona], ["Fecha", i.fecha], ["Estado", i.estado]];
    if (i.prioridad) filas.push(["Prioridad", i.prioridad]);
    if (i.inspector && i.inspector !== "Sin asignar") filas.push(["Inspector", i.inspector]);
    if (i.referencia) filas.push(["Referencia", i.referencia]);
    if (i.detalles) filas.push(["Detalles", i.detalles]);
    if (i.conteos) {
        const c = i.conteos;
        filas.push(["Reportes", `Denuncias: ${c.denuncias} · Incidencias: ${c.incidencias} · Órdenes: ${c.ordenes} · Auditorías: ${c.auditorias}`]);
    }
    const dl = filas.map(([k, v]) => `<dt>${k}</dt><dd>${escapar(v)}</dd>`).join("");
    const e = ENLACES[ROL];
    const enlace = e ? `<p style="margin:10px 0 0"><a class="btn" style="padding:7px 16px" href="${e[0]}${encodeURIComponent(i.id)}">${e[1]}</a></p>` : "";
    const foto = i.foto ? `<img src="${i.foto}" alt="Foto de la incidencia" style="width:100%;max-height:110px;object-fit:cover;border-radius:8px;margin-top:8px">` : "";
    return `<div class="ficha"><div class="depto" style="background:${escapar(i.color)}"></div>
            <h3>${escapar(i.depto)}</h3><dl>${dl}</dl>${foto}${enlace}</div>`;
}

function valor(id) { const e = document.getElementById(id); return e ? e.value.trim().toLowerCase() : ""; }

function pintar() {
    capa.clearLayers();
    const zona = valor("f-zona"), depto = valor("f-depto"), insp = valor("f-inspector"),
          estado = valor("f-estado"), fecha = valor("f-fecha");
    const visibles = incidencias.filter((i) =>
        (!zona || i.zona.toLowerCase().includes(zona)) &&
        (!depto || i.depto.toLowerCase() === depto) &&
        (!insp || (i.inspector || "").toLowerCase() === insp) &&
        (!estado || i.estado.toLowerCase() === estado) &&
        (!fecha || i.fecha_iso === fecha));
    visibles.forEach((i) => L.marker([i.lat, i.lng], { icon: iconoPin(i.color) }).addTo(capa).bindPopup(fichaHTML(i), { maxWidth: 240, maxHeight: Math.max(160, mapa.getSize().y - 100) }));
    const conteo = document.getElementById("conteo");
    if (conteo) conteo.textContent = `${visibles.length} de ${incidencias.length} incidencias`;
}

fetch("/api/incidencias").then((r) => r.json()).then((lista) => { incidencias = lista; pintar(); });

document.querySelectorAll(".filtros input, .filtros select").forEach((e) => e.addEventListener("input", pintar));
const limpiar = document.getElementById("limpiar");
if (limpiar) limpiar.addEventListener("click", () => {
    document.querySelectorAll(".filtros input, .filtros select").forEach((e) => (e.value = ""));
    pintar();
});

// Panel de busqueda del admin (la lupa sobre el mapa)
const lupa = document.getElementById("abrir-filtros"), panel = document.getElementById("panel-filtros");
if (lupa) {
    const alternar = (abrir) => { panel.hidden = !abrir; lupa.setAttribute("aria-expanded", abrir); };
    lupa.addEventListener("click", () => alternar(panel.hidden));
    document.addEventListener("keydown", (e) => { if (e.key === "Escape") alternar(false); });
}

// Los avisos desaparecen solos (o al tocarlos)
document.querySelectorAll(".aviso").forEach((a) => {
    a.addEventListener("click", () => a.remove());
    setTimeout(() => a.remove(), 5000);
});
