To run the launcher, go to the LAB4 directory where everything was built.
Source your workspace 'source install/setup.bash'
Then do the command 'ros2 launch gps_imu_launch.py gps_port:='/dev/ttyUSB*' imu_port:='/dev/ttyUSB**'
With you ports for the GPS and IMU.
