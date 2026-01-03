# Robot Sensing and Navigation

This repository contains the coursework and laboratory projects for the **Robot Sensing and Navigation** course. The projects demonstrate proficiency in **ROS 2**, sensor integration, data analysis, and computer vision algorithms.

## Table of Contents

- [Overview](#overview)
- [Labs](#labs)
  - [Lab 0: Introduction to ROS 2](#lab-0-introduction-to-ros-2)
  - [Lab 1: GPS Driver Implementation](#lab-1-gps-driver-implementation)
  - [Lab 2: GNSS Data Analysis](#lab-2-gnss-data-analysis)
  - [Lab 3: IMU Driver & Analysis](#lab-3-imu-driver--analysis)
  - [Lab 4: Dead Reckoning Navigation](#lab-4-dead-reckoning-navigation)
  - [Lab 5: Computer Vision - Mosaicing & Calibration](#lab-5-computer-vision---mosaicing--calibration)
- [Technologies Used](#technologies-used)
- [Setup and Usage](#setup-and-usage)

## Overview

These projects focus on the fundamental aspects of mobile robotics, specifically exploring how robots perceive their environment and navigate within it. The coursework covers the entire pipeline from raw sensor data acquisition (drivers) to processing (analysis/filtering) and application (localization/mapping).

> **Note**: Detailed technical reports for Labs 2, 3, 4, and 5 can be found as `Report.pdf` within their respective directories.

## Labs

### [Lab 0: Introduction to ROS 2](./LAB0)
**Objective**: Basic setup and understanding of the ROS 2 ecosystem.
- Designed a basic Publisher/Subscriber package (`py_pubsub`).
- Explored ROS 2 concepts: Nodes, Topics, Services, and `turtlesim`.

### [Lab 1: GPS Driver Implementation](./LAB1)
**Objective**: Interfacing with a GPS sensor using ROS 2.
- **`gps_driver`**: A custom Python-based ROS 2 driver that reads raw NMEA data from a serial port, parses GPGGA strings, and publishes `NavSatFix` messages.
- **`gps_drive`**: Practical driving test scripts/data collection.

### [Lab 2: GNSS Data Analysis](./LAB2)
**Objective**: Statistical analysis of collected GPS data.
- Analyzed occlusion and open-sky datasets to evaluate the precision and accuracy of the GPS module.
- Calculated metrics such as standard deviation and error ellipses to characterize sensor noise.

### [Lab 3: IMU Driver & Analysis](./LAB3)
**Objective**: Inertial Measurement Unit (IMU) integration.
- **`imu_driver`**: Custom driver to interface with an IMU sensor, converting raw string data into standard `sensor_msgs/Imu` messages.
- **`analysis`**: Allan Variance analysis to characterize IMU noise parameters (random walk, bias instability).

### [Lab 4: Dead Reckoning Navigation](./LAB4)
**Objective**: Navigation without GPS (Dead Reckoning).
- Integrated IMU (Magnetometer/Accelerometer) data to estimate trajectory.
- Implemented sensor fusion techniques (Complementary Filter/Hard-Iron Calibration) to improve heading estimation.
- Evaluated the drift over time compared to ground truth.

### [Lab 5: Computer Vision - Mosaicing & Calibration](./LAB5)
**Objective**: Camera calibration and image stitching.
- **Camera Calibration**: Used MATLAB to determine intrinsic and extrinsic camera parameters and correct lens distortion.
- **Image Mosaicing**: Implemented Harris Corner Detection and feature matching to stitch multiple images into a panoramic mosaic.

## Technologies Used

- **Languages**: Python, MATLAB, C++
- **Middleware**: ROS 2 (Robot Operating System)
- **Libraries**: `pyserial`, `numpy`, `matplotlib`, `scipy`, `opencv` (conceptually), MATLAB Toolboxes.
- **Hardware**: GNSS Pucks, IMUs, Monocular Cameras.

## Setup and Usage

Most labs are structured as standard ROS 2 workspaces.

1.  **Build a Lab Workspace**:
    ```bash
    cd LABx
    colcon build --symlink-install
    source install/setup.bash
    ```

2.  **Run a Driver**:
    ```bash
    ros2 run <package_name> <node_name>
    ```

*Refer to specific Lab directories for detailed run instructions.*
