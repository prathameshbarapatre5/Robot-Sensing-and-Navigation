#FINAL FINAL FINAL ANALYSIS......

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy import signal, integrate
import math
from mpl_toolkits.mplot3d import Axes3D
from matplotlib.gridspec import GridSpec

# Load datasets
try:
    circle_gps = pd.read_csv('data/circle_csv/gps_data.csv')
    circle_imu = pd.read_csv('data/circle_csv/imu_data.csv')
    driving_gps = pd.read_csv('data/driving_csv/gps_data.csv')
    driving_imu = pd.read_csv('data/driving_csv/imu_data.csv')
except FileNotFoundError:
    print("Data files not found. Please place 'gps_data.csv' and 'imu_data.csv' in 'data/circle_csv/' and 'data/driving_csv/' directories.")
    # Create empty dataframes or exit to prevent crash if running for check
    circle_gps = pd.DataFrame()
    circle_imu = pd.DataFrame()
    driving_gps = pd.DataFrame()
    driving_imu = pd.DataFrame()

# Create output directory for plots
import os
if not os.path.exists('plots'):
    os.makedirs('plots')

# ========================= Part 1: Magnetometer Calibration =========================

# Circularization matrix factors
c00 = 1.1
c01 = 0
c02 = 0

c10 = 0
c11 = 1.2
c12 = 0

c20 = 0
c21 = 0
c22 = 1

circularization_matrix = np.array([[c00, c01, c02],[c10, c11, c12],[c20, c21, c22]])

bh0 = -0.05  # Adjust this X offset
bh1 = -0.0225  # Adjust this Y offset
bh2 = 0  # Z offset if needed

def plot_magnetometer_raw_and_calibrated(mag_x, mag_y, mag_z, mag_x_cal, mag_y_cal, mag_z_cal):
    """Plot raw and calibrated magnetometer data"""
    plt.figure(figsize=(15, 10))

    # 3D plot
    ax1 = plt.subplot(221, projection='3d')
    ax1.scatter(mag_x, mag_y, mag_z, c='blue', label='Raw Data')
    ax1.set_xlabel('Mag X (Gauss)')
    ax1.set_ylabel('Mag Y (Gauss)')
    ax1.set_zlabel('Mag Z (Gauss)')
    ax1.set_title('Raw Magnetometer Data (3D)')

    ax2 = plt.subplot(222, projection='3d')
    ax2.scatter(mag_x_cal, mag_y_cal, mag_z_cal, c='red', label='Calibrated Data')
    ax2.set_xlabel('Mag X (Gauss)')
    ax2.set_ylabel('Mag Y (Gauss)')
    ax2.set_zlabel('Mag Z (Gauss)')
    ax2.set_title('Calibrated Magnetometer Data (3D)')

    # 2D XY plot
    ax3 = plt.subplot(223)
    ax3.scatter(mag_x, mag_y, c='blue', label='Raw Data')
    ax3.set_xlabel('Mag X (Gauss)')
    ax3.set_ylabel('Mag Y (Gauss)')
    ax3.set_title('Raw Magnetometer Data (X-Y)')
    ax3.grid(True)
    ax3.axis('equal')

    ax4 = plt.subplot(224)
    ax4.scatter(mag_x_cal, mag_y_cal, c='red', label='Calibrated Data')
    ax4.set_xlabel('Mag X (Gauss)')
    ax4.set_ylabel('Mag Y (Gauss)')
    ax4.set_title('Calibrated Magnetometer Data (X-Y)')
    ax4.grid(True)
    ax4.axis('equal')

    plt.tight_layout()
    plt.savefig('plots/magnetometer_calibration.png')
    plt.close()

def plot_time_series_magnetometer(timestamps, mag_x, mag_y, mag_z, mag_x_cal, mag_y_cal, mag_z_cal):
    """Plot time series of raw and calibrated magnetometer data"""
    plt.figure(figsize=(15, 10))

    # Convert timestamps to seconds from start
    t = (timestamps - timestamps[0]) / 1e9  # assuming timestamps are in nanoseconds

    plt.subplot(311)
    plt.plot(t, mag_x, 'b-', label='Raw')
    plt.plot(t, mag_x_cal, 'r-', label='Calibrated')
    plt.ylabel('Mag X (Gauss)')
    plt.title('Magnetometer X-axis Raw vs Calibrated')
    plt.grid(True)
    plt.legend()

    plt.subplot(312)
    plt.plot(t, mag_y, 'b-', label='Raw')
    plt.plot(t, mag_y_cal, 'r-', label='Calibrated')
    plt.ylabel('Mag Y (Gauss)')
    plt.title('Magnetometer Y-axis Raw vs Calibrated')
    plt.grid(True)
    plt.legend()

    plt.subplot(313)
    plt.plot(t, mag_z, 'b-', label='Raw')
    plt.plot(t, mag_z_cal, 'r-', label='Calibrated')
    plt.xlabel('Time (seconds)')
    plt.ylabel('Mag Z (Gauss)')
    plt.title('Magnetometer Z-axis Raw vs Calibrated')
    plt.grid(True)
    plt.legend()

    plt.tight_layout()
    plt.savefig('plots/magnetometer_time_series.png')
    plt.close()

