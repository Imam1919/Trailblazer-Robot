# 12 · Development Journey

[← Back to README](../README.md)

How the project actually came together, from my FYP2 logbook (September 2025 semester), including the decisions that changed along the way.

## Week by week

| Week | Work |
|---|---|
| 1 | Listed every part needed (mini PC, camera, LiDAR, motors, batteries) and drew a first connection diagram |
| 2 | Built the platform on the electric scooter: plywood with welded steel bars, extra wheels for stability, and a steering system using a timing belt and a Toyota Hilux wiper motor |
| 3 | Wired the batteries, motor driver, relays and mini PC, with fuses for protection. Mounted the camera on the steering rod and the LiDAR on its side |
| 4 | Installed Ubuntu on the mini PC, connected the LiDAR and camera, and saw the first obstacles on screen |
| 5 | Wrote the Python/OpenCV QR detector and split the camera view into left / centre-left / centre-right / right |
| 6 | Programmed the LiDAR to react to objects within 2 m. Added ultrasonic sensors for low objects |
| 7 | Built the button dashboard and set up AnyDesk remote control. **Progress presentation** |
| 8–9 | – |
| 10 | Arduino firmware so steering and drive work together. Load test: **150 kg** (target 20 kg), with steering getting heavy at high load. Indoor follow + avoid tests: fine in normal light, weaker in very dark or very bright conditions |
| 11 | Follow + avoid in a cluttered room: it works, but slows down when the computer does both at once |
| 12 | Tightened the steering belt, sped up camera processing, improved the dashboard |
| 13 | Collected results, photos and performance tables |
| 14 | Finished the report, demo video and poster. Final presentation |

## Design changes along the way

These were discussed with my supervisor during the semester:

1. **UWB tag → back to the camera.** After the progress presentation I switched to following a UWB tag (DW1000 module) instead of using vision. During testing the DW1000 burned out (RM 200). There was no budget for a new one and not enough time to wait for shipping, so I went back to **camera-based following with QR codes**, and the original objective stayed the same.
2. **"Ultrasonic *or* LiDAR" → "ultrasonic *and* LiDAR".** Objective 2 was widened to use both: LiDAR for range, ultrasonic for low objects below the LiDAR plane.
3. **Project title.** I considered dropping "AI-Powered" while the UWB tag was the plan. Once the camera came back, the title stayed.
4. **Touch sensor → ultrasonic.** The second stop sensor was changed from a mechanical bump switch to an ultrasonic sensor, which is more reliable and easier to build.
5. **Raspberry Pi 4 → Intel i5 mini PC.** It was cheaper for the performance. The catch was powering it from the 24 V batteries, which was solved with an inverter and the stock charger.
6. **Manual-mode steering.** Riding the robot as a scooter needs the steering motor disconnected, which currently takes about 2 minutes. This is still open (see [future work](11-limitations-and-future-work.md)).

## Code evolution

- `qr_code_follower`: the first version opened `/dev/camera` at the default resolution. The final version forces **1280×720 MJPG @ 30 FPS** on `/dev/video0` and rotates the image 180° to match the camera mount.
- `lidar_steering` → `lidar_obstacle_avoidance`: from 3 sectors and one threshold to 5 sectors, 3 zones, stuck recovery, auto-centring and a status topic (see [05 · ROS 2 software](05-ros2-software.md#evolution-lidar_steering--lidar_obstacle_avoidance)).
- Arduino firmware: uses a **non-blocking state machine** with relay dead-time and wheel-position memory, so new commands can't overlap while the steering motor is moving (see [04 · Arduino firmware](04-arduino-firmware.md)).
