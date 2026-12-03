# 05 · ROS 2 Software Architecture

[← Back to README](../README.md)

The software runs on **Ubuntu with ROS 2 Jazzy** (Python 3.12). It is split into two ROS 2 packages I wrote, plus the official SLAMTEC LiDAR driver.

```
ros2_ws/src/
├── lidar_reader/          # robot behaviour (ament_python)
│   └── lidar_reader/
│       ├── lidar_obstacle_avoidance.py   ← main avoidance node
│       ├── qr_code_follower.py           ← main following node
│       ├── lidar_steering.py             ← earlier, simpler avoidance prototype
│       └── lidar_angles.py               ← debug tool: prints angle/distance pairs
├── lidar_ui/              # operator dashboard (ament_python)
│   └── lidar_ui/gui_app.py
└── rplidar_ros/           # NOT in this repo – clone from Slamtec (see setup)
```

## Executables

| Package | Command | What it does |
|---|---|---|
| `rplidar_ros` | `ros2 launch rplidar_ros rplidar_c1_launch.py` | Reads the C1 over `/dev/lidar` and publishes `sensor_msgs/LaserScan` on `/scan` |
| `lidar_reader` | `ros2 run lidar_reader lidar_obstacle_avoidance` | Avoidance behaviour → serial commands + status topic |
| `lidar_reader` | `ros2 run lidar_reader qr_code_follower` | QR lock-on and follow → serial commands + status topic |
| `lidar_reader` | `ros2 run lidar_reader lidar_steering` | First prototype: 3 sectors, single threshold |
| `lidar_reader` | `ros2 run lidar_reader lidar_angles` | Prints every valid reading between 0° and 180° (for checking the mount angle) |
| `lidar_ui` | `ros2 run lidar_ui lidar_ui` | PyQt5 dashboard that starts and stops everything above |

## Topics

| Topic | Type | Publisher | Subscriber | Content |
|---|---|---|---|---|
| `/scan` | `sensor_msgs/LaserScan` | `rplidar_node` | avoidance, steering, angles | 360° scan |
| `/obstacle_avoidance/status` | `std_msgs/String` (JSON) | `lidar_obstacle_avoidance` | `lidar_ui` | `front_min`, `left_front_min`, `right_front_min`, `left_side_avg`, `right_side_avg`, `desired_steer`, `current_steering`, `speed` |
| `/qr_follower/status` | `std_msgs/String` (JSON) | `qr_code_follower` | `lidar_ui` | `qr_detected`, `qr_position_x`, `qr_size`, `steering`, `speed`, `qr_data` |

JSON inside a `String` message was chosen over custom `.msg` types. It keeps both packages pure Python with no message package to build, and the dashboard can show any new field without being rebuilt.

## Device names

The code opens fixed device paths. These are created with **udev rules** (see [setup](10-setup-and-run.md#3-udev-rules-stable-device-names)), so the robot works whichever USB port each device is plugged into:

| Path | Device |
|---|---|
| `/dev/arduino` | Arduino Uno (115200 baud) |
| `/dev/lidar` | RPLiDAR C1 (460800 baud) |
| `/dev/video0` | USB camera |

## Talking to the Arduino

Every behaviour node follows the same pattern:

```python
self.ser = serial.Serial('/dev/arduino', 115200, timeout=1)
time.sleep(2)                      # Uno resets when the port opens
...
if cmd != self.last_steering_cmd:  # only send on change → no serial spam
    self.ser.write(cmd.encode())
```

Commands are sent **only when they change** and steering is rate-limited (`MIN_CMD_INTERVAL = 0.15 s`). The Arduino needs ~550 ms to finish a steering pulse, so flooding it would only fill its buffer.

## Evolution: `lidar_steering` → `lidar_obstacle_avoidance`

| | `lidar_steering` (v1) | `lidar_obstacle_avoidance` (v2) |
|---|---|---|
| Sectors | 3 (left / front / right) | 5 (side, front-side, front on each side) |
| Distance zones | 1 m / 2 m | 0.5 m critical · 1 m close · 2 m safe · 0.8 m side clearance |
| Stuck recovery | no | yes, flips direction after 10 critical scans |
| Wall following | no | yes, steers away from a side closer than 0.8 m |
| Auto-centre | no | yes, after 2 s of clear path |
| Status topic for GUI | no | yes |
| Clean shutdown | no | sends `0` + `S` |

Next: [06 · LiDAR obstacle avoidance →](06-lidar-obstacle-avoidance.md)
