from geopy.distance import geodesic

def is_device_inside_geofence(device_location, geofence_center, radius):
    """
    Function to check if a device is inside the geofence.
    :param device_location: tuple (lat, lon) of the device
    :param geofence_center: tuple (lat, lon) of the geofence center
    :param radius: radius of the geofence in meters
    :return: True if the device is inside the geofence, otherwise False
    """
    distance = geodesic(device_location, geofence_center).meters
    return distance <= radius

# Example usage:
device_location = (18.5304, 73.8567)  # Example device location
geofence_center = (18.5204, 73.8567)
radius = 1000  # in meters

if is_device_inside_geofence(device_location, geofence_center, radius):
    print("The device is inside the geofence.")
else:
    print("The device is outside the geofence.")
