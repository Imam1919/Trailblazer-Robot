# 10 · Setup and Run

[← Back to README](../README.md)

Tested on **Ubuntu 24.04 + ROS 2 Jazzy** on an Intel Core i5 mini PC.

## 1. Install dependencies

```bash
# ROS 2 Jazzy: follow https://docs.ros.org/en/jazzy/Installation.html first
sudo apt install python3-colcon-common-extensions \
                 python3-serial python3-opencv python3-numpy python3-pyqt5
sudo usermod -aG dialout $USER     # serial-port access; log out and back in
```

## 2. Get the code and build

The dashboard sources `~/ros2_ws/install/setup.bash`, so the workspace must live at `~/ros2_ws`. Linking the repo's workspace there keeps everything under git:

```bash
git clone https://github.com/Imam1919/Trailblazer-Robot.git ~/Trailblazer-Robot
ln -s ~/Trailblazer-Robot/ros2_ws ~/ros2_ws

# LiDAR driver (third-party, not included in this repo)
git clone -b ros2 https://github.com/Slamtec/rplidar_ros.git ~/ros2_ws/src/rplidar_ros
cd ~/ros2_ws/src/rplidar_ros && git apply ~/Trailblazer-Robot/scripts/rplidar_c1_dev_lidar.patch

cd ~/ros2_ws
source /opt/ros/jazzy/setup.bash
colcon build
source install/setup.bash
```

The patch changes only one thing: the C1 launch file's default port, from `/dev/ttyUSB0` to `/dev/lidar`. If you'd rather not patch it, pass `serial_port:=/dev/lidar` when you launch.

## 3. udev rules (stable device names)

The nodes open `/dev/arduino` and `/dev/lidar`. These rules create those names whichever USB port the devices are plugged into:

```bash
sudo cp ~/Trailblazer-Robot/scripts/99-trailblazer.rules /etc/udev/rules.d/
sudo udevadm control --reload-rules && sudo udevadm trigger
ls -l /dev/arduino /dev/lidar
```

If `/dev/arduino` doesn't appear, check your board's USB IDs with `lsusb` and edit the rule. Original Unos and CH340 clones use different IDs; both are listed in the file.

## 4. Flash the Arduino

1. Open [`firmware/motor_control/motor_control.ino`](../firmware/motor_control/motor_control.ino) in the Arduino IDE.
2. Board: **Arduino Uno**. Upload.
3. Open the Serial Monitor at **115200** and you should see `Arduino Steering Controller Ready`.
4. Test with the wheels off the ground: type `3` (slow), `L`, `S`, `0`.

**Centre the front wheel by hand before powering on.** The firmware has no steering sensor and assumes it starts straight.

## 5. Run

### Easiest: the dashboard

```bash
source ~/ros2_ws/install/setup.bash
ros2 run lidar_ui lidar_ui
```

Choose **LIDAR Obstacle Avoidance**, **Object Tracing** or **Manual Control**.

### Or run each mode from a terminal

**Obstacle avoidance** (two terminals):
```bash
ros2 launch rplidar_ros rplidar_c1_launch.py
ros2 run lidar_reader lidar_obstacle_avoidance
```

**QR following:**
```bash
ros2 run lidar_reader qr_code_follower
# show a QR code until "QR CODE LOCKED!" → press S to follow, R to reset, Q to quit
```

**Debug tools:**
```bash
ros2 run lidar_reader lidar_angles          # print angle/distance pairs, 0–180°
ros2 topic echo /obstacle_avoidance/status  # watch decisions live
ros2 topic echo /qr_follower/status
```

## Safety checklist

- [ ] Wheels off the ground for the first test of any new code
- [ ] Front wheel centred by hand before power-on
- [ ] Fuses fitted on both steering motor terminals
- [ ] Someone within reach of the power switch during autonomous runs
- [ ] Load under 100 kg when steering matters

## Troubleshooting

| Problem | Fix |
|---|---|
| `could not open port /dev/arduino` | Check the udev rule (`ls -l /dev/arduino`) and that your user is in `dialout` |
| LiDAR node fails to start | Check `/dev/lidar` exists. The C1 needs **460800** baud |
| `Failed to open camera at /dev/video0` | Run `v4l2-ctl --list-devices`. Another app (e.g. manual mode) may already be using the camera |
| Robot steers the wrong way | Swap the L/R relay pairs, or swap the side sectors in code. Use `lidar_angles` to see which side 0° faces |
| Camera runs below 30 FPS | Make sure MJPG is in use (the node logs the codec at start-up) |
| GUI says "A system is already running" | Stop the current mode first |

Next: [11 · Limitations and future work →](11-limitations-and-future-work.md)
