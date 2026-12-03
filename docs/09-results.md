# 09 · Results and Testing

[← Back to README](../README.md)

All figures below come from testing reported in the [final report](../reports/FYP2_Final_Report.pdf) (Chapter 4). Testing ran in two phases: lab tests of each function, then indoor environments similar to a shop, a warehouse and a home.

> 🎥 Video evidence: [manual control](../media/videos/01-manual-control.mp4) · [object following](../media/videos/02-object-following-qr.mp4) · [obstacle avoidance 1](../media/videos/03-obstacle-avoidance-1.mp4) · [obstacle avoidance 2](../media/videos/04-obstacle-avoidance-2.mp4). See [media/videos](../media/videos/README.md) for descriptions.

## Summary

| Objective | Target | Achieved | |
|---|---|---|---|
| Object following distance | 1 m | 1–2 m | ✅ |
| Obstacle detection range | – | 0.15–12 m | ✅ |
| Load capacity | 20 kg | **150 kg** max / **100 kg** operating | ✅ 750% of target |
| Tracking accuracy (indoor) | – | ~90% | ✅ |
| Collision avoidance | – | ~97% success | ✅ |

## Objective 1: object following

| Metric | Value |
|---|---|
| QR detection accuracy (normal light) | ~92% |
| Tracking success, controlled indoor | ~90% |
| Detection → tracking start | ~0.15 s |
| Detection → motor command | ~0.2 s |
| Frame processing time | 80–120 ms |
| Max target walking speed followed | ~1.2 m/s |
| Re-acquire after occlusion | 2–3 s |
| Accuracy in low light (under 100 lux) | ~75% |

| Forward | Right | Left |
|---|---|---|
| ![](images/qr-forward.jpg) | ![](images/qr-right.jpg) | ![](images/qr-left.jpg) |

## Objective 2: obstacle avoidance

| Metric | Value |
|---|---|
| Static obstacle avoidance success | ~97% |
| Indoor test time | 50+ hours, no collisions reported |
| Detection range / accuracy | 0.15–12 m / ±2 cm (≤ 6 m) |
| Scan rate | ~8–10 Hz |
| Following + avoidance, both succeeding | ~85% of scenarios (prototype test) |
| Camera FPS when LiDAR also runs | 25 → 18 FPS |

<img src="images/lidar-output.png" width="220" alt="LiDAR output">

## Objective 3: load carrying

| Test | Result |
|---|---|
| Max static load | **150 kg**, no structural problems |
| Max dynamic load (driving + turning) | 100 kg |
| Continuous carrying | 100 kg for 2 hours, no failures |
| Platform deflection at 100 kg | under 5 mm |
| Stable during manoeuvres | 98% of dynamic tests |
| Speed: empty → 100 kg | ~1.5 m/s → ~0.8 m/s |
| Battery runtime: empty → heavy | ~4–6 h → ~2–3 h |
| Steering | smooth up to 80 kg, sluggish above 100 kg |

![Robot carrying a load](images/robot-full-with-load.jpg)

## Integrated system

- The dashboard switches cleanly between modes, and every exit brings the robot to a safe stop (speed 0, steering centred).
- Remote control over AnyDesk on local Wi-Fi had about 100–200 ms latency.
- Emergency stop is available in every mode.

## How the numbers were measured

The figures are from my own repeated trials, recorded in the final report. They are not an independent benchmark. The videos in [`media/videos`](../media/videos/README.md) show the robot running each mode.

Next: [10 · Setup and run →](10-setup-and-run.md)
