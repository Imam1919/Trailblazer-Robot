# 07 · QR Object Following

[← Back to README](../README.md) · Source: [`qr_code_follower.py`](../ros2_ws/src/lidar_reader/lidar_reader/qr_code_follower.py)

The robot follows a person who carries or wears a **QR code**. A QR code is easy to detect quickly on a CPU, works with any phone screen or printed sheet, and carries an ID so the robot knows what it locked onto.

![Object following setup and output](images/qr-setup-and-output.png)

## Camera setup

```python
cv2.VideoCapture('/dev/video0')
FOURCC = MJPG, 1280 × 720 @ 30 FPS
frame = cv2.rotate(frame, cv2.ROTATE_180)   # camera is mounted upside-down
```

- **MJPG** lets the USB camera deliver 720p at 30 FPS. Raw YUYV at that resolution is usually limited to a much lower frame rate over USB 2.0.
- The camera sits on the **steering rod**, so it turns with the front wheel and keeps looking where the robot is heading.
- Frames are processed in a ROS 2 timer every **33 ms** (about 30 FPS).
- Detection uses OpenCV's built-in `cv2.QRCodeDetector().detectAndDecode()`, which returns the payload and the 4 corner points.

## Two modes: scan → follow

```mermaid
stateDiagram-v2
    [*] --> SCANNING
    SCANNING --> SCANNING: no QR / QR smaller than 50 px → counter = 0
    SCANNING --> LOCKED: same QR seen 10 frames in a row
    LOCKED --> FOLLOWING: operator presses S
    FOLLOWING --> FOLLOWING: QR visible → steer + set speed
    FOLLOWING --> STOPPED: QR lost for more than 2 s → speed 0, centre
    STOPPED --> FOLLOWING: QR found again
    FOLLOWING --> SCANNING: operator presses R (stop + rescan)
    SCANNING --> [*]: Q quits
```

**Why lock on over 10 frames?** A single-frame detection can be a false positive. Ten frames in a row (about 0.3 s) means a real QR code is steadily in view before the robot is allowed to move.

| First setup: lock on | Locked, ready to follow |
|---|---|
| ![First setup](images/qr-first-setup.jpg) | ![Decision](images/qr-decision-making.jpg) |

## Steering: where is the QR in the frame?

The horizontal position of the QR centre is normalised from 0 (left edge) to 1 (right edge):

```
 0 ───────── 0.35 ─────────── 0.65 ───────── 1
 │    LEFT    │     STRAIGHT     │   RIGHT    │
 │  send 'L'  │ deadzone: 'S'    │  send 'R'  │
```

| QR position | Command |
|---|---|
| `< 0.35` | `L` |
| `0.35 – 0.65` | `S` (deadzone) |
| `> 0.65` | `R` |

The report describes four zones (left, centre-left, centre-right, right). The two centre zones together form this deadzone. The robot keeps going straight while the target drifts a little, so it doesn't jerk the load around, and only turns once the target clearly leaves the middle third.

| Going forward | Going right | Going left |
|---|---|---|
| ![Forward](images/qr-forward.jpg) | ![Right](images/qr-right.jpg) | ![Left](images/qr-left.jpg) |

## Speed: how big is the QR?

The robot has no depth camera, so the **apparent size** of the QR code (the average of its bounding-box width and height in pixels) stands in for distance. A bigger code means a closer target:

| QR size | Meaning | Speed level |
|---|---|---|
| > 300 px | very close | `2` |
| > 150 px | close | `4` |
| > 80 px | medium | `6` |
| ≤ 80 px | far | `7` |
| < 50 px | too small, ignored | – |

This keeps the robot about **1–2 m** behind the person. It slows down as it catches up and speeds up as they walk away.

## Losing the target

- For the first 2 s without a QR code, the robot keeps its last command and the screen shows `Searching… (1.3s)`.
- After **2 s** it sends speed `0` and steering `S` and shows **QR CODE LOST – STOPPED**. It starts moving again as soon as the code comes back into view.

## On-screen display

The node opens its own OpenCV window, `QR Code Follower`, next to the dashboard. The window draws:

- the QR outline and centre point,
- the centre line and the 35% / 65% threshold lines,
- a steering arrow, the speed, the QR size and the position %,
- keyboard hints: `S` start · `R` reset · `Q` quit.

A JSON status is published on `/qr_follower/status` for the [dashboard](08-control-dashboard.md).

## Demo

A phone screen recording of the dashboard while the robot follows the QR code. It shows the camera window with the thresholds and the live log of position, size, steering and speed for each frame:

![Object following demo](images/demo-object-following.gif)

[▶ Full video (2:12)](../media/videos/02-object-following-qr.mp4)

## Results and limitations

- About **92%** detection accuracy in normal indoor light, and about 90% tracking success in controlled indoor tests.
- Keeps up with walking speed (about 1.2 m/s). Each frame takes about 80–120 ms, and the response time is about 0.2 s.
- Low light (under ~100 lux) drops detection to about 75%. Direct sunlight causes glare.
- In follow mode the node steers toward **any** QR code it sees. It doesn't yet check that the payload matches the locked one (`target_qr_data`), so two codes in view can confuse it. This is a simple next fix.

## Flowchart (from the report)

![Object following flowchart](images/flowchart-object-following.png)

Next: [08 · Control dashboard →](08-control-dashboard.md)