def calibrate_magnetometer(mag_x, mag_y, mag_z):
    """Calibrate magnetometer data with improved centering"""
    # Create arrays for raw magnetometer data
    mag_raw = np.vstack((mag_x, mag_y, mag_z))

    # Calculate the center of the raw data cloud
    x_center = np.mean(mag_x)
    y_center = np.mean(mag_y)
    z_center = np.mean(mag_z)
    
    print(f"Raw magnetometer data center: ({x_center:.4f}, {y_center:.4f}, {z_center:.4f})")

    # Adjust hard iron bias to be the negative of the center coordinates
    # This will ensure the calibrated data is centered at (0,0,0)
    hard_iron_bias = np.array([x_center, y_center, z_center]).reshape(3, 1)

    # Apply hard iron correction and soft iron correction
    mag_calibrated = circularization_matrix @ (mag_raw - hard_iron_bias)

    # Extract calibrated components
    mag_x_calibrated = mag_calibrated[0, :]
    mag_y_calibrated = mag_calibrated[1, :]
    mag_z_calibrated = mag_calibrated[2, :]
    
    # Print calibrated data statistics to verify centering
    print(f"Calibrated magnetometer data center: ({np.mean(mag_x_calibrated):.4f}, {np.mean(mag_y_calibrated):.4f}, {np.mean(mag_z_calibrated):.4f})")
    print(f"Calibrated data range X: {np.min(mag_x_calibrated):.4f} to {np.max(mag_x_calibrated):.4f}")
    print(f"Calibrated data range Y: {np.min(mag_y_calibrated):.4f} to {np.max(mag_y_calibrated):.4f}")
    print(f"Calibrated data range Z: {np.min(mag_z_calibrated):.4f} to {np.max(mag_z_calibrated):.4f}")

    # Update the calibration parameters
    calibration_params = {
        'hard_iron_offset_x': float(hard_iron_bias[0]),
        'hard_iron_offset_y': float(hard_iron_bias[1]),
        'hard_iron_offset_z': float(hard_iron_bias[2]),
        'circularization_matrix': circularization_matrix,
        'soft_iron_scale_x': c00,
        'soft_iron_scale_y': c11,
        'soft_iron_scale_z': c22
    }

    return mag_x_calibrated, mag_y_calibrated, mag_z_calibrated, calibration_params

# ========================= Part 2: Yaw Angle Estimation =========================

def calculate_mag_yaw(mag_x, mag_y):
    """
    Calculate yaw angle from magnetometer data in degrees.
    Uses arctan2 to handle all quadrants properly.
    
    Returns angle in degrees where:
    0° = North
    90° = East
    180° = South
    270° = West
    """
    # Calculate heading using arctan2 which handles all quadrants
    yaw_rad = np.arctan2(mag_y, mag_x)
    
    # Convert to degrees
    yaw_deg = np.degrees(yaw_rad)
    
    # Adjust to navigation frame where 0° is North
    # Depending on your sensor orientation, you might need to adjust this
    # This assumes X-axis points to magnetic North when yaw is 0
    # If using different orientation, modify this line accordingly
    yaw_deg = (90 - yaw_deg) % 360
    
    # Print range to verify values are reasonable
    print(f"Magnetometer yaw range: {np.min(yaw_deg):.2f}° to {np.max(yaw_deg):.2f}°")
    print(f"Yaw standard deviation: {np.std(yaw_deg):.2f}°")
    
    return yaw_deg

