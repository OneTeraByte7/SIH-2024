from flask import Flask, render_template_string, request, redirect, url_for, session
from geopy.distance import geodesic

app = Flask(__name__)
app.secret_key = 'your_secret_key'  # Use a strong secret key for session management

users = {'employee1': 'password1', 'employee2': 'password2'}  # Dummy users
active_devices = []  # List to store active devices and their locations

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        if username in users and users[username] == password:
            session['username'] = username
            return redirect(url_for('home'))
        else:
            return "Invalid credentials"
    return render_template_string('''
    <form method="POST">
        Username: <input type="text" name="username"><br>
        Password: <input type="password" name="password"><br>
        <input type="submit" value="Login">
    </form>
    ''')

@app.route('/logout')
def logout():
    session.pop('username', None)
    return redirect(url_for('login'))

@app.route('/', methods=['GET', 'POST'])
def home():
    if 'username' not in session:
        return redirect(url_for('login'))

    lat, lon, radius = 18.5204, 73.8567, 1000  # Default coordinates (Pune, Maharashtra) and radius
    if request.method == 'POST':
        lat = float(request.form['lat'])
        lon = float(request.form['lon'])
        radius = float(request.form['radius'])
        
        # Update device location
        device_location = {'username': session['username'], 'lat': lat, 'lon': lon}
        update_device_location(device_location)

    nearby_devices = get_nearby_devices(lat, lon, radius)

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
        <a href="{{ url_for('logout') }}">Logout</a>
        <div id="mapid"></div>

        <ul>
        {% for device in nearby_devices %}
            <li>{{ device['username'] }} is within geofence at ({{ device['lat'] }}, {{ device['lon'] }})</li>
        {% endfor %}
        </ul>

        <script src="https://unpkg.com/leaflet@1.7.1/dist/leaflet.js"></script>
        <script src="https://cdnjs.cloudflare.com/ajax/libs/leaflet-draw/1.0.4/leaflet.draw.js"></script>
        <script>
            var lat = {{ lat }};
            var lon = {{ lon }};
            var radius = {{ radius }};

            var map = L.map('mapid').setView([lat, lon], 10);
            L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
                maxZoom: 19,
                attribution: '© OpenStreetMap contributors'
            }).addTo(map);

            var circle = L.circle([lat, lon], {radius: radius}).addTo(map);
        </script>
    </body>
    </html>
    ''', lat=lat, lon=lon, radius=radius, nearby_devices=nearby_devices)

def update_device_location(device_location):
    for device in active_devices:
        if device['username'] == device_location['username']:
            device['lat'] = device_location['lat']
            device['lon'] = device_location['lon']
            return
    active_devices.append(device_location)

def get_nearby_devices(lat, lon, radius):
    nearby_devices = []
    for device in active_devices:
        distance = geodesic((lat, lon), (device['lat'], device['lon'])).meters
        if distance <= radius:
            nearby_devices.append(device)
    return nearby_devices

if __name__ == '__main__':
    app.run(debug=True)   
