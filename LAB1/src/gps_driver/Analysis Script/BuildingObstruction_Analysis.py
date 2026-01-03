#Occ
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
from google.colab import files
import io

# Upload CSV file using Google Colab's file uploader
uploaded = files.upload()
file_name = list(uploaded.keys())[0]  # Get uploaded file name

#defining function to read csv file
def read_csv_file(csv_file_path):
    df = pd.read_csv(csv_file_path)
    return df

#defining function to read csv file
def gps_to_easting_northing(lat, lon):
    """
    Converts GPS coordinates (latitude, longitude) to UTM coordinates (easting, northing).
    """
    return lat * 100000, lon * 100000  # Simple scaling

def stationary_analysis(gps_data):
    """
    Analyzes stationary GPS data, generating plots and error estimates.
    """
    gps_data['easting'], gps_data['northing'] = zip(*gps_data.apply(lambda row: gps_to_easting_northing(row['Latitude'], row['Longitude']), axis=1))

    # 1. Building Obstruction Scatterplot
    plt.figure()
    plt.scatter(gps_data['easting'], gps_data['northing'], color='blue', s=1)
    plt.title("Building Obstruction Northing vs. Easting")
    plt.xlabel("Easting (m)")
    plt.ylabel("Northing (m)")
    plt.grid(True)
    plt.show()

    # 2. Building Obstruction Histogram Plot (Latitude)
    plt.figure()
    plt.hist(gps_data['Latitude'], bins=30, color='green', alpha=0.7)
    plt.title("Building Obstruction Latitude Distribution")
    plt.xlabel("Latitude (degrees)")
    plt.ylabel("Frequency")
    plt.grid(True)
    plt.show()

    # 3. Building Obstruction Altitude Plot
    plt.figure()
    plt.plot(gps_data['Timestamp'], gps_data['Altitude'], color='red')
    plt.title("Building Obstruction Altitude vs Time")
    plt.xlabel("Timestamp")
    plt.ylabel("Altitude (m)")
    plt.grid(True)
    plt.show()

    # 4. Building Obstruction Error Estimate
    ref_lat, ref_lon = 40.7128, -74.0060  # Example reference location
    gps_data['error'] = np.sqrt((gps_data['Latitude'] - ref_lat) ** 2 + (gps_data['Longitude'] - ref_lon) ** 2) * 111000

    avg_error = gps_data['error'].mean()
    print(f"Building Obstruction Average Error: {avg_error:.2f} meters")

# Read CSV and analyze
gps_data = read_csv_file(io.BytesIO(uploaded[file_name]))

# Filter stationary data (if activity column exists)
if 'activity' in gps_data.columns:
    gps_data = gps_data[gps_data['activity'] == 'stationary']

if not gps_data.empty:
    print("Analyzing Building Obstruction GPS Data...")
    stationary_analysis(gps_data)
else:
    print("No stationary data found in the CSV file.")
