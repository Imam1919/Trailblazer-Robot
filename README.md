# Trailblazer: Load-Carrying Robot with Object Tracking and Obstacle Avoidance

> Final Year Project (FYP2), Bachelor of Computer Engineering (Hons)
> School of Engineering and Computing, MILA University, Malaysia, 2025/2026
> **Author:** Imam Mohammed Elimam Ahamed · **Supervisor:** Ir. Chong Peng Lean

Trailblazer is a load-carrying robot I built on top of an electric scooter. It can:

- **follow a target** (a QR code) using a camera and OpenCV,
- **avoid obstacles** on its own using a SLAMTEC RPLiDAR C1,
- **carry heavy loads**: up to **150 kg** static in testing, about **100 kg** while driving,
- be **driven manually** from a touch dashboard, with a live camera view.

It runs on a mini PC (Intel Core i5, 8 GB RAM, Ubuntu + **ROS 2 Jazzy**). The PC makes the decisions and sends one-character commands over USB serial to an **Arduino Uno**, which drives the motors.

<p align="center">
  <img src="docs/images/robot-full-with-load.jpg" width="380" alt="The finished robot carrying a load">
  &nbsp;
  <img src="docs/images/design-3d.png" width="430" alt="3D design of the robot">
</p>

## 🎥 Demo

| Obstacle avoidance with a load | Following a QR code (dashboard view) | Manual control |
|---|---|---|
| <img src="docs/images/demo-obstacle-avoidance-1.gif" width="200"> | <img src="docs/images/demo-object-following.gif" width="380"> | <img src="docs/images/demo-manual-control.gif" width="300"> |
| [▶ Full video](media/videos/03-obstacle-avoidance-1.mp4) · [run 2](media/videos/04-obstacle-avoidance-2.mp4) | [▶ Full video](media/videos/02-object-following-qr.mp4) | [▶ Full video](media/videos/01-manual-control.mp4) |

All videos and descriptions: [media/videos](media/videos/README.md)

---

## How it works (one-minute version)

```mermaid
flowchart LR
    CAM[HD Camera<br/>EYD Y435] -->|USB video| PC
    LIDAR[RPLiDAR C1<br/>360° laser scanner] -->|USB serial| PC
    subgraph PC[Mini PC · Ubuntu · ROS 2 Jazzy]
        GUI[Control Dashboard<br/>PyQt5] --> AV[LiDAR Obstacle<br/>Avoidance node]
        GUI --> QR[QR Code<br/>Follower node]
        GUI --> MAN[Manual Control]
    end
    PC -->|"Serial 115200<br/>'L' 'R' 'S' '0'-'9'"| ARD[Arduino Uno]
    ARD -->|PWM pin 9| DRV[Motor driver] --> DM[24 V drive motor]
    ARD -->|4 relays| SM[12 V steering motor<br/>+ timing belt]
```

1. **Sense:** the LiDAR scans the area in front of the robot, and the camera looks for the QR code.
2. **Decide:** a Python ROS 2 node turns the sensor data into a **steering** decision (`L` / `R` / `S`) and a **speed** level (`0`–`9`).
3. **Act:** the Arduino reads those characters. It switches relays to turn the steering motor and sets a PWM value for the drive motor.

## Feature status