def validate_magnetometer_data(mag_x, mag_y, mag_z):
    """
    Print statistics about magnetometer data to help diagnose issues
    """
    # Calculate magnitude of magnetic field vector
    magnitude = np.sqrt(mag_x**2 + mag_y**2 + mag_z**2)
    
    print("\nMagnetometer Data Validation:")
    print(f"X range: {np.min(mag_x):.6f} to {np.max(mag_x):.6f} Gauss")
    print(f"Y range: {np.min(mag_y):.6f} to {np.max(mag_y):.6f} Gauss")
    print(f"Z range: {np.min(mag_z):.6f} to {np.max(mag_z):.6f} Gauss")
    print(f"Magnitude range: {np.min(magnitude):.6f} to {np.max(magnitude):.6f} Gauss")
    print(f"Magnitude mean: {np.mean(magnitude):.6f} Gauss")
    print(f"Magnitude std: {np.std(magnitude):.6f} Gauss")
    
    # Check if the data forms a reasonable circle in the horizontal plane
    # Earth's magnetic field should form approximately a circle when rotating in horizontal plane
    xy_radius = np.sqrt(mag_x**2 + mag_y**2)
    print(f"XY-plane radius range: {np.min(xy_radius):.6f} to {np.max(xy_radius):.6f} Gauss")
    print(f"XY-plane radius std: {np.std(xy_radius):.6f} Gauss")
    
    # Expected Earth magnetic field is around 0.25 to 0.65 Gauss depending on location
    if np.mean(magnitude) < 0.2 or np.mean(magnitude) > 0.7:
        print("WARNING: Mean magnitude outside expected Earth magnetic field range (0.25-0.65 Gauss)")
    
    return magnitude, xy_radius
    
def unwrap_yaw(yaw_deg):
    """Properly unwrap yaw angles to handle full 360-degree rotations"""
    # Convert to radians for np.unwrap which works in radians
    yaw_rad = np.radians(yaw_deg)
    unwrapped_rad = np.unwrap(yaw_rad)
    # Convert back to degrees
    unwrapped_deg = np.degrees(unwrapped_rad)
    return unwrapped_deg

def integrate_gyro_yaw(timestamps, gyro_z):
    """Integrate gyro Z-axis to get yaw angle"""
    # Convert timestamps to seconds
    t = (timestamps - timestamps[0]) / 1e9  # assuming timestamps are in nanoseconds

    # Integrate gyro data using cumulative_trapezoid (updated from cumtrapz)
    yaw_integrated = integrate.cumulative_trapezoid(gyro_z, t, initial=0)

    # Convert to degrees
    yaw_integrated_deg = np.degrees(yaw_integrated)

    # Adjust initial heading to match the initial magnetometer heading
    return yaw_integrated_deg

def complementary_filter(mag_yaw, gyro_yaw_integrated, timestamps, alpha=0.98):
    """Apply complementary filter to combine magnetometer and gyro yaw estimates"""
    # Convert timestamps to seconds
    t = (timestamps - timestamps[0]) / 1e9

    # Initialize result array
    complementary_yaw = np.zeros_like(mag_yaw)
    complementary_yaw[0] = mag_yaw[0]

    # Apply complementary filter
    for i in range(1, len(timestamps)):
        # Time difference in seconds
        dt = (timestamps[i] - timestamps[i-1]) / 1e9

        # Gyro contribution - change in angle since last sample
        gyro_change = gyro_yaw_integrated[i] - gyro_yaw_integrated[i-1]

        # High-pass filter for gyro (removes drift)
        gyro_contribution = alpha * (complementary_yaw[i-1] + gyro_change)

        # Low-pass filter for magnetometer (removes noise)
        mag_contribution = (1 - alpha) * mag_yaw[i]

        # Combine both
        complementary_yaw[i] = gyro_contribution + mag_contribution

    return complementary_yaw

def plot_yaw_with_filter_details(timestamps, mag_yaw, gyro_yaw, complementary_yaw, imu_yaw):
    """Plot detailed comparison of yaw estimation methods showing filter effects"""
    # Convert to seconds
    t = (timestamps - timestamps[0]) / 1e9

    fig = plt.figure(figsize=(15, 15))

    # 1. Original data on reasonable scale
    ax1 = plt.subplot(3, 1, 1)
    ax1.plot(t, mag_yaw, 'b-', label='Magnetometer Yaw', alpha=0.7)
    ax1.set_ylabel('Yaw Angle (degrees)')
    ax1.set_title('Original Magnetometer Yaw')
    ax1.grid(True)
    ax1.legend()

    # 2. Gyro integration and magnetometer on separate y-axes
    ax2 = plt.subplot(3, 1, 2)
    ax2.plot(t, gyro_yaw, 'g-', label='Integrated Gyro', alpha=0.7)
    ax2.set_ylabel('Gyro Yaw (degrees)')
    ax2.set_title('Integrated Gyro Yaw')
    ax2.grid(True)
    ax2.legend(loc='upper left')

    # 3. Complementary filter result
    ax3 = plt.subplot(3, 1, 3)
    ax3.plot(t, complementary_yaw, 'r-', label='Complementary Filter', linewidth=2)
    ax3.plot(t, imu_yaw, 'k-', label='IMU Euler Angle', alpha=0.7)
    ax3.set_xlabel('Time (seconds)')
    ax3.set_ylabel('Yaw Angle (degrees)')
    ax3.set_title('Complementary Filter vs IMU Euler Angle')
    ax3.grid(True)
    ax3.legend()

    plt.tight_layout()
    plt.savefig('plots/detailed_yaw_filter.png')
    plt.close()

    # Create second plot showing just magnetometer and complementary filter
    # on the same scale for direct comparison
    plt.figure(figsize=(15, 10))
    plt.plot(t, mag_yaw, 'b-', label='Magnetometer Yaw', alpha=0.7)
    plt.plot(t, complementary_yaw, 'r-', label='Filtered Yaw', linewidth=2)
    plt.xlabel('Time (seconds)')
    plt.ylabel('Yaw Angle (degrees)')
    plt.title('Before and After Complementary Filter Application')
    plt.grid(True)
    plt.legend()
    plt.savefig('plots/before_after_filter.png')
    plt.close()

