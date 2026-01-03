#!/usr/bin/env python3
#prat
import rclpy
from rclpy.node import Node
import serial
import math
import time
from sensor_msgs.msg import Imu, MagneticField
from std_msgs.msg import Header
from imu_msgs.msg import IMUmsg
from rclpy.qos import QoSProfile

class IMUDriver(Node):
    def __init__(self):
        super().__init__('imu_driver')
        
        # Declare port parameter with no default
        self.declare_parameter('port', '')
        port = self.get_parameter('port').get_parameter_value().string_value
        
        if not port:
            self.get_logger().error('No port specified. Use: ros2 launch imu_driver imu_launch.py port:="/dev/ttyUSB0"')
            return
            
        self.get_logger().info(f'Starting IMU driver with port: {port}')
        
        # Initialize serial connection
        try:
            self.ser = serial.Serial(
                port=port,
                baudrate=115200,
                timeout=1.0
            )
            self.get_logger().info(f'Connected to {port}')
        except serial.SerialException as e:
            self.get_logger().error(f'Failed to connect to {port}: {e}')
            return
            
        # Configure IMU to output data at 40 Hz
        # Write to the appropriate register
        self.configure_imu_rate()
        
        # Create publisher for IMU data
        qos_profile = QoSProfile(depth=10)
        self.imu_pub = self.create_publisher(IMUmsg, 'imu', qos_profile)
        
        # Create timer for reading data
        self.timer = self.create_timer(0.025, self.read_imu_data)  # 40 Hz
    
    def configure_imu_rate(self):
        """Configure the VectorNav IMU to output at 40 Hz"""
        # VNWRG command to set the async output frequency to 40 Hz
        # The command to write to register 7 (async output frequency)
        command = b"$VNWRG,7,40*XX\r\n"
        
        # Calculate the checksum (replace XX with actual checksum)
        checksum = 0
        for char in command[1:-5]:  # Skip $ and *XX\r\n
            checksum ^= char
        
        # Format the checksum as a two-digit hexadecimal number
        checksum_str = f"{checksum:02X}"
        
        # Replace XX with the actual checksum
        command = command.replace(b"XX", checksum_str.encode())
        
        self.get_logger().info(f"Sending command: {command}")
        self.ser.write(command)
        
        # Wait for the IMU to process the command
        time.sleep(0.1)
        
        # Read the response
        response = self.ser.readline().decode('utf-8').strip()
        self.get_logger().info(f"Response: {response}")
    
    def read_imu_data(self):
        """Read data from the IMU and publish to ROS topics"""
        try:
            # Read a line from the serial port
            line = self.ser.readline().decode('utf-8').strip()
            
            if not line.startswith('$VNYMR'):
                return
                
            # Parse the VNYMR string
            # Format: $VNYMR,yaw,pitch,roll,magX,magY,magZ,accelX,accelY,accelZ,gyroX,gyroY,gyroZ*XX
            self.get_logger().debug(f"Received: {line}")
            
            # Create an IMUmsg instance
            imu_msg = IMUmsg()
            
            # Set header
            imu_msg.header = Header()
            imu_msg.header.stamp = self.get_clock().now().to_msg()
            imu_msg.header.frame_id = "IMU1_Frame"
            
            # Parse the data
            fields = line.split('*')[0].split(',')
            
            if len(fields) < 13:
                self.get_logger().warn(f"Invalid VNYMR string: {line}")
                return
            
            # Extract values
            yaw = float(fields[1])    # in degrees
            pitch = float(fields[2])  # in degrees
            roll = float(fields[3])   # in degrees
            
            mag_x = float(fields[4])  # in Gauss
            mag_y = float(fields[5])  # in Gauss
            mag_z = float(fields[6])  # in Gauss
            
            accel_x = float(fields[7])  # in m/s^2
            accel_y = float(fields[8])  # in m/s^2
            accel_z = float(fields[9])  # in m/s^2
            
            gyro_x = float(fields[10])  # in rad/s
            gyro_y = float(fields[11])  # in rad/s
            gyro_z = float(fields[12])  # in rad/s
            
            # Set IMU message
            imu_msg.imu = Imu()
            imu_msg.imu.header = imu_msg.header
            
            # Set linear acceleration
            imu_msg.imu.linear_acceleration.x = accel_x
            imu_msg.imu.linear_acceleration.y = accel_y
            imu_msg.imu.linear_acceleration.z = accel_z
            
            # Set angular velocity
            imu_msg.imu.angular_velocity.x = gyro_x
            imu_msg.imu.angular_velocity.y = gyro_y
            imu_msg.imu.angular_velocity.z = gyro_z
            
            #Extra Convert Euler angles to quaternion
            cy = math.cos(math.radians(yaw) * 0.5)
            sy = math.sin(math.radians(yaw) * 0.5)
            cp = math.cos(math.radians(pitch) * 0.5)
            sp = math.sin(math.radians(pitch) * 0.5)
            cr = math.cos(math.radians(roll) * 0.5)
            sr = math.sin(math.radians(roll) * 0.5)
            
            w = cy * cp * cr + sy * sp * sr
            x = cy * cp * sr - sy * sp * cr
            y = sy * cp * sr + cy * sp * cr
            z = sy * cp * cr - cy * sp * sr
            
            # Set orientation
            imu_msg.imu.orientation.w = w
            imu_msg.imu.orientation.x = x
            imu_msg.imu.orientation.y = y
            imu_msg.imu.orientation.z = z
            
            # Set magnetometer data
            imu_msg.mag_field = MagneticField()
            imu_msg.mag_field.header = imu_msg.header
            
            # Convert Gauss to Tesla (1 Gauss = 1e-4 Tesla)
            imu_msg.mag_field.magnetic_field.x = mag_x * 1e-4
            imu_msg.mag_field.magnetic_field.y = mag_y * 1e-4
            imu_msg.mag_field.magnetic_field.z = mag_z * 1e-4
            
            # Store raw string for debugging
            imu_msg.raw_string = line
            
            # Publish the message
            self.imu_pub.publish(imu_msg)
            
        except Exception as e:
            self.get_logger().error(f"Error reading IMU data: {e}")

def main(args=None):
    rclpy.init(args=args)
    node = IMUDriver()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        # Clean up
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
