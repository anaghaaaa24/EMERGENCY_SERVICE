import osmnx as ox
import networkx as nx
import folium
import tkinter as tk
from tkinter import messagebox
from geopy.geocoders import Nominatim

# ----------------------------
# MAIN FUNCTION
# ----------------------------

def find_services():

    location_name = entry_location.get()

    if not location_name:
        messagebox.showerror("Error", "Enter a location")
        return

    try:
        geolocator = Nominatim(user_agent="emergency_app")
        location = geolocator.geocode(location_name)

        if location is None:
            messagebox.showerror("Error", "Location not found")
            return

        lat, lon = location.latitude, location.longitude

        # Download 5km road network
        G = ox.graph_from_point((lat, lon), dist=5000, network_type="drive")

        source_node = ox.distance.nearest_nodes(G, lon, lat)

        tags = {"amenity": ["hospital", "police", "fire_station"]}

        places = ox.features_from_point((lat, lon), tags=tags, dist=5000)

        if places.empty:
            messagebox.showerror("Error", "No emergency services found")
            return

        results_text = ""
        m = folium.Map(location=[lat, lon], zoom_start=14)

        folium.Marker([lat, lon],
                      popup="Your Location",
                      icon=folium.Icon(color="blue")).add_to(m)

        # Process each type separately
        for service in ["hospital", "police", "fire_station"]:

            service_places = places[places["amenity"] == service]

            if service_places.empty:
                continue

            min_distance = float("inf")
            best_route = None
            best_location = None

            for _, place in service_places.iterrows():
                try:
                    p_lat = place.geometry.centroid.y
                    p_lon = place.geometry.centroid.x

                    target_node = ox.distance.nearest_nodes(G, p_lon, p_lat)

                    # 🔹 DIJKSTRA ALGORITHM USED HERE
                    route = nx.shortest_path(G, source_node, target_node, weight="length")
                    distance = nx.shortest_path_length(G, source_node, target_node, weight="length")

                    if distance < min_distance:
                        min_distance = distance
                        best_route = route
                        best_location = (p_lat, p_lon)

                except:
                    continue

            if best_route:

                distance_km = round(min_distance / 1000, 2)
                time_minutes = round((distance_km / 40) * 60, 2)

                results_text += f"{service.upper()}:\n"
                results_text += f"Distance: {distance_km} km\n"
                results_text += f"Estimated Time: {time_minutes} minutes\n\n"

                folium.Marker(best_location,
                              popup=service,
                              icon=folium.Icon(color="red")).add_to(m)

                route_coords = [(G.nodes[node]['y'], G.nodes[node]['x']) for node in best_route]
                folium.PolyLine(route_coords, color="green", weight=5).add_to(m)

        m.save("emergency_map.html")

        # Display Results
        result_label.config(text=results_text)

        algorithm_label.config(
            text="Algorithm Used: Dijkstra’s Shortest Path\n\n"
                 "Working:\n"
                 "1. Start from source node\n"
                 "2. Assign distance 0 to source\n"
                 "3. Relax neighboring edges\n"
                 "4. Pick minimum distance node\n"
                 "5. Repeat until destination found\n\n"
                 "Time Complexity: O(E log V)"
        )

        messagebox.showinfo("Success", "Map saved as emergency_map.html")

    except Exception as e:
        messagebox.showerror("Error", str(e))


# ----------------------------
# GUI
# ----------------------------

root = tk.Tk()
root.title("Emergency Routing System")
root.geometry("550x500")

title = tk.Label(root, text="AI Emergency Routing System",
                 font=("Arial", 16, "bold"))
title.pack(pady=10)

tk.Label(root, text="Enter Location:").pack()

entry_location = tk.Entry(root, width=40)
entry_location.pack(pady=5)

tk.Button(root,
          text="Find Nearest Emergency Services",
          command=find_services,
          bg="lightgreen").pack(pady=10)

result_label = tk.Label(root, text="", font=("Arial", 12), justify="left")
result_label.pack(pady=10)

algorithm_label = tk.Label(root, text="", font=("Arial", 10), justify="left")
algorithm_label.pack(pady=10)

root.mainloop()