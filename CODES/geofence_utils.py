from pymongo import MongoClient

# MongoDB connection
client = MongoClient('mongodb://localhost:27017/')
db = client['GPS']
geofence_collection = db['geofence']

def get_geofence():
    # Fetch the latest geofence configuration
    latest_geofence = geofence_collection.find_one(sort=[('updated_at', -1)])
    if latest_geofence:
        return {
            'lat': latest_geofence['lat'],
            'lon': latest_geofence['lng'],  # Ensure this matches your MongoDB field
            'radius': latest_geofence['radius']
        }
    else:
        raise Exception("Geofence not configured")