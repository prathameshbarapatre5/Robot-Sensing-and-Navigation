import serial
import pynmea2
import utm
import rclpy
from rclpy.node import Node
from gps_drive.msg import GPSData

class GPSPublisher(Node):

    def __init__(self):
        super().__init__('driver')
        self.publisher_ = self.create_publisher(GPSData, '/gps', 10)
        timer_period = 1.0  # seconds
        self.timer = self.create_timer(timer_period, self.publish_gps_data)

        self.declare_parameter('port', '/dev/ttyUSB')
        port = self.get_parameter('port').value
        self.get_logger().info(f"Using port: {port}")

        try:
            self.ser = serial.Serial(port, 4800, timeout=1)
            self.get_logger().info(f"Connected to GPS at {self.ser.port}")
        except serial.SerialException as e:
            self.get_logger().error(f"Error opening serial port {port}: {e}")
            exit(1)

    def publish_gps_data(self):
        try:  # Wrap the entire data processing in a try block
            line = self.ser.readline().decode('utf-8').strip()

            if line.startswith('$GPGGA'):
                try:
                    msg = pynmea2.parse(line)
                    if msg.is_valid and msg.latitude and msg.longitude:
                        utm_coords = utm.from_latlon(msg.latitude, msg.longitude)
                        gps_data = GPSData()

                        gps_data.latitude = msg.latitude
                        gps_data.longitude = msg.longitude
                        gps_data.altitude = msg.altitude if hasattr(msg, 'altitude') else 0.0
                        gps_data.hdop = msg.hdop if hasattr(msg, 'hdop') else 0.0

                        gps_data.utm_easting = utm_coords[0]
                        gps_data.utm_northing = utm_coords[1]
                        gps_data.utc = msg.timestamp.strftime("%H:%M:%S") if hasattr(msg, 'timestamp') else ""
                        gps_data.zone = utm_coords[2]
                        gps_data.letter = utm_coords[3]

                        self.publisher_.publish(gps_data)
                        self.get_logger().info(f"Published GPS data: Lat: {gps_data.latitude}, Lon: {gps_data.longitude}, UTM Easting: {gps_data.utm_easting}, UTM Northing: {gps_data.utm_northing}")

                    else:
                        self.get_logger().warn("Invalid or incomplete GPS data received.")

                except pynmea2.ParseError as e:
                    self.get_logger().warn(f"Error parsing NMEA sentence: {e} - Line: {line}")
                except AttributeError as e:
                    self.get_logger().warn(f"Error accessing NMEA attribute: {e} - Line: {line}")
                except Exception as e:
                    self.get_logger().warn(f"An unexpected error occurred: {e}")
        except serial.SerialException as e:  # Catch serial exceptions
            self.get_logger().error(f"Serial port error: {e}")


def main(args=None):
    rclpy.init(args=args)
    gps_publisher = GPSPublisher()
    rclpy.spin(gps_publisher)
    gps_publisher.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