def plot_yaw_comparisons(timestamps, mag_yaw, gyro_yaw, complementary_yaw, imu_yaw):
    """Plot comparison of different yaw estimation methods"""
    # Convert timestamps to seconds from start
    t = (timestamps - timestamps[0]) / 1e9  # assuming timestamps are in nanoseconds

    plt.figure(figsize=(15, 10))

    # Plot all methods
    plt.subplot(211)
    plt.plot(t, mag_yaw, 'b-', label='Magnetometer', alpha=0.7)
    plt.plot(t, gyro_yaw, 'g-', label='Integrated Gyro', alpha=0.7)
    plt.plot(t, complementary_yaw, 'r-', label='Complementary Filter', linewidth=2)
    plt.plot(t, imu_yaw, 'k-', label='IMU Euler Angle', alpha=0.7)
    plt.ylabel('Yaw Angle (degrees)')
    plt.title('Comparison of Yaw Angle Estimations')
    plt.grid(True)
    plt.legend()

    # Plot only complementary filter and IMU for clarity
    plt.subplot(212)
    plt.plot(t, complementary_yaw, 'r-', label='Complementary Filter', linewidth=2)
    plt.plot(t, imu_yaw, 'k-', label='IMU Euler Angle', alpha=0.7)
    plt.xlabel('Time (seconds)')
    plt.ylabel('Yaw Angle (degrees)')
    plt.title('Complementary Filter vs IMU Euler Angle')
    plt.grid(True)
    plt.legend()

    plt.tight_layout()
    plt.savefig('plots/yaw_comparison.png')
    plt.close()

def plot_filter_components(timestamps, mag_yaw_filtered, gyro_yaw_filtered, complementary_yaw):
    """Plot low-pass, high-pass, and complementary filter components"""
    # Convert timestamps to seconds from start
    t = (timestamps - timestamps[0]) / 1e9  # assuming timestamps are in nanoseconds

    plt.figure(figsize=(15, 10))
    plt.plot(t, mag_yaw_filtered, 'b-', label='Low-pass (Magnetometer)', alpha=0.7)
    plt.plot(t, gyro_yaw_filtered, 'g-', label='High-pass (Integrated Gyro)', alpha=0.7)
    plt.plot(t, complementary_yaw, 'r-', label='Complementary Filter', linewidth=2)
    plt.xlabel('Time (seconds)')
    plt.ylabel('Yaw Angle (degrees)')
    plt.title('Components of Complementary Filter')
    plt.grid(True)
    plt.legend()

    plt.tight_layout()
    plt.savefig('plots/filter_components.png')
    plt.close()

def plot_complementary_filter_components(timestamps, mag_yaw_filtered, gyro_contribution, complementary_yaw):
    """
    Plot the three components of the complementary filter on a single graph.
    
    Parameters:
    -----------
    timestamps : array-like
        Timestamps in nanoseconds
    mag_yaw_filtered : array-like
        Low-pass filtered magnetometer yaw
    gyro_contribution : array-like
        High-pass filtered integrated gyro yaw
    complementary_yaw : array-like
        Combined complementary filter output
    """
    # Convert timestamps to seconds for plotting
    t = (timestamps - timestamps[0]) / 1e9
    
    # Convert radians to degrees if needed
    # Uncomment this if your data is in radians and you want degrees
    # mag_yaw_filtered = np.degrees(mag_yaw_filtered)
    # gyro_contribution = np.degrees(gyro_contribution)
    # complementary_yaw = np.degrees(complementary_yaw)
    
    plt.figure(figsize=(10, 6))
    plt.plot(t, mag_yaw_filtered, 'b-', label='Low-Pass Filtered Magnetometer Yaw')
    plt.plot(t, gyro_contribution, 'g-', label='High-Pass Filtered Gyro Yaw')
    plt.plot(t, complementary_yaw, 'k-', label='Complementary Filter Yaw')
    
    plt.xlabel('Time (s)')
    plt.ylabel('Yaw Angle (degrees)')  # Change to "radians" if not converting
    plt.title('Complementary Filter Components: Low-Pass Magnetometer, High-Pass Gyro, and Combined Yaw')
    plt.legend()
    plt.grid(True)
    
    # Set x-axis limits to 0-800 seconds if your data spans that range
    if max(t) >= 800:
        plt.xlim(0, 800)
    
    plt.tight_layout()
    plt.savefig('plots/complementary_filter_components.png')
    plt.close()

# ========================= Part 3: Forward Velocity Estimation =========================

def calculate_gps_velocity(timestamps, utm_easting, utm_northing):
    """Calculate velocity from GPS positions with improved smoothing"""
    # Convert timestamps to seconds
    t = (timestamps - timestamps[0]) / 1e9  # assuming timestamps are in nanoseconds

    # Calculate distance between consecutive points
    distance = np.zeros_like(t)
    for i in range(1, len(t)):
        dx = utm_easting[i] - utm_easting[i-1]
        dy = utm_northing[i] - utm_northing[i-1]
        distance[i] = np.sqrt(dx**2 + dy**2)

    # Calculate velocity (distance/time)
    velocity = np.zeros_like(t)
    for i in range(1, len(t)):
        dt = t[i] - t[i-1]
        if dt > 0:  # Avoid division by zero
            velocity[i] = distance[i] / dt

    # Apply a better smoothing filter - Savitzky-Golay filter
    # This preserves peaks better than moving average
    window_size = 11  # must be odd
    poly_order = 3    # polynomial order
    velocity_smoothed = signal.savgol_filter(velocity, window_size, poly_order)

    # Ensure velocity is always positive
    velocity_smoothed = np.maximum(velocity_smoothed, 0)

    return velocity_smoothed

def estimate_velocity_from_accel(timestamps, accel_x, gps_timestamps=None, gps_velocity=None):
    """Estimate forward velocity by integrating acceleration with zero velocity constraint"""
    # Convert timestamps to seconds
    t = (timestamps - timestamps[0]) / 1e9  # assuming timestamps are in nanoseconds

    # Integrate acceleration to get velocity
    velocity = integrate.cumulative_trapezoid(accel_x, t, initial=0)

    # If GPS data is provided, use it to apply zero velocity update (ZUPT)
    if gps_timestamps is not None and gps_velocity is not None:
        # Interpolate GPS velocity to match IMU timestamps
        t_gps = (gps_timestamps - gps_timestamps[0]) / 1e9
        from scipy.interpolate import interp1d
        f_gps_velocity = interp1d(t_gps, gps_velocity, kind='linear', bounds_error=False, fill_value="extrapolate")
        gps_velocity_interp = f_gps_velocity(t)

        # Detect zero velocity periods from GPS (when velocity is below threshold)
        zero_velocity_threshold = 0.5  # m/s, below this is considered stopped
        is_stopped = gps_velocity_interp < zero_velocity_threshold

        # Apply high-pass filter to remove drift during non-stop periods
        b, a = signal.butter(1, 0.01, 'highpass', fs=1/(t[1]-t[0]))
        velocity_filtered = signal.filtfilt(b, a, velocity)

        # Add back an appropriate mean velocity, but respecting zero velocity periods
        mean_velocity = np.mean(gps_velocity_interp[~is_stopped])  # mean of non-zero velocities
        velocity_adjusted = velocity_filtered + mean_velocity

        # Force velocity to zero during detected stops
        velocity_adjusted[is_stopped] = 0.0
    else:
        # If no GPS data is available, use the previous approach
        b, a = signal.butter(1, 0.01, 'highpass', fs=1/(t[1]-t[0]))
        velocity_filtered = signal.filtfilt(b, a, velocity)
        mean_velocity = 4.0  # estimated mean velocity in m/s
        velocity_adjusted = velocity_filtered + mean_velocity
        velocity_adjusted = np.maximum(velocity_adjusted, 0)

    return velocity, velocity_adjusted

def plot_velocity_comparison(timestamps, accel_velocity, accel_velocity_adjusted, gps_velocity):
    """Plot comparison of velocity from acceleration and GPS"""
    # Convert timestamps to seconds from start
    t = (timestamps - timestamps[0]) / 1e9  # assuming timestamps are in nanoseconds

    plt.figure(figsize=(15, 10))

    plt.subplot(211)
    plt.plot(t, accel_velocity, 'b-', label='Raw Integration', alpha=0.7)
    plt.plot(t, accel_velocity_adjusted, 'g-', label='Adjusted', linewidth=2)
    plt.ylabel('Velocity (m/s)')
    plt.title('Velocity from Accelerometer: Before and After Adjustment')
    plt.grid(True)
    plt.legend()

    plt.subplot(212)
    plt.plot(t, accel_velocity_adjusted, 'g-', label='Accelerometer (Adjusted)', linewidth=2)
    plt.plot(t, gps_velocity, 'r-', label='GPS', alpha=0.7)
    plt.xlabel('Time (seconds)')
    plt.ylabel('Velocity (m/s)')
    plt.title('Comparison of Velocity Estimates: Accelerometer vs GPS')
    plt.grid(True)
    plt.legend()

    plt.tight_layout()
    plt.savefig('plots/velocity_comparison.png')
    plt.close()

