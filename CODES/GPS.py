from flask import Flask, request, jsonify
from flask_cors import CORS
from pymongo import MongoClient
from dotenv import load_dotenv
import os
from datetime import datetime
from geopy.distance import geodesic

load_dotenv()

application = Flask(__name__)
application.config['YAML_AS_TEXT'] = True
application.debug = os.environ.get("FLASK_DEBUG", False)
CORS(application)

MONGO_URI = os.environ.get("MONGO_URI", "mongodb://localhost:27017/")
mongo_client = MongoClient(MONGO_URI, ssl=True)

# Ensure the environment variables are set and are valid strings
db_name = os.environ.get("GPS")
if not db_name:
    raise ValueError("The environment variable 'DB_NAME' is not set or is empty.")

collection_name = os.environ.get("mark")
if not collection_name:
    raise ValueError("The environment variable 'COLLECTION_NAME' is not set or is empty.")

db = mongo_client[db_name]
attendance_collection = db[collection_name]

# Define the geofence (latitude and longitude of the center and radius in meters)
GEOFENCE_CENTER = (18.646130, 73.788841)  # Your specified location
GEOFENCE_RADIUS = 1000  # 1 km

def is_within_geofence(lat, lon, center, radius):
    distance = geodesic((lat, lon), center).meters
    return distance <= radius

@application.route('/mark_attendance', methods=['POST'])
def mark_attendance():
    data = request.json
    name = data.get('name')
    latitude = data.get('latitude')
    longitude = data.get('longitude')
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    date = datetime.now().strftime('%Y-%m-%d')
    day = datetime.now().strftime('%A')

    if not name or latitude is None or longitude is None:
        return jsonify({"error": "Missing required fields"}), 400

    if not is_within_geofence(latitude, longitude, GEOFENCE_CENTER, GEOFENCE_RADIUS):
        return jsonify({"error": "You are outside the geofence"}), 400

    attendance_data = {
        "name": name,
        "latitude": latitude,
        "longitude": longitude,
        "timestamp": timestamp,
        "date": date,
        "day": day
    }

    attendance_collection.insert_one(attendance_data)
    return jsonify({"message": f"Attendance marked for {name} at {timestamp}"}), 200

@application.route('/')
def home():
    return "Secure, You are in GPI Backend !!"

if __name__ == "__main__":
    application.run()
