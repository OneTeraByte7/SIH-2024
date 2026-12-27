from pymongo import MongoClient
from datetime import datetime
from flask import Flask, request, render_template_string

# MongoDB connection
client = MongoClient('mongodb://localhost:27017/')
db = client['GPS']
geofence_collection = db['geofence']

app = Flask(__name__)

@app.route('/')
def index():
    return render_template_string("""
    <html>
    <head>
        <style>
            body {
                background-color: #2e2e2e;
                color: #d4d4d4;
                font-family: Arial, sans-serif;
            }
            input {
                margin: 5px;
                padding: 10px;
                border: none;
                border-radius: 5px;
                background-color: #444;
                color: #d4d4d4;
            }
            button {
                padding: 10px 20px;
                border: none;
                border-radius: 5px;
                background-color: #5a5a5a;
                color: #d4d4d4;
                cursor: pointer;
            }
            button:hover {
                background-color: #737373;
            }
        </style>
    </head>
    <body>
        <h1>Set Geofence</h1>
        <form action="/set_geofence" method="post">
            <input type="text" name="lat" placeholder="Enter latitude"><br>
            <input type="text" name="lng" placeholder="Enter longitude"><br>
            <input type="text" name="radius" placeholder="Enter radius (in meters)"><br>
            <button type="submit">Set Geofence</button>
        </form>
    </body>
    </html>
    """)

@app.route('/set_geofence', methods=['POST'])
def set_geofence():
    lat = float(request.form['lat'])
    lng = float(request.form['lng'])
    radius = float(request.form['radius'])
    geofence_collection.insert_one({
        'lat': lat,
        'lng': lng,
        'radius': radius,
        'updated_at': datetime.now()
    })
    return "Geofence updated successfully!"

if __name__ == "__main__":
    app.run(debug=True)
