from flask import Flask, render_template_string, request, jsonify
from pymongo import MongoClient
from datetime import datetime
from geofence_utils import get_geofence  # Import the geofence utility

app = Flask(__name__)

# MongoDB client setup
client = MongoClient('mongodb://localhost:27017/')

# Databases and collections
attendance_db = client['attendance_db']
register_collection = attendance_db['Register']

gps_db = client['GPS']
attendance_collection = gps_db['mark']

@app.route('/geofence', methods=['GET'])
def fetch_geofence():
    try:
        geofence = get_geofence()  # Fetch geofence from MongoDB
        return jsonify(geofence)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/', methods=['GET', 'POST'])
def home():
    employee_id = None
    message = ""
    show_map = False
    if request.method == 'POST':
        employee_id = request.form['employee_id']

        # Check if employee ID exists in the mark collection
        employee = attendance_collection.find_one({'employee_id': employee_id})
        if employee:
            show_map = True
        else:
            message = "Employee ID not found"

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
                font-family: Arial, sans-serif;
            }
            form {
                margin: 20px;
                background-color: #1e1e1e;
                padding: 20px;
                border-radius: 10px;
                box-shadow: 0 0 20px rgba(0,0,0,0.5);
            }
            input[type="text"], input[type="submit"] {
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
            input[type="submit"] {
                background-color: #6200ea;
                color: #ffffff;
                cursor: pointer;
                transition: background-color 0.3s;
            }
            input[type="submit"]:hover {
                background-color: #3700b3;
            }
            #mapid {
                height: calc(100vh - 120px);
                margin: 20px;
                border-radius: 10px;
                box-shadow: 0 0 20px rgba(0,0,0,0.5);
                display: none;
            }
            #message {
                color: red;
            }
        </style>
    </head>
    <body>
        <form method="POST">
            <label for="employee_id">Employee ID:</label>
            <input type="text" id="employee_id" name="employee_id" required><br>
            <input type="submit" value="Submit">
        </form>
        <div id="mapid"></div>
        <div id="message">{{ message }}</div>

        <script src="https://unpkg.com/leaflet@1.7.1/dist/leaflet.js"></script>
        <script>
            {% if employee_id and show_map %}
            var employee_id = "{{ employee_id }}";
            document.getElementById('mapid').style.display = 'block';

            // Fetch geofence coordinates and radius from the server
            fetch('/geofence')
                .then(response => response.json())
                .then(geofence => {
                    var lat = geofence.lat;
                    var lon = geofence.lon;
                    var radius = geofence.radius;

                    // Initialize the map and set its view
                    var map = L.map('mapid').setView([lat, lon], 10);  
                    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
                        maxZoom: 19
                    }).addTo(map);

                    // Add a circle (geofence) to the map
                    var circle = L.circle([lat, lon], {radius: radius, color: '#6200ea'}).addTo(map);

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

                        // Add a marker for user's location
                        var marker = L.marker([userLat, userLon], {icon: L.icon({
                            iconUrl: 'https://unpkg.com/leaflet@1.7.1/dist/images/marker-icon.png',
                            shadowUrl: 'https://unpkg.com/leaflet@1.7.1/dist/images/marker-shadow.png',
                            iconSize: [25, 41],
                            iconAnchor: [12, 41],
                            popupAnchor: [1, -34],
                            shadowSize: [41, 41]
                        })}).addTo(map);

                        var distance = map.distance([lat, lon], [userLat, userLon]);
                        var isInGeofence = distance <= radius;

                        // Show the geofence status
                        var status = isInGeofence ? "You are inside the geofence." : "You are outside the geofence.";
                        marker.bindPopup(status).openPopup();
                        document.getElementById("location").innerHTML = status;

                        // Mark attendance if inside the geofence
                        if (isInGeofence) {
                            markAttendance(userLat, userLon, isInGeofence);
                        }
                    }

                    function markAttendance(userLat, userLon, isInGeofence) {
                        var xhr = new XMLHttpRequest();
                        xhr.open("POST", "/mark_attendance", true);
                        xhr.setRequestHeader("Content-Type", "application/json");
                        xhr.onreadystatechange = function () {
                            if (xhr.readyState === 4 && xhr.status === 200) {
                                var response = JSON.parse(xhr.responseText);
                                console.log(response);
                            }
                        };
                        var data = JSON.stringify({
                            "employee_id": employee_id,
                            "latitude": userLat,
                            "longitude": userLon,
                            "timestamp": new Date().toISOString(),
                            "isInGeofence": isInGeofence
                        });
                        xhr.send(data);
                    }

                    function showError(error) {
                        var locationDiv = document.getElementById("location");
                        switch(error.code) {
                            case error.PERMISSION_DENIED:
                                locationDiv.innerHTML = "User denied the request for Geolocation.";
                                break;
                            case error.POSITION_UNAVAILABLE:
                                locationDiv.innerHTML = "Location information is unavailable.";
                                break;
                            case error.TIMEOUT:
                                locationDiv.innerHTML = "The request to get user location timed out.";
                                break;
                            case error.UNKNOWN_ERROR:
                                locationDiv.innerHTML = "An unknown error occurred.";
                                break;
                        }
                    }

                    // Request location after submitting employee_id
                    getLocation();
                });
            {% endif %}
        </script>
        <div id="location"></div>
    </body>
    </html>
    ''', employee_id=employee_id, message=message, show_map=show_map)

@app.route('/mark_attendance', methods=['POST'])
def mark_attendance():
    data = request.get_json()
    employee_id = data.get('employee_id')
    latitude = data.get('latitude')
    longitude = data.get('longitude')
    isInGeofence = data.get('isInGeofence')
    timestamp = datetime.now()

    # Check if employee ID exists in the register collection of attendance_db
    employee = register_collection.find_one({'employee_id': employee_id})
    if employee:
        # Check if there's an existing attendance record for the day in the mark collection
        existing_record = attendance_collection.find_one({'employee_id': employee_id, 'date': timestamp.strftime('%Y-%m-%d')})
        if existing_record:
            # Update the check-out time if the record exists
            result = attendance_collection.update_one(
                {'_id': existing_record['_id']},
                {'$set': {'check_out_time': timestamp.strftime('%H:%M:%S')}}
            )
            if result.modified_count > 0:
                return jsonify({"message": "Check-out time marked successfully"})
            else:
                return jsonify({"message": "Failed to mark check-out time"}), 500
        else:
            # Insert a new check-in record if no existing record is found
            attendance_record = {
                'employee_id': employee_id,
                'location': {
                    'latitude': latitude,
                    'longitude': longitude
                },
                'isInGeofence': isInGeofence,
                'day': timestamp.strftime('%A'),
                'date': timestamp.strftime('%Y-%m-%d'),
                'check_in_time': timestamp.strftime('%H:%M:%S'),
                'check_out_time': None  # Initially, check-out time is null
            }

            result = attendance_collection.insert_one(attendance_record)
            if result.acknowledged:
                return jsonify({"message": "Check-in time marked successfully"})
            else:
                return jsonify({"message": "Failed to mark check-in time"}), 500
    else:
        return jsonify({"message": "Employee ID not found"}), 404

if __name__ == '__main__':
    app.run(debug=True)