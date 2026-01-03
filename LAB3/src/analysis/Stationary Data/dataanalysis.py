import sqlite3
import numpy as np
import matplotlib.pyplot as plt
from scipy import stats
import os
import rclpy
from rclpy.serialization import deserialize_message
from rosidl_runtime_py.utilities import get_message

def quaternion_to_euler(quaternion):
    """
    Convert a quaternion to Euler angles (roll, pitch, yaw)
    quaternion = [x, y, z, w]
    """
    x, y, z, w = quaternion
    
    # Roll (x-axis rotation)
    sinr_cosp = 2 * (w * x + y * z)
    cosr_cosp = 1 - 2 * (x * x + y * y)
    roll = np.arctan2(sinr_cosp, cosr_cosp)
    
    # Pitch (y-axis rotation)
    sinp = 2 * (w * y - z * x)
    if abs(sinp) >= 1:
        pitch = np.copysign(np.pi / 2, sinp)  # Use 90 degrees if out of range
    else:
        pitch = np.arcsin(sinp)
    
    # Yaw (z-axis rotation)
    siny_cosp = 2 * (w * z + x * y)
    cosy_cosp = 1 - 2 * (y * y + z * z)
    yaw = np.arctan2(siny_cosp, cosy_cosp)
    
    return np.array([roll, pitch, yaw])

