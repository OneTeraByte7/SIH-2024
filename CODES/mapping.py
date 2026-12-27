import folium

# Define coordinates for a sample location
latitude, longitude = 18.5204, 73.8567  # Pune, Maharashtra coordinates

# Create a map centered at the sample location
m = folium.Map(location=[latitude, longitude], zoom_start=12)

# Optionally, add a marker to the map
folium.Marker([latitude, longitude], popup='Pune, Maharashtra').add_to(m)

# Save the map to an HTML file
m.save('ola_map.html')

print("Map has been saved to 'ola_map.html'")
