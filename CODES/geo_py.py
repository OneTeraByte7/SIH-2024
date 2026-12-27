from geopy.distance import geodesic
from geopy.geocoders import Nominatim
from shapely.geometry import Point, Polygon

# Define geofence coordinates (example coordinates forming a rectangle)
geofence_coordinates = [(18.5, 73.4), (18.5, 73.5), (18.6, 73.5), (18.6, 73.4)]
geofence = Polygon(geofence_coordinates)

# Example employee data with their locations
employees = {
    'emp1': (18.55, 73.45),
    'emp2': (18.65, 73.45),
}

def mark_attendance(emp_id, location):
    point = Point(location)
    if geofence.contains(point):
        print(f"Attendance marked for {emp_id}.")
    else:
        print("Please be inside the geofence.")

# Mark attendance for each employee
geolocator = Nominatim(user_agent="attendance_marker")
for emp_id, location in employees.items():
    mark_attendance(emp_id, location)
