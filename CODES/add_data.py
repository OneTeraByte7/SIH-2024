import json
import random
from datetime import datetime, timedelta
from pymongo import MongoClient

# Function to generate random employee data
def generate_employee_data(employee_id):
    # Random latitude and longitude within a range (for example, around a specific city)
    latitude = 18.5204303 + random.uniform(-0.1, 0.1)
    longitude = 73.8567437 + random.uniform(-0.1, 0.1)
    
    # Randomly decide if the employee is in the geofence
    is_in_geofence = random.choice([True, False])
    
    # Random day and date
    day = random.choice(["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"])
    date = (datetime.now() + timedelta(days=random.randint(1, 365))).strftime("%Y-%m-%d")
    
    # Random check-in and check-out times
    check_in_time = (datetime.now() + timedelta(hours=random.randint(8, 10), minutes=random.randint(0, 59))).strftime("%H:%M:%S")
    check_out_time = (datetime.strptime(check_in_time, "%H:%M:%S") + timedelta(hours=random.randint(1, 8), minutes=random.randint(0, 59))).strftime("%H:%M:%S")
    
    return {
        "employee_id": employee_id,
        "location": {
            "latitude": round(latitude, 7),
            "longitude": round(longitude, 7)
        },
        "isInGeofence": is_in_geofence,
        "day": day,
        "date": date,
        "check_out_time": check_out_time,
        "check_in_time": check_in_time
    }

# MongoDB connection details
mongo_uri = "mongodb://localhost:27017"  # Replace with your MongoDB URI
database_name = "GPS"  # Replace with your database name
collection_name = "mark"  # Replace with your collection name

# Connect to MongoDB
client = MongoClient(mongo_uri)
db = client[database_name]
collection = db[collection_name]

# Generate data for 50 employees
employees_data = [generate_employee_data(f"{i:04d}") for i in range(2, 52)]  # Starting from 0002 to 0051

# Insert data into MongoDB collection
try:
    result = collection.insert_many(employees_data)
    print(f"Inserted {len(result.inserted_ids)} documents into the '{collection_name}' collection.")
except Exception as e:
    print(f"An error occurred while inserting data: {e}")

# Close the MongoDB connection
client.close()