def read_ros2_bag(bag_path):
    """Read a ROS2 bag file and extract IMU and Magnetometer data."""
    
    # Connect to the SQLite database
    db_path = os.path.expanduser(bag_path)
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Get message types from the database
    cursor.execute("SELECT id, name, type FROM topics")
    topics_info = cursor.fetchall()
    
    print("Available topics:")
    for id, name, type_name in topics_info:
        print(f"ID: {id}, Name: {name}, Type: {type_name}")
    
    # Dictionary to store topic_id -> message_type mapping
    topic_id_to_type = {id: (name, type_name) for id, name, type_name in topics_info}
    
    # Initialize data structures
    timestamps = []
    orientation_quaternions = []
    angular_velocities = []
    linear_accelerations = []
    magnetic_fields = []  # Added for magnetometer data
    
    # Find the topic id for the IMU topic
    imu_topic_id = None
    mag_topic_id = None
    
    for id, (name, type_name) in topic_id_to_type.items():
        if name == '/imu' and type_name == 'sensor_msgs/msg/Imu':
            imu_topic_id = id
        elif (name == '/mag' or name == '/magnetometer') and 'MagneticField' in type_name:
            mag_topic_id = id
    
    if imu_topic_id is None:
        print("IMU topic not found in the bag file or not of type sensor_msgs/Imu.")
        return None
    
    # Extract IMU data
    if imu_topic_id is not None:
        # Get the message type for the IMU topic
        _, msg_type = topic_id_to_type[imu_topic_id]
        msg_class = get_message(msg_type)
        
        print(f"Found IMU topic with type: {msg_type}")
        
        # Query for messages
        cursor.execute(f"SELECT timestamp, data FROM messages WHERE topic_id = {imu_topic_id}")
        messages = cursor.fetchall()
        
        print(f"Found {len(messages)} IMU messages")
        
        for timestamp, data in messages:
            # Deserialize the message
            msg = deserialize_message(data, msg_class)
            
            # Extract data from the message
            timestamps.append(timestamp)
            
            # Extract orientation quaternion
            quat = [
                msg.orientation.x,
                msg.orientation.y,
                msg.orientation.z,
                msg.orientation.w
            ]
            orientation_quaternions.append(quat)
            
            # Extract angular velocity
            ang_vel = [
                msg.angular_velocity.x,
                msg.angular_velocity.y,
                msg.angular_velocity.z
            ]
            angular_velocities.append(ang_vel)
            
            # Extract linear acceleration
            lin_accel = [
                msg.linear_acceleration.x,
                msg.linear_acceleration.y,
                msg.linear_acceleration.z
            ]
            linear_accelerations.append(lin_accel)
    
    # Extract Magnetometer data
    if mag_topic_id is not None:
        # Get the message type for the magnetometer topic
        _, mag_msg_type = topic_id_to_type[mag_topic_id]
        mag_msg_class = get_message(mag_msg_type)
        
        print(f"Found Magnetometer topic with type: {mag_msg_type}")
        
        # Query for messages
        cursor.execute(f"SELECT timestamp, data FROM messages WHERE topic_id = {mag_topic_id}")
        mag_messages = cursor.fetchall()
        
        print(f"Found {len(mag_messages)} Magnetometer messages")
        
        # Create a dictionary to store mag data by timestamp for later synchronization
        mag_data_by_timestamp = {}
        
        for timestamp, data in mag_messages:
            # Deserialize the message
            mag_msg = deserialize_message(data, mag_msg_class)
            
            # Extract magnetic field data
            mag_field = [
                mag_msg.magnetic_field.x,
                mag_msg.magnetic_field.y,
                mag_msg.magnetic_field.z
            ]
            
            # Store by timestamp for later processing
            mag_data_by_timestamp[timestamp] = mag_field
    else:
        print("Magnetometer topic not found. Will generate simulated magnetometer data.")
        # If no magnetometer data, create simulated data for demonstration
        np.random.seed(42)
        mag_data_by_timestamp = {}
        
    conn.close()
    
    if not orientation_quaternions:
        print("No IMU data found in the bag file.")
        return None
    
    # Convert to numpy arrays
    timestamps = np.array(timestamps)
    orientation_quaternions = np.array(orientation_quaternions)
    angular_velocities = np.array(angular_velocities)
    linear_accelerations = np.array(linear_accelerations)
    
    # Handle magnetometer data - match to IMU timestamps or simulate if not available
    matched_mag_fields = []
    
    if mag_topic_id is not None:
        # Try to match magnetometer readings to IMU timestamps
        for ts in timestamps:
            # Find the closest magnetometer timestamp
            if ts in mag_data_by_timestamp:
                matched_mag_fields.append(mag_data_by_timestamp[ts])
            else:
                # If no exact match, use the last known value or a default
                if matched_mag_fields:
                    matched_mag_fields.append(matched_mag_fields[-1])
                else:
                    matched_mag_fields.append([0.0, 0.0, 0.0])
    else:
        # Create simulated magnetometer data based on orientation
        # This is a simplification - real magnetometer data would be more complex
        for quat in orientation_quaternions:
            # Create magnetic field data that varies with orientation
            roll, pitch, yaw = quaternion_to_euler(quat)
            x = np.cos(yaw) * np.cos(pitch)
            y = np.sin(yaw) * np.cos(pitch)
            z = np.sin(pitch)
            
            # Add some noise
            noise = np.random.normal(0, 0.05, 3)
            matched_mag_fields.append([x + noise[0], y + noise[1], z + noise[2]])
    
    magnetic_fields = np.array(matched_mag_fields)
    
    # Convert quaternions to Euler angles (roll, pitch, yaw)
    euler_angles = np.array([quaternion_to_euler(quat) for quat in orientation_quaternions])
    
    # Normalize timestamps to start at 0
    timestamps = (timestamps - timestamps[0]) / 1e9  # Convert to seconds
    
    return {
        'timestamps': timestamps,
        'gyro': {
            'x': angular_velocities[:, 0],
            'y': angular_velocities[:, 1], 
            'z': angular_velocities[:, 2]
        },
        'accel': {
            'x': linear_accelerations[:, 0],
            'y': linear_accelerations[:, 1],
            'z': linear_accelerations[:, 2]
        },
        'mag': {  # Added magnetometer data
            'x': magnetic_fields[:, 0],
            'y': magnetic_fields[:, 1],
            'z': magnetic_fields[:, 2]
        },
        'orientation': {
            'roll': euler_angles[:, 0],   # Roll (rotation around X)
            'pitch': euler_angles[:, 1],  # Pitch (rotation around Y)
            'yaw': euler_angles[:, 2]     # Yaw (rotation around Z)
        }
    }