| Feature | Status | Where |
|---|---|---|
| LiDAR obstacle avoidance (5 sectors, 3 distance zones, recovery) | ✅ Implemented | [`lidar_obstacle_avoidance.py`](ros2_ws/src/lidar_reader/lidar_reader/lidar_obstacle_avoidance.py) |
| QR-code object following (scan → lock → follow) | ✅ Implemented | [`qr_code_follower.py`](ros2_ws/src/lidar_reader/lidar_reader/qr_code_follower.py) |
| Manual remote control with live camera | ✅ Implemented | [`gui_app.py`](ros2_ws/src/lidar_ui/lidar_ui/gui_app.py) |
| Touch dashboard to launch and stop modes | ✅ Implemented | [`gui_app.py`](ros2_ws/src/lidar_ui/lidar_ui/gui_app.py) |
| Arduino steering state machine + speed control | ✅ Implemented | [`motor_control.ino`](firmware/motor_control/motor_control.ino) |
| Remote access from phone or laptop | ✅ Through AnyDesk (no custom code) | [docs/08](docs/08-control-dashboard.md) |
| Object following **with** obstacle avoidance, line following with waypoints, presenting mode | 📝 Designed in the report (flowcharts), not in this code release | [docs/01](docs/01-system-overview.md#operating-modes) |

## Documentation

Each part of the project has its own page:

| # | Page | What it explains |
|---|---|---|
| 01 | [System overview](docs/01-system-overview.md) | Goals, architecture, operating modes, block diagram |
| 02 | [Mechanical design](docs/02-mechanical-design.md) | Scooter chassis, reinforced platform, steering and timing belt, sensor mounts |
| 03 | [Electrical design](docs/03-electrical-design.md) | 24 V power system, relays and fuses, wiring diagram, bill of materials |
| 04 | [Arduino firmware](docs/04-arduino-firmware.md) | Serial protocol and the non-blocking steering state machine |
| 05 | [ROS 2 software architecture](docs/05-ros2-software.md) | Packages, nodes, topics, device names |
| 06 | [LiDAR obstacle avoidance](docs/06-lidar-obstacle-avoidance.md) | Sector split, decision rules, debouncing |
| 07 | [QR object following](docs/07-qr-object-following.md) | Detection, lock-on, steering zones, distance from QR size |
| 08 | [Control dashboard (GUI)](docs/08-control-dashboard.md) | PyQt5 app, process management, manual mode |
| 09 | [Results and testing](docs/09-results.md) | Measured performance, photos of the robot working |
| 10 | [Setup and run](docs/10-setup-and-run.md) | Install, build, udev rules, run each mode |
| 11 | [Limitations and future work](docs/11-limitations-and-future-work.md) | What I'd improve next |
| 12 | [Development journey](docs/12-development-journey.md) | Week-by-week log and design changes I made along the way |

Full documents are in [`reports/`](reports/): the final report, the technical paper and the progress presentation.

## Repository layout

```
Trailblazer-Robot/
├── firmware/motor_control/      Arduino Uno sketch (steering relays + drive PWM)
├── ros2_ws/src/
│   ├── lidar_reader/            ROS 2 Python package: avoidance, QR follower, LiDAR tools
│   └── lidar_ui/                ROS 2 Python package: PyQt5 control dashboard
├── scripts/                     udev rules + patch for the RPLiDAR driver
├── docs/                        Documentation for each part (+ images/)
├── media/                       Demo videos and extra photos
└── reports/                     Final report, technical paper, presentation (PDF)
```

## Quick start

```bash
# Ubuntu 24.04 + ROS 2 Jazzy
git clone https://github.com/Imam1919/Trailblazer-Robot.git ~/Trailblazer-Robot
ln -s ~/Trailblazer-Robot/ros2_ws ~/ros2_ws          # the GUI expects ~/ros2_ws
git clone -b ros2 https://github.com/Slamtec/rplidar_ros.git ~/ros2_ws/src/rplidar_ros
cd ~/ros2_ws && colcon build && source install/setup.bash
ros2 run lidar_ui lidar_ui                            # opens the dashboard
```

The full steps, including udev rules for `/dev/arduino` and `/dev/lidar` and how to flash the Arduino, are in [docs/10-setup-and-run.md](docs/10-setup-and-run.md).

## Key results (from the final report)

| Metric | Target | Achieved |
|---|---|---|
| Load capacity | 20 kg | **150 kg** static, ~100 kg while driving |
| Following distance | ~1 m | 1–2 m |
| QR tracking success (indoor) | – | ~90% |
| Obstacle avoidance success (static obstacles) | – | ~97% |
| LiDAR detection range | – | 0.15–12 m |
| Total build cost | – | **RM 1,310.50** |

More detail and test conditions: [docs/09-results.md](docs/09-results.md).

## Tech stack

`ROS 2 Jazzy` · `Python 3.12` · `OpenCV` · `PyQt5` · `pyserial` · `Arduino (C++)` · `SLAMTEC RPLiDAR C1` · `Ubuntu Linux`

## License

My own code and documentation are released under the [MIT License](LICENSE). The RPLiDAR driver is **not** included here. It comes from [Slamtec/rplidar_ros](https://github.com/Slamtec/rplidar_ros) and has its own license.
