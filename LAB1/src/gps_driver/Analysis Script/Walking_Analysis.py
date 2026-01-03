import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
from google.colab import files
import io

# Upload CSV file using Google Colab's file uploader
uploaded = files.upload()
file_name = list(uploaded.keys())[0]  # Get uploaded file name

def read_csv_file(csv_file_path):
    """
    Reads a CSV file and returns GPS data.
    Assumes the CSV file has columns: timestamp, latitude, longitude, altitude.
    """
    df = pd.read_csv(csv_file_path, encoding='latin-1') # Change the encoding to 'latin-1'
    return df

def moving_analysis(gps_data):
    """
    Analyzes moving GPS data, generating plots and error estimates.
    """
    # 1. Moving Data Scatterplot
    plt.figure()
    plt.scatter(gps_data['Longitude'], gps_data['Latitude'], color='orange', s=1)
    plt.title("Moving GPS Data (Longitude vs Latitude)")
    plt.xlabel("Longitude (degrees)")
    plt.ylabel("Latitude (degrees)")
    plt.grid(True)
    plt.show()

    # 2. Moving Data Error Estimates
    gps_data['prev_lat'] = gps_data['Latitude'].shift(1)
    gps_data['prev_lon'] = gps_data['Longitude'].shift(1)

    gps_data['move_error'] = np.sqrt((gps_data['Latitude'] - gps_data['prev_lat']) ** 2 + (gps_data['Longitude'] - gps_data['prev_lon']) ** 2) * 111000

    plt.figure()
    plt.plot(gps_data['Timestamp'], gps_data['move_error'], color='purple')
    plt.title("Moving Data Error Over Time")
    plt.xlabel("Timestamp")
    plt.ylabel("Error (meters)")
    plt.grid(True)
    plt.show()

    # 3. Moving Data Altitude Plot
    plt.figure()
    plt.plot(gps_data['Timestamp'], gps_data['Altitude'], color='cyan')
    plt.title("Moving Data Altitude vs Time")
    plt.xlabel("Timestamp")
    plt.ylabel("Altitude (m)")
    plt.grid(True)
    plt.show()

    # 4. Moving Error Discussion
    avg_move_error = gps_data['move_error'].mean()
    print(f"Moving Average Error: {avg_move_error:.2f} meters")

# Read CSV and analyze
gps_data = read_csv_file(io.BytesIO(uploaded[file_name]))

# Filter moving data (if activity column exists)
if 'activity' in gps_data.columns:
    gps_data = gps_data[gps_data['activity'] == 'moving']

if not gps_data.empty:
    print("Analyzing Moving GPS Data...")
    moving_analysis(gps_data)
else:
    print("No moving data found in the CSV file.")