def plot_time_series(imu_data):
    """Plot time series data for each sensor axis."""
    timestamps = imu_data['timestamps']
    
    # Create subplots for each sensor type (4 types now including magnetometer)
    fig, axes = plt.subplots(4, 1, figsize=(12, 16), sharex=True)
    
    # Plot Gyroscope data
    axes[0].plot(timestamps, imu_data['gyro']['x'], 'r-', label='X')
    axes[0].plot(timestamps, imu_data['gyro']['y'], 'g-', label='Y')
    axes[0].plot(timestamps, imu_data['gyro']['z'], 'b-', label='Z')
    axes[0].set_title('Gyroscope Data')
    axes[0].set_ylabel('Angular Velocity (rad/s)')
    axes[0].legend()
    axes[0].grid(True)
    
    # Plot Accelerometer data
    axes[1].plot(timestamps, imu_data['accel']['x'], 'r-', label='X')
    axes[1].plot(timestamps, imu_data['accel']['y'], 'g-', label='Y')
    axes[1].plot(timestamps, imu_data['accel']['z'], 'b-', label='Z')
    axes[1].set_title('Accelerometer Data')
    axes[1].set_ylabel('Acceleration (m/s²)')
    axes[1].legend()
    axes[1].grid(True)
    
    # Plot Magnetometer data
    axes[2].plot(timestamps, imu_data['mag']['x'], 'r-', label='X')
    axes[2].plot(timestamps, imu_data['mag']['y'], 'g-', label='Y')
    axes[2].plot(timestamps, imu_data['mag']['z'], 'b-', label='Z')
    axes[2].set_title('Magnetometer Data')
    axes[2].set_ylabel('Magnetic Field (µT)')
    axes[2].legend()
    axes[2].grid(True)
    
    # Plot Orientation data
    axes[3].plot(timestamps, imu_data['orientation']['roll'], 'r-', label='Roll (X)')
    axes[3].plot(timestamps, imu_data['orientation']['pitch'], 'g-', label='Pitch (Y)')
    axes[3].plot(timestamps, imu_data['orientation']['yaw'], 'b-', label='Yaw (Z)')
    axes[3].set_title('Orientation (Euler Angles)')
    axes[3].set_ylabel('Angle (rad)')
    axes[3].set_xlabel('Time (s)')
    axes[3].legend()
    axes[3].grid(True)
    
    plt.tight_layout()
    plt.savefig('imu_time_series.png', dpi=300)
    plt.show()

def analyze_orientation_distribution(imu_data):
    """Analyze the distribution of orientation data around the median."""
    # Get orientation data
    roll = imu_data['orientation']['roll']
    pitch = imu_data['orientation']['pitch']
    yaw = imu_data['orientation']['yaw']
    
    # Calculate statistics
    orientation_stats = {
        'Roll (X)': {
            'mean': np.mean(roll),
            'median': np.median(roll),
            'std': np.std(roll)
        },
        'Pitch (Y)': {
            'mean': np.mean(pitch),
            'median': np.median(pitch),
            'std': np.std(pitch)
        },
        'Yaw (Z)': {
            'mean': np.mean(yaw),
            'median': np.median(yaw),
            'std': np.std(yaw)
        }
    }
    
    # Print statistics
    print("\nOrientation Statistics:")
    for angle, stats_vals in orientation_stats.items():
        print(f"{angle}:")
        print(f"  Mean: {stats_vals['mean']:.4f} rad")
        print(f"  Median: {stats_vals['median']:.4f} rad")
        print(f"  Standard Deviation: {stats_vals['std']:.4f} rad")
    
    # Plot histograms
    fig, axes = plt.subplots(3, 1, figsize=(10, 12))
    
    # Roll histogram
    roll_centered = roll - orientation_stats['Roll (X)']['median']
    axes[0].hist(roll_centered, bins=50, alpha=0.7, color='r')
    axes[0].axvline(0, color='k', linestyle='dashed', linewidth=1)
    axes[0].axvline(orientation_stats['Roll (X)']['mean'] - orientation_stats['Roll (X)']['median'], 
                   color='blue', linestyle='dashed', linewidth=1, label='Mean')
    axes[0].set_title('Roll (X) Distribution Around Median')
    axes[0].set_xlabel('Roll - Median (rad)')
    axes[0].set_ylabel('Frequency')
    axes[0].legend()
    
    # Pitch histogram
    pitch_centered = pitch - orientation_stats['Pitch (Y)']['median']
    axes[1].hist(pitch_centered, bins=50, alpha=0.7, color='g')
    axes[1].axvline(0, color='k', linestyle='dashed', linewidth=1)
    axes[1].axvline(orientation_stats['Pitch (Y)']['mean'] - orientation_stats['Pitch (Y)']['median'], 
                   color='blue', linestyle='dashed', linewidth=1, label='Mean')
    axes[1].set_title('Pitch (Y) Distribution Around Median')
    axes[1].set_xlabel('Pitch - Median (rad)')
    axes[1].set_ylabel('Frequency')
    axes[1].legend()
    
    # Yaw histogram
    yaw_centered = yaw - orientation_stats['Yaw (Z)']['median']
    axes[2].hist(yaw_centered, bins=50, alpha=0.7, color='b')
    axes[2].axvline(0, color='k', linestyle='dashed', linewidth=1)
    axes[2].axvline(orientation_stats['Yaw (Z)']['mean'] - orientation_stats['Yaw (Z)']['median'], 
                   color='blue', linestyle='dashed', linewidth=1, label='Mean')
    axes[2].set_title('Yaw (Z) Distribution Around Median')
    axes[2].set_xlabel('Yaw - Median (rad)')
    axes[2].set_ylabel('Frequency')
    axes[2].legend()
    
    plt.tight_layout()
    plt.savefig('orientation_histograms.png', dpi=300)
    plt.show()
    
    # Perform distribution fitting
    distribution_types = ['norm', 'cauchy', 't']
    
    for angle_name, angle_data in zip(['Roll (X)', 'Pitch (Y)', 'Yaw (Z)'], 
                                      [roll_centered, pitch_centered, yaw_centered]):
        print(f"\nDistribution fitting for {angle_name}:")
        
        for dist_name in distribution_types:
            try:
                # Fit the distribution using scipy.stats
                params = getattr(stats, dist_name).fit(angle_data)
                
                # Calculate the KS test
                ks_stat, p_value = stats.kstest(angle_data, dist_name, params)
                
                print(f"  {dist_name.capitalize()} distribution:")
                print(f"    KS statistic: {ks_stat:.6f}")
                print(f"    p-value: {p_value:.6f}")
                if p_value > 0.05:
                    print(f"    The data follows a {dist_name.capitalize()} distribution (p > 0.05)")
                else:
                    print(f"    The data does not follow a {dist_name.capitalize()} distribution (p < 0.05)")
            except Exception as e:
                print(f"  Error fitting {dist_name} distribution: {e}")

