from flask import Flask, render_template_string, request, redirect, url_for

app = Flask(__name__)

@app.route('/')
def landing():
    return render_template_string('''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Welcome to GeoScape</title>
        <meta charset="utf-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <style>
            @import url('https://fonts.googleapis.com/css2?family=Great+Vibes&display=swap');
            body {
                background-image: url('https://removal.ai/wp-content/uploads/2021/05/image11.png');  /* Replace with your space image URL */
                background-size: cover;
                background-position: center;
                color: #000000;
                font-family: 'Great Vibes', cursive;
                display: flex;
                align-items: center;
                justify-content: center;
                height: 100vh;
                margin: 0;
                overflow: hidden;
            }
            #welcome-text {
                text-align: center;
                animation: slideUp 2s ease-in-out;
            }
            #welcome-text h1 {
                font-size: 4em;
                margin: 0;
            }
            #welcome-text p {
                font-size: 2em;
                margin: 10px 0 0;
            }
            @keyframes slideUp {
                0% { transform: translateY(100%); }
                100% { transform: translateY(0); }
            }
        </style>
    </head>
    <body>
        <div id="welcome-text" tabindex="0">
            <h1>Welcome to Geofence</h1>
            <p>Where Technology meets Innovation</p>
        </div>
        <script>
            document.addEventListener('click', function() {
                window.location.href = "{{ url_for('main') }}";
            });
            document.addEventListener('keydown', function(event) {
                if (event.key === 'Enter') {
                    window.location.href = "{{ url_for('main') }}";
                }
            });
        </script>
    </body>
    </html>
    ''')

@app.route('/main', methods=['GET', 'POST'])
def main():
    lat, lon, radius = None, None, None  # Initial values set to None
    show_geofence = False
    if request.method == 'POST':
        if 'default' in request.form:
            lat = 18.639617323686636
            lon = 73.77041417425636
            radius = 500
            show_geofence = True
        else:
            lat = float(request.form['lat'])
            lon = float(request.form['lon'])
            radius = float(request.form['radius'])
            show_geofence = True

    return render_template_string('''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Geofence with Leaflet</title>
        <meta charset="utf-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <link rel="stylesheet" href="https://unpkg.com/leaflet@1.7.1/dist/leaflet.css" />
        <style>
            body {
                background-color: #121212;
                color: #ffffff;
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            }
            form {
                margin: 20px;
                background-color: #1e1e1e;
                padding: 20px;
                border-radius: 10px;
                box-shadow: 0 0 20px rgba(0,0,0,0.5);
            }
            input[type="text"], input[type="submit"], button {
                padding: 10px;
                margin: 10px 0;
                border: none;
                border-radius: 5px;
            }
            input[type="text"] {
                width: calc(100% - 24px);
                background-color: #333333;
                color: #ffffff;
            }
            input[type="submit"], button {
                background-color: #6200ea;
                color: #ffffff;
                cursor: pointer;
                transition: background-color 0.3s;
            }
            input[type="submit"]:hover, button:hover {
                background-color: #3700b3;
            }
            #mapid {
                height: calc(100vh - 120px);
                margin: 20px;
                border-radius: 10px;
                box-shadow: 0 0 20px rgba(0,0,0,0.5);
            }
        </style>
    </head>
    <body>
        <form method="POST">
            <label for="lat">Latitude:</label>
            <input type="text" id="lat" name="lat" value=""><br>
            <label for="lon">Longitude:</label>
            <input type="text" id="lon" name="lon" value=""><br>
            <label for="radius">Radius (meters):</label>
            <input type="text" id="radius" name="radius" value=""><br>
            <input type="submit" value="Draw Geofence">
            <button type="submit" name="default">Default Geofence</button>
        </form>
        <div id="mapid"></div>

        <script src="https://unpkg.com/leaflet@1.7.1/dist/leaflet.js"></script>
        <script>
            {% if show_geofence %}
            var lat = {{ lat }};
            var lon = {{ lon }};
            var radius = {{ radius }};

            // Initialize the map and set its view
            var map = L.map('mapid').setView([lat, lon], 10);

            // Load and display tile layer on the map
            L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
                maxZoom: 19,
                attribution: '© OpenStreetMap contributors'
            }).addTo(map);

            // Add a circle (geofence) to the map
            var circle = L.circle([lat, lon], {radius: radius, color: '#6200ea'}).addTo(map);
            {% endif %}
        </script>
    </body>
    </html>
    ''', lat=lat, lon=lon, radius=radius, show_geofence=show_geofence)

if __name__ == '__main__':
    app.run(debug=True)
