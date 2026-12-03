# 06 · LiDAR Obstacle Avoidance

[← Back to README](../README.md) · Source: [`lidar_obstacle_avoidance.py`](../ros2_ws/src/lidar_reader/lidar_reader/lidar_obstacle_avoidance.py)

## Sensor: SLAMTEC RPLiDAR C1

| Spec | Value |
|---|---|
| Scan | 360°, ~8–10 Hz |
| Range | 0.15 – 12 m |
| Accuracy | about ±2 cm within 6 m |
| Interface | USB serial, 460800 baud |

### Using 180° of a 360° sensor

The LiDAR shares a bracket with the steering motor ([mechanical design](02-mechanical-design.md#5-sensor-mounts-one-turns-with-the-wheel-one-doesnt)), so the robot's own frame blocks half of the scan. The sensor is mounted **on its side**, and only the 0°–180° half that faces forward is used. **90° is straight ahead.**

The `lidar_angles` tool prints each valid reading in that range, which makes it easy to check the mount. The report includes a live polar view of the scan, with obstacles drawn as red lines:

<img src="images/lidar-output.png" width="240" alt="LiDAR output">

## Step 1: split the scan into 5 sectors

```
                    90° (front)
          left_front  │  right_front
             45–75°   │   105–135°
                 ╲ front 75–105° ╱
  left_side 0–45° ──── ROBOT ──── right_side 135–180°
```

| Sector | Angles | Metric used |
|---|---|---|
| `left_side` | 0° – 45° | **average** distance |
| `left_front` | 45° – 75° | **minimum** distance |
| `front` | 75° – 105° | **minimum** distance |
| `right_front` | 105° – 135° | **minimum** distance |
| `right_side` | 135° – 180° | **average** distance |

Readings outside `range_min`..`range_max` (no return, too close) are thrown away.

**Why min vs average?** Ahead of the robot, the **closest** point is what matters: a single chair leg is enough to crash into. On the sides, an **average** gives a smoother sense of "which side is more open" and isn't thrown off by one stray reading.

> **Note:** the names `left_*` / `right_*` are the ones used in the code. The report describes 0° as the robot's far right. Because the LiDAR is mounted on its side, run `lidar_angles` on your own build to confirm which side 0° faces.

## Step 2: decide using distance zones

Each scan goes through `decide_action()`, which returns a steering command and a speed:

| Zone | Condition | Steering | Speed |
|---|---|---|---|
| 🔴 **Critical** | `front < 0.5 m` | Turn toward the more open front sector (needs 0.2 m more space, else use the side averages) | `0` (stop) |
| 🟠 **Close** | `front < 1.0 m` | Same, with a 0.3 m margin | `4` |
| 🟡 **Moderate** | `front < 2.0 m` | Turn only if one side is clearly more open (0.2 m), else `S` | `5` |
| 🟢 **Clear** | otherwise | Keep away from walls: if a side average is under 0.8 m, steer away from it; else `S` | `7` |

The **margins** (0.2 m / 0.3 m) act as hysteresis. Without them, two almost-equal sides would make the robot flip left-right-left on every scan.

### Stuck recovery

If the robot stays in the critical zone for **more than 10 scans in a row** (about 1 s), it is probably boxed in. It then turns the **opposite** way from its last turn and resets the counter.

### Auto-centre

Once the path has been clear for **2 seconds**, steering is forced back to `S`. This stops the open-loop steering from drifting.

## Step 3: send commands carefully

```python
MIN_CMD_INTERVAL = 0.15   # seconds
```

- Steering is only sent when it **changes** (and at most every 0.15 s).
- Speed is only sent when it **changes**.

The Arduino takes about 550 ms per steering pulse and ignores new steering while it is busy. Sending the same command 10 times a second would do nothing useful, so the node only sends changes.

## Step 4: report status

Every scan publishes a JSON status on `/obstacle_avoidance/status`, which the [dashboard](08-control-dashboard.md) shows live:

```json
{"front_min": 1.42, "left_front_min": 2.10, "right_front_min": 0.95,
 "left_side_avg": 1.8, "right_side_avg": 0.7,
 "desired_steer": "L", "current_steering": "L", "speed": "5"}
```

## Safe shutdown

When the node is destroyed it writes `0` (stop) and `S` (centre) to the Arduino before closing the port.

## Demo

The robot avoiding obstacles in a car park while carrying a car tyre:

| Run 1 | Run 2 |
|---|---|
| <img src="images/demo-obstacle-avoidance-1.gif" width="220"> | <img src="images/demo-obstacle-avoidance-2.gif" width="220"> |
| [▶ Full video](../media/videos/03-obstacle-avoidance-1.mp4) | [▶ Full video](../media/videos/04-obstacle-avoidance-2.mp4) |

## Results

- About **97%** success avoiding static obstacles (corridors, doorways, cluttered rooms).
- Zero collisions reported over **50+ hours** of indoor testing.
- Known weak spots: mirrors and polished metal (false readings), glass (missed), very thin poles or cables.

| Presenting / avoidance mode output | Flowchart |
|---|---|
| ![Output](images/mode-presenting-output.jpg) | ![Flowchart](images/flowchart-presenting-mode.png) |

Next: [07 · QR object following →](07-qr-object-following.md)
