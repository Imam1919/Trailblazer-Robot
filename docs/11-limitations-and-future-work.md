# 11 · Limitations and Future Work

[← Back to README](../README.md)

## Known limitations

| Area | Limitation | Why |
|---|---|---|
| **Steering** | Gets sluggish above ~100 kg, unreliable at 150 kg | A 12 V wiper motor and a belt clamped by a bolt can't overcome the extra tyre friction |
| **Steering** | No position feedback | Open-loop timing (400 ms pulses), so the wheel can drift over time |
| **Mode switching** | About 2 min to unhook the steering motor for scooter riding | No clutch or quick-release |
| **Vision** | Lighting: ~75% detection under 100 lux, glare in sunlight | Fixed exposure, plain RGB camera |
| **Vision** | The target must carry a QR code | Chosen for reliability on a CPU |
| **Vision** | Follows any QR code in view, not only the locked one | Payload check not implemented yet |
| **Sensing** | Only 180° of LiDAR used, blind behind | Sensor mounted on its side on the steering bracket |
| **Sensing** | Mirrors, glass and thin poles | Physical limits of a single-line LiDAR |
| **Compute** | Camera drops from 25 → 18 FPS with LiDAR running too | Everything shares one i5 CPU |
| **Power** | 2–6 h runtime; inverter step (24 V DC → 220 V AC → 19.5 V DC) wastes energy | Mini PC uses its stock AC charger |

## Next steps I'd take

**Quick wins (software)**
- [ ] Only follow the QR code whose payload matches `target_qr_data`
- [ ] Merge the following and avoidance nodes into one combined mode, with avoidance always overriding following
- [ ] Move the thresholds (0.5 / 1 / 2 m, 35% / 65%, QR sizes) into ROS 2 parameters so they can be tuned without editing code
- [ ] Use a proper ROS 2 launch file for each mode instead of shell strings in the GUI

**Hardware**
- [ ] Stronger geared steering motor + a **potentiometer or encoder** on the steering rod for closed-loop steering
- [ ] Electromagnetic clutch or quick-release so manual mode takes seconds, not minutes
- [ ] 24 V → 19 V DC-DC converter for the PC instead of the inverter
- [ ] Lithium-ion pack instead of lead-acid

**Bigger upgrades**
- [ ] Person re-identification (e.g. a YOLO-based detector) to follow people **without** a QR tag
- [ ] Depth camera for real distance measurement instead of guessing from QR size
- [ ] SLAM + Nav2 for mapped navigation and the line-following / waypoint delivery mode
- [ ] Jetson-class board or GPU for more vision headroom

Next: [12 · Development journey →](12-development-journey.md)
