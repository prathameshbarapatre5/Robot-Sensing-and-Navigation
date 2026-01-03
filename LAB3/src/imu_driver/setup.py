from setuptools import find_packages, setup
import os
from glob import glob

package_name = 'imu_driver'

setup(
    name=package_name,
    version='0.0.1',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
	(os.path.join('share', package_name, 'launch'), glob('launch/*.py')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='pb',
    maintainer_email='pb@todo.todo',
    description='ROS2 Driver for VectorNAV IMU',
    license='MIT',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
		'imu_driver = imu_driver.imu_driver:main',
        ],
    },
)