# ========================= Part 4: Dead Reckoning =========================

def compare_accel_terms(timestamps, accel_y, gyro_z, velocity_x):
    """Compare observed y-acceleration with omega * X_dot"""
    # Convert timestamps to seconds
    t = (timestamps - timestamps[0]) / 1e9  # assuming timestamps are in nanoseconds

    # Calculate omega * X_dot
    omega_xdot = gyro_z * velocity_x  # This is omega * X_dot

    plt.figure(figsize=(15, 10))
    plt.plot(t, accel_y, 'b-', label='Measured y-acceleration', alpha=0.7)
    plt.plot(t, omega_xdot, 'r-', label='ω * X_dot', alpha=0.7)
    plt.xlabel('Time (seconds)')
    plt.ylabel('Acceleration (m/s²)')
    plt.title('Comparison of y-acceleration and ω * X_dot')
    plt.grid(True)
    plt.legend()

    plt.tight_layout()
    plt.savefig('plots/accel_term_comparison.png')
    plt.close()

    # Calculate correlation and RMSE
    correlation = np.corrcoef(accel_y, omega_xdot)[0, 1]
    rmse = np.sqrt(np.mean((accel_y - omega_xdot)**2))

    return correlation, rmse

def dead_reckoning(timestamps, velocity, yaw_deg):
    """Perform dead reckoning with proper heading angles"""
    # Convert timestamps to seconds
    t = (timestamps - timestamps[0]) / 1e9

    # Convert yaw to radians - these are absolute headings
    yaw_rad = np.radians(yaw_deg)

    # Initialize position arrays
    east = np.zeros_like(t)
    north = np.zeros_like(t)

    # Dead reckoning - use absolute heading for each step
    for i in range(1, len(t)):
        dt = t[i] - t[i-1]

        # Use absolute heading for velocity decomposition
        # For standard navigation coordinate system:
        # North is 0°, East is 90°, South is 180°, West is 270°
        v_east = velocity[i] * np.sin(yaw_rad[i])
        v_north = velocity[i] * np.cos(yaw_rad[i])

        # Update position
        east[i] = east[i-1] + v_east * dt
        north[i] = north[i-1] + v_north * dt

    return east, north

def plot_trajectory_comparison(gps_east, gps_north, imu_east, imu_north):
    """Plot comparison of trajectories from GPS and IMU dead reckoning"""
    plt.figure(figsize=(15, 12))

    # Adjust starting point to be the same
    imu_east = imu_east - imu_east[0] + gps_east[0]
    imu_north = imu_north - imu_north[0] + gps_north[0]

    # Plot trajectories
    plt.plot(gps_east, gps_north, 'b-', label='GPS Track', linewidth=2)
    plt.plot(imu_east, imu_north, 'r-', label='IMU Dead Reckoning', linewidth=1)

    # Plot start and end points
    plt.plot(gps_east[0], gps_north[0], 'go', markersize=10, label='Start')
    plt.plot(gps_east[-1], gps_north[-1], 'ro', markersize=10, label='End (GPS)')
    plt.plot(imu_east[-1], imu_north[-1], 'mo', markersize=10, label='End (IMU)')

    plt.xlabel('Easting (m)')
    plt.ylabel('Northing (m)')
    plt.title('Trajectory Comparison: GPS vs IMU Dead Reckoning')
    plt.grid(True)
    plt.axis('equal')
    plt.legend()

    plt.tight_layout()
    plt.savefig('plots/trajectory_comparison.png')
    plt.close()

    # Calculate and return the scaling factor and final position error
    distance_gps = np.sqrt((gps_east[-1] - gps_east[0])**2 + (gps_north[-1] - gps_north[0])**2)
    distance_imu = np.sqrt((imu_east[-1] - imu_east[0])**2 + (imu_north[-1] - imu_north[0])**2)

    if distance_imu != 0:
        scaling_factor = distance_gps / distance_imu
    else:
        scaling_factor = 0

    final_position_error = np.sqrt((gps_east[-1] - imu_east[-1])**2 + (gps_north[-1] - imu_north[-1])**2)

    return scaling_factor, final_position_error

# ========================= Main Analysis Function =========================