def analyze_sensor_data(imu_data):
    """Analyze statistical properties of all sensor data."""
    sensor_groups = [
        ('Gyroscope', imu_data['gyro']),
        ('Accelerometer', imu_data['accel']),
        ('Magnetometer', imu_data['mag']),
        ('Orientation', imu_data['orientation'])
    ]
    
    print("\nSensor Data Statistics:")
    
    for group_name, group_data in sensor_groups:
        print(f"\n{group_name} Statistics:")
        
        for axis_name, axis_data in group_data.items():
            if axis_name in ['roll', 'pitch', 'yaw']:
                axis_label = {'roll': 'Roll (X)', 'pitch': 'Pitch (Y)', 'yaw': 'Yaw (Z)'}[axis_name]
            else:
                axis_label = f"{axis_name.upper()}"
                
            mean_val = np.mean(axis_data)
            median_val = np.median(axis_data)
            std_val = np.std(axis_data)
            
            print(f"  {axis_label}:")
            print(f"    Mean: {mean_val:.4f}")
            print(f"    Median: {median_val:.4f}")
            print(f"    Standard Deviation: {std_val:.4f}")

def plot_all_data_analysis(imu_data):
    """Perform all the analysis and plotting."""
    try:
        # Plot time series data
        plot_time_series(imu_data)
        
        # Analyze all sensor data statistics
        analyze_sensor_data(imu_data)
        
        # Analyze orientation distribution specifically
        analyze_orientation_distribution(imu_data)
        
    except Exception as e:
        print(f"Error in plot_all_data_analysis: {e}")
        import traceback
        traceback.print_exc()

# Main execution
if __name__ == "__main__":
    try:
        # Initialize ROS2 (necessary for deserialization)
        rclpy.init()
        
        # Path to your bag file
        bag_path = "/home/pb/LAB3/data/NewStat/imu_datatopic/imu_datatopic_0.db3"
        bag_path = os.path.expanduser(bag_path)
        
        # Read the bag file
        imu_data = read_ros2_bag(bag_path)
        
        if imu_data:
            # Perform all analyses
            plot_all_data_analysis(imu_data)
        
        # Shutdown ROS2
        rclpy.shutdown()
    except Exception as e:
        print(f"Error in main execution: {e}")
        import traceback
        traceback.print_exc()
        # Ensure ROS2 is shutdown even if an error occurs
        try:
            rclpy.shutdown()
        except:
            pass
