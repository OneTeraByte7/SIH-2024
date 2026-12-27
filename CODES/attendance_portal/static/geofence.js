document.addEventListener("DOMContentLoaded", () => {
    const element = document.querySelector("#geofence-map");
    if (!element || !window.L) return;

    const latitudeInput = document.querySelector("#latitude");
    const longitudeInput = document.querySelector("#longitude");
    const radiusInput = document.querySelector("#radius_m");
    const initial = [Number(element.dataset.lat), Number(element.dataset.lon)];
    const map = L.map(element).setView(initial, 15);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        maxZoom: 19,
        attribution: "© OpenStreetMap contributors",
    }).addTo(map);
    let circle = L.circle(initial, {
        radius: Number(radiusInput.value || element.dataset.radius),
        color: "#d66b51",
        fillColor: "#e99a68",
        fillOpacity: 0.18,
        weight: 2,
    }).addTo(map);

    const updateCircle = () => {
        const lat = Number(latitudeInput.value);
        const lon = Number(longitudeInput.value);
        const radius = Number(radiusInput.value);
        if (!Number.isFinite(lat) || !Number.isFinite(lon) || !Number.isFinite(radius)) return;
        circle.setLatLng([lat, lon]).setRadius(radius);
        map.panTo([lat, lon]);
    };

    map.on("click", (event) => {
        latitudeInput.value = event.latlng.lat.toFixed(6);
        longitudeInput.value = event.latlng.lng.toFixed(6);
        updateCircle();
    });
    [latitudeInput, longitudeInput, radiusInput].forEach((input) => input.addEventListener("input", updateCircle));

    document.querySelector("#locate-site").addEventListener("click", () => {
        if (!navigator.geolocation) return;
        navigator.geolocation.getCurrentPosition((position) => {
            latitudeInput.value = position.coords.latitude.toFixed(6);
            longitudeInput.value = position.coords.longitude.toFixed(6);
            updateCircle();
        }, () => {}, { enableHighAccuracy: true, timeout: 15000 });
    });
});