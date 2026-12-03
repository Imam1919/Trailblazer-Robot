# 08 · Control Dashboard (GUI)

[← Back to README](../README.md) · Source: [`gui_app.py`](../ros2_ws/src/lidar_ui/lidar_ui/gui_app.py)

The operator never has to type a ROS command. A **PyQt5** desktop app (`ros2 run lidar_ui lidar_ui`) is the robot's front panel.

## Pages

```mermaid
flowchart LR
    S[Start page] -->|🛡️ LIDAR Obstacle Avoidance| D[LiDAR dashboard]
    S -->|🎯 Object Tracing| Q[QR follower dashboard]
    S -->|🎮 Manual Control| M[Manual control page]
    D -->|Stop| S
    Q -->|Stop| S
    M -->|Exit| S
```

| Page | Shows | Data source |
|---|---|---|
| **Start** | Three big mode buttons and a status line | – |
| **LiDAR dashboard** | Front, front-left, front-right minimums, side averages, steering decision (colour-coded), speed, scrolling log | `/obstacle_avoidance/status` |
| **QR dashboard** | QR detected?, position, size, steering, speed, decoded QR text, log | `/qr_follower/status` |
| **Manual control** | Live 640×480 camera feed, vertical speed slider (0–9), **GO FORWARD** (hold), **STOP**, **⬅ LEFT** / **RIGHT ➡** (hold), log | Camera + Arduino serial |

## How it starts and stops modes

The GUI doesn't import the behaviour nodes. It **launches them as separate processes**, exactly as you would in a terminal:

```python
CMD_LIDAR_LAUNCH  = "ros2 launch rplidar_ros rplidar_c1_launch.py"
CMD_AVOIDANCE_RUN = "ros2 run lidar_reader lidar_obstacle_avoidance"
CMD_QR_FOLLOWER   = "ros2 run lidar_reader qr_code_follower"

subprocess.Popen(["/bin/bash", "-lc", f"source /opt/ros/jazzy/setup.bash && "
                  f"source ~/ros2_ws/install/setup.bash && {cmd}"],
                 preexec_fn=os.setsid)        # new process group
```

- Each mode runs in its **own process group** (`os.setsid`).
- **Stop** sends `SIGINT` to the whole group, like pressing Ctrl+C. That lets each node run its clean shutdown, which sends `0` + `S` to the Arduino. If a process is still alive after a timeout, it gets `SIGKILL`.
- Only one mode can run at a time. Clicking a second mode shows *"A system is already running"*.
- Closing the window (or Ctrl+C on the GUI) stops whatever mode is active first.

## Receiving live data without freezing the UI

ROS 2 and Qt both want their own event loop. Instead of using threads, the GUI calls `rclpy.spin_once(..., timeout_sec=0)` from a **20 ms `QTimer`**, so ROS callbacks run inside Qt's loop and can update widgets directly.

The camera in manual mode runs in a `QThread` (`CameraThread`) that emits frames with a Qt signal. That way a slow camera read never blocks a button press.

## Manual mode controls

| Control | Press | Release |
|---|---|---|
| GO FORWARD | sends the slider speed (`0`–`9`) | sends `0` |
| ⬅ LEFT | sends `L` | sends `S` |
| RIGHT ➡ | sends `R` | sends `S` |
| STOP | slider → 0, sends `0` | – |

**Hold-to-drive** works as a dead-man switch: as soon as the operator lets go of GO FORWARD, the robot stops.

![Manual remote-control mode](images/manual-remote-control.jpg)

<img src="images/demo-manual-control.gif" width="400" alt="Manual control demo">

[▶ Full manual-control video](../media/videos/01-manual-control.mp4)

## Remote access

No custom mobile app was needed. **AnyDesk** runs on the mini PC, so the dashboard can be used from a phone, tablet or laptop over Wi-Fi with about 100–200 ms delay. Touch-friendly buttons (large padding, emoji icons) were chosen with this in mind.

The robot can also be ridden as a normal scooter with its original controls, after disconnecting the steering motor (see [mechanical design](02-mechanical-design.md#lessons-learned)).

Next: [09 · Results →](09-results.md)