def run_analysis():
    print("Starting analysis...")

    # Part 1: Magnetometer Calibration using circle data
    print("Calibrating magnetometer...")
    mag_x = circle_imu['magnetic_field_x'].values
    mag_y = circle_imu['magnetic_field_y'].values
    mag_z = circle_imu['magnetic_field_z'].values
    timestamps_circle = circle_imu['timestamp'].values

    # Add magnetometer validation for circle data
    magnitude, xy_radius = validate_magnetometer_data(mag_x, mag_y, mag_z)

    # Calibrate magnetometer
    mag_x_cal, mag_y_cal, mag_z_cal, cal_params = calibrate_magnetometer(mag_x, mag_y, mag_z)

    # Validate calibrated magnetometer data
    magnitude_cal, xy_radius_cal = validate_magnetometer_data(mag_x_cal, mag_y_cal, mag_z_cal)

    # Plot raw and calibrated magnetometer data
    plot_magnetometer_raw_and_calibrated(mag_x, mag_y, mag_z, mag_x_cal, mag_y_cal, mag_z_cal)
    plot_time_series_magnetometer(timestamps_circle, mag_x, mag_y, mag_z, mag_x_cal, mag_y_cal, mag_z_cal)

    print("Magnetometer calibration parameters:")
    for param, value in cal_params.items():
        print(f"{param}: {value}")

    # Part 2: Yaw Angle Estimation using driving data
    print("\nEstimating yaw angles...")
    # Get driving data
    timestamps_driving = driving_imu['timestamp'].values
    mag_x_driving = driving_imu['magnetic_field_x'].values
    mag_y_driving = driving_imu['magnetic_field_y'].values
    mag_z_driving = driving_imu['magnetic_field_z'].values
    gyro_z_driving = driving_imu['angular_velocity_z'].values
    
    # Validate driving magnetometer data
    magnitude_driving, xy_radius_driving = validate_magnetometer_data(mag_x_driving, mag_y_driving, mag_z_driving)
    
    # Add the missing GPS data preparation
    print("\nProcessing GPS data...")
    
    # Extract GPS data from the driving dataset
    gps_timestamps = driving_gps['timestamp'].values
    gps_latitude = driving_gps['latitude'].values
    gps_longitude = driving_gps['longitude'].values
    gps_utm_easting = driving_gps['utm_easting'].values
    gps_utm_northing = driving_gps['utm_northing'].values
    
    # Calculate GPS velocity from positions
    gps_velocity = calculate_gps_velocity(gps_timestamps, gps_utm_easting, gps_utm_northing)
    
    # Store GPS easting and northing for trajectory comparison
    gps_east = gps_utm_easting
    gps_north = gps_utm_northing
    
    # Now process acceleration data to estimate velocity
    print("\nEstimating velocity from acceleration...")
    accel_x = driving_imu['linear_acceleration_x'].values
    velocity_raw, velocity_adjusted = estimate_velocity_from_accel(
        timestamps_driving, 
        accel_x, 
        gps_timestamps, 
        gps_velocity
    )

    # Apply calibration to driving magnetometer data
    # Create arrays for raw magnetometer data
    mag_raw_driving = np.vstack((mag_x_driving, mag_y_driving, mag_z_driving))

    # Apply hard iron correction and soft iron correction
    hard_iron_bias = np.array([bh0, bh1, bh2]).reshape(3, 1)
    mag_calibrated_driving = circularization_matrix @ (mag_raw_driving - hard_iron_bias)

    # Extract calibrated components
    mag_x_driving_cal = mag_calibrated_driving[0, :]
    mag_y_driving_cal = mag_calibrated_driving[1, :]
    mag_z_driving_cal = mag_calibrated_driving[2, :]
    
    # Validate calibrated driving magnetometer data
    magnitude_driving_cal, xy_radius_driving_cal = validate_magnetometer_data(mag_x_driving_cal, mag_y_driving_cal, mag_z_driving_cal)

    # Calculate magnetometer yaw
    mag_yaw = calculate_mag_yaw(mag_x_driving_cal, mag_y_driving_cal)
    mag_yaw_unwrapped = unwrap_yaw(mag_yaw)

    # Integrate gyro to get yaw
    gyro_yaw = integrate_gyro_yaw(timestamps_driving, gyro_z_driving)

    # Adjust integrated gyro yaw to start at the same value as magnetometer yaw
    gyro_yaw = gyro_yaw - gyro_yaw[0] + mag_yaw_unwrapped[0]

    # Get IMU Euler yaw angle
    # Convert quaternion to Euler angles
    qx = driving_imu['orientation_x'].values
    qy = driving_imu['orientation_y'].values
    qz = driving_imu['orientation_z'].values
    qw = driving_imu['orientation_w'].values

    # Convert quaternion to yaw (z-rotation)
    imu_yaw = np.degrees(np.arctan2(2 * (qw * qz + qx * qy), 1 - 2 * (qy * qy + qz * qz)))
    imu_yaw_unwrapped = unwrap_yaw(imu_yaw)

    # Apply complementary filter
    alpha = 0.98  # Weight for gyro data
    # Define low-pass and high-pass filter components
    t = (timestamps_driving - timestamps_driving[0]) / 1e9
    mag_yaw_filtered = (1 - alpha) * mag_yaw_unwrapped
    gyro_contribution = np.zeros_like(gyro_yaw)
    gyro_contribution[0] = alpha * gyro_yaw[0]
    for i in range(1, len(t)):
        gyro_contribution[i] = alpha * (gyro_contribution[i-1] + gyro_yaw[i] - gyro_yaw[i-1])

    complementary_yaw = gyro_contribution + mag_yaw_filtered

    # Plot the required complementary filter components graph
    plot_complementary_filter_components(timestamps_driving, mag_yaw_filtered, gyro_contribution, complementary_yaw)

    # Continue with your other plots
    plot_yaw_comparisons(timestamps_driving, mag_yaw_unwrapped, gyro_yaw, complementary_yaw, imu_yaw_unwrapped)
    plot_filter_components(timestamps_driving, mag_yaw_filtered, gyro_contribution, complementary_yaw)

    # Convert IMU timestamps to seconds and GPS timestamps to seconds
    t_imu = (timestamps_driving - timestamps_driving[0]) / 1e9
    t_gps = (gps_timestamps - gps_timestamps[0]) / 1e9

    # Create interpolation function for GPS velocity
    from scipy.interpolate import interp1d
    f_gps_velocity = interp1d(t_gps, gps_velocity, kind='linear', bounds_error=False, fill_value="extrapolate")
    
    # Interpolate GPS velocity to IMU timestamps
    gps_velocity_interp = f_gps_velocity(t_imu)

    # Plot velocity comparison
    plot_velocity_comparison(timestamps_driving, velocity_raw, velocity_adjusted, gps_velocity_interp)

    # Part 4: Dead Reckoning and omega * X_dot analysis
    print("\nPerforming dead reckoning...")
    accel_y = driving_imu['linear_acceleration_y'].values

    # Compare y-acceleration with omega * X_dot
    correlation, rmse = compare_accel_terms(timestamps_driving, accel_y, gyro_z_driving, velocity_adjusted)
    print(f"Correlation between y-acceleration and omega * X_dot: {correlation}")
    print(f"RMSE between y-acceleration and omega * X_dot: {rmse}")

    # Perform dead reckoning
    # Use the complementary filter yaw or IMU yaw (whichever is better)
    dr_east, dr_north = dead_reckoning(timestamps_driving, velocity_adjusted, complementary_yaw)

    # Interpolate GPS positions to match IMU timestamps for better comparison
    f_gps_east = interp1d(t_gps, gps_east, kind='linear', bounds_error=False, fill_value="extrapolate")
    f_gps_north = interp1d(t_gps, gps_north, kind='linear', bounds_error=False, fill_value="extrapolate")

    gps_east_interp = f_gps_east(t_imu)
    gps_north_interp = f_gps_north(t_imu)

    # Plot trajectory comparison
    scaling_factor, final_position_error = plot_trajectory_comparison(
        gps_east_interp, gps_north_interp, dr_east, dr_north)

    print(f"Scaling factor for dead reckoning: {scaling_factor}")
    print(f"Final position error: {final_position_error} meters")

    # Calculate when the IMU estimate diverges significantly from GPS (> 2m error)
    error_threshold = 2  # meters
    position_errors = np.zeros_like(t_imu)

    for i in range(len(t_imu)):
        position_errors[i] = np.sqrt((gps_east_interp[i] - dr_east[i])**2 +
                                    (gps_north_interp[i] - dr_north[i])**2)

    # Find first index where error exceeds threshold
    divergence_indices = np.where(position_errors > error_threshold)[0]
    if len(divergence_indices) > 0:
        divergence_idx = divergence_indices[0]
        divergence_time = t_imu[divergence_idx]
        print(f"IMU estimate diverges from GPS by > 2m after {divergence_time:.2f} seconds")
    else:
        print("IMU estimate never diverges from GPS by > 2m")

    # Plot the position error over time
    plt.figure(figsize=(12, 6))
    plt.plot(t_imu, position_errors)
    plt.axhline(y=error_threshold, color='r', linestyle='--', label='2m threshold')
    plt.xlabel('Time (seconds)')
    plt.ylabel('Position Error (m)')
    plt.title('Dead Reckoning Position Error vs. Time')
    plt.grid(True)
    plt.legend()
    plt.savefig('plots/position_error.png')
    plt.close()

    print("\nAnalysis complete. Plots saved in 'plots' directory.")

if __name__ == "__main__":
    run_analysis()
