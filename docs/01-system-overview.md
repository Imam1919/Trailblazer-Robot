# 01 · System Overview

[← Back to README](../README.md)

## The problem

People spend a lot of effort pushing trolleys, carrying groceries, moving farm supplies or hauling tools around a warehouse. Commercial following robots and AGVs exist, but they cost too much for small shops, farms or homes. The goal of Trailblazer was to show that a **useful autonomous carrier can be built from off-the-shelf parts for about RM 1,300**.

## Objectives

| # | Objective | Result |
|---|---|---|
| 1 | Build an intelligent **object-following** system using camera-based image processing | QR-code follower with OpenCV, keeping 1–2 m from the target |
| 2 | Build **obstacle detection and avoidance** using LiDAR (plus ultrasonic sensors in the report design) | RPLiDAR C1 node with 5 sectors and 3 distance zones |
| 3 | Add a **load-carrying** mechanism (target 20 kg) | Reinforced platform, 150 kg static and ~100 kg operating |

## Architecture

The system is split into a **brain** (the mini PC) and **muscles** (the Arduino):

```mermaid
flowchart TB
    subgraph Sensors
        L[RPLiDAR C1<br/>/dev/lidar · 460800 baud]
        C[USB HD camera<br/>/dev/video0 · 1280x720 MJPG]
    end
    subgraph MiniPC[Mini PC: Ubuntu + ROS 2 Jazzy]
        D[rplidar_node<br/>publishes /scan]
        A[lidar_obstacle_avoidance]
        Q[qr_code_follower]
        G[lidar_ui dashboard]
        D -- LaserScan /scan --> A
        A -- /obstacle_avoidance/status JSON --> G
        Q -- /qr_follower/status JSON --> G
    end
    L --> D
    C --> Q
    C -. manual mode preview .-> G
    A -- serial --> U
    Q -- serial --> U
    G -- serial manual mode --> U
    U[Arduino Uno<br/>/dev/arduino · 115200 baud]
    U --> R[4 relays → 12 V steering motor]
    U --> M[PWM → motor driver → 24 V drive motor]
```

Only **one mode runs at a time**. The dashboard checks that no other mode is running before it starts a new one, so two nodes never try to drive the Arduino at the same time.

### Block diagram (from the report)

![Block diagram](images/block-diagram.png)

## Operating modes

The final report designs five modes. This code release implements three of them; the other two exist as flowcharts in the report.

| Mode | Sensors | In this code? | Description |
|---|---|---|---|
| **Obstacle avoidance** | LiDAR | ✅ `lidar_obstacle_avoidance` | Drives forward and steers around anything within 2 m. Slows at 1 m and stops below 0.5 m. Called "presenting mode" in the report, for moving around an event while avoiding people. |
| **Object following** | Camera | ✅ `qr_code_follower` | Locks onto a QR code shown to the camera, then steers toward it and sets speed from how big the code looks. |
| **Manual control** | Camera (view only) | ✅ dashboard page | Hold-to-drive buttons, a speed slider and a live camera feed. It can also be ridden as a scooter. |
| Object following + obstacle avoidance | Camera + LiDAR | 📝 flowchart | Camera tracks the QR code, LiDAR overrides it whenever an obstacle is close (safety first). |
| Line following + waypoint navigation | Camera + LiDAR | 📝 flowchart | Follows a floor line and stops at named QR waypoints for a set wait time. |

The system flowchart and each mode's flowchart:

| | |
|---|---|
| ![System flowchart](images/flowchart-system.png) | ![Presenting mode](images/flowchart-presenting-mode.png) |
| ![Object following](images/flowchart-object-following.png) | ![Following + avoidance](images/flowchart-following-avoidance.png) |
| ![Line following](images/flowchart-line-following.png) | ![Manual mode](images/flowchart-manual-mode.png) |
| ![Arduino and power](images/flowchart-arduino-and-power.png) | ![Safety monitoring](images/flowchart-safety.png) |

## Why these design choices

- **Mini PC instead of a Raspberry Pi 4:** cheaper for the performance (RM 387), and an i5 can run OpenCV at 30 FPS together with ROS 2.
- **QR code as the "object":** QR codes are easy to detect reliably and carry an ID, so the robot can't confuse its target with a random person. My first plan was a UWB tag (DW1000), but the module burned out during testing and there was no budget or time for a replacement (see [development journey](12-development-journey.md)).
- **Arduino for motor control:** it keeps the timing-critical relay switching off the PC. If the PC is busy, the steering pulse still ends on time.
- **One-character serial protocol:** easy to debug from any serial monitor (type `L`, `R`, `S`, `0`–`9`).

Next: [02 · Mechanical design →](02-mechanical-design.md)
