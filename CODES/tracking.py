from flask import Flask, render_template_string, request

app = Flask(__name__)

@app.route('/', methods=['GET', 'POST'])
def home():
    lat, lon, radius = 18.5204, 73.8567, 1000  # Default coordinates (Pune, Maharashtra) and radius
    if request.method == 'POST':
        lat = float(request.form['lat'])
        lon = float(request.form['lon'])
        radius = float(request.form['radius'])

    return render_template_string('''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Geofence with Leaflet</title>
        <meta charset="utf-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <link rel="stylesheet" href="https://unpkg.com/leaflet@1.7.1/dist/leaflet.css" />
        <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/leaflet-draw/1.0.4/leaflet.draw.css"/>
        <style>
            #mapid { height: 100vh; }
        </style>
    </head>
    <body>
        <form method="POST">
            Latitude: <input type="text" name="lat" value="{{ lat }}"><br>
            Longitude: <input type="text" name="lon" value="{{ lon }}"><br>
            Radius (meters): <input type="text" name="radius" value="{{ radius }}"><br>
            <input type="submit" value="Draw Geofence">
        </form>
        <div id="mapid"></div>

        <script src="https://unpkg.com/leaflet@1.7.1/dist/leaflet.js"></script>
        <script src="https://cdnjs.cloudflare.com/ajax/libs/leaflet-draw/1.0.4/leaflet.draw.js"></script>
        <script>
            var lat = {{ lat }};
            var lon = {{ lon }};
            var radius = {{ radius }};
            var deviceMarker;

            // Initialize the map and set its view
            var map = L.map('mapid').setView([lat, lon], 10);  

            // Load and display tile layer on the map
            L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
                maxZoom: 19,
                attribution: '© OpenStreetMap contributors'
            }).addTo(map);

            // Add a circle (geofence) to the map
            var circle = L.circle([lat, lon], {radius: radius}).addTo(map);

            // Request user's location
            function getLocation() {
                if (navigator.geolocation) {
                    navigator.geolocation.getCurrentPosition(showPosition, showError);
                } else {
                    document.getElementById("location").innerHTML = "Geolocation is not supported by this browser.";
                }
            }

            // Show user's location on the map
            function showPosition(position) {
                var userLat = position.coords.latitude;
                var userLon = position.coords.longitude;

                // Remove the previous marker if it exists
                if (deviceMarker) {
                    map.removeLayer(deviceMarker);
                }

                deviceMarker = L.marker([userLat, userLon]).addTo(map);
                var distance = map.distance([lat, lon], [userLat, userLon]);
                if (distance <= radius) {
                    deviceMarker.bindPopup('Device is inside the geofence.').openPopup();
                } else {
                    deviceMarker.bindPopup('Device is outside the geofence.').openPopup();
                }

                // Center map on user's location
                map.setView([userLat, userLon], 14);
            }

            function showError(error) {
                switch(error.code) {
                    case error.PERMISSION_DENIED:
                        document.getElementById("location").innerHTML = "User denied the request for Geolocation.";
                        break;
                    case error.POSITION_UNAVAILABLE:
                        document.getElementById("location").innerHTML = "Location information is unavailable.";
                        break;
                    case error.TIMEOUT:
                        document.getElementById("location").innerHTML = "The request to get user location timed out.";
                        break;
                    case error.UNKNOWN_ERROR:
                        document.getElementById("location").innerHTML = "An unknown error occurred.";
                        break;
                }
            }

            // Request location on page load
            window.onload = function() {
                getLocation();
            }
        </script>
        <div id="location"></div>
    </body>
    </html>
    ''', lat=lat, lon=lon, radius=radius)

if __name__ == '__main__':
    app.run(debug=True)
