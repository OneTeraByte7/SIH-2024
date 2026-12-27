document.addEventListener("DOMContentLoaded", () => {
    const date = new Date();
    const shortDate = document.querySelector("#current-date");
    const largeDate = document.querySelector("#large-date");
    if (shortDate) shortDate.textContent = date.toLocaleDateString(undefined, { weekday: "short", month: "short", day: "numeric", timeZone: "UTC" });
    if (largeDate) largeDate.textContent = date.toLocaleDateString(undefined, { weekday: "long", month: "long", day: "numeric", timeZone: "UTC" });

    const attendance = document.querySelector("[data-attendance]");
    if (!attendance) return;

    const message = attendance.querySelector("[data-attendance-message]");
    const buttons = attendance.querySelectorAll("[data-action]");
    buttons.forEach((button) => {
        button.addEventListener("click", () => {
            if (!navigator.geolocation) {
                message.textContent = "This browser does not provide location services.";
                message.className = "inline-status error";
                return;
            }

            button.disabled = true;
            message.textContent = "Requesting your device location…";
            message.className = "inline-status";
            navigator.geolocation.getCurrentPosition(async (position) => {
                try {
                    const response = await fetch(`/api/attendance/${button.dataset.action}`, {
                        method: "POST",
                        headers: {
                            "Content-Type": "application/json",
                            "X-CSRF-Token": document.querySelector('meta[name="csrf-token"]').content,
                        },
                        body: JSON.stringify({
                            latitude: position.coords.latitude,
                            longitude: position.coords.longitude,
                        }),
                    });
                    const result = await response.json();
                    message.textContent = result.message;
                    message.className = `inline-status ${result.ok ? "success" : "error"}`;
                    if (result.ok) window.location.reload();
                    else button.disabled = false;
                } catch (_error) {
                    message.textContent = "Could not reach the attendance service. Try again.";
                    message.className = "inline-status error";
                    button.disabled = false;
                }
            }, (error) => {
                const reason = error.code === error.PERMISSION_DENIED
                    ? "Location permission was denied. Allow location access and try again."
                    : error.code === error.TIMEOUT
                        ? "The location request timed out. Try again."
                        : "Your device location is unavailable.";
                message.textContent = reason;
                message.className = "inline-status error";
                button.disabled = false;
            }, { enableHighAccuracy: true, timeout: 15000, maximumAge: 0 });
        });
    });
});