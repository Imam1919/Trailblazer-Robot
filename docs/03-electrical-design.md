# 03 · Electrical Design

[← Back to README](../README.md)

## Power system

Two **12 V batteries in series** make **24 V**. That 24 V feeds three branches:

```mermaid
flowchart LR
    B1[12 V battery] --- B2[12 V battery]
    B2 --> BUS((24 V bus))
    BUS -->|Line 1| MD[Motor driver] --> DM[24 V drive motor]
    BUS -->|Line 2| BUCK[DC-DC 24 → 12 V] --> RL[4 relays] -->|2 fuses| SM[12 V steering motor]
    BUS -->|Line 3| INV[Inverter 24 V DC → 220 V AC] --> CHG[Mini PC charger 19.5 V] --> PC[Mini PC]
    PC -->|USB| ARD[Arduino Uno]
    PC -->|USB| LID[RPLiDAR C1]
    PC -->|USB| CAM[Camera]
```

- **Line 1: drive.** 24 V goes straight to the motor driver for the rear hub/drive motor.
- **Line 2: steering.** The wiper motor is a 12 V part, so a buck converter steps 24 V down to 12 V before the relays.
- **Line 3: computer.** The mini PC uses its own 19.5 V laptop-style charger, so an inverter makes 220 V AC from the batteries. The PC then powers the Arduino, the LiDAR and the camera over USB.

## Wiring diagram

![Wiring diagram](images/wiring-diagram.png)

## Arduino pin map (from the firmware)

| Arduino pin | Connected to | Notes |
|---|---|---|
| D2 | Relay **L1** | Left steering pair |
| D3 | Relay **L2** | Left steering pair |
| D4 | Relay **R1** | Right steering pair |
| D5 | Relay **R2** | Right steering pair |
| D9 (PWM) | Motor driver speed input | `analogWrite` 0–100 |
| USB | Mini PC | Serial 115200 baud, shows up as `/dev/arduino` |

The relay modules are **active-LOW**: writing `LOW` turns a relay on. The firmware defines `RELAY_ON = LOW` and `RELAY_OFF = HIGH`, and switches everything off at boot.

## Reversing a DC motor with 4 relays (an H-bridge made of relays)

The steering motor only has two terminals. To turn it both ways, the polarity has to be swapped:

| Relays on | Terminal 1 | Terminal 2 | Motor turns |
|---|---|---|---|
| L1 + L2 | − | + | one way (left) |
| R1 + R2 | + | − | the other way (right) |
| none | open | open | stopped |
| **all four** | **short circuit!** | | ⚠️ must never happen |

Two layers of protection stop the "all four on" case from causing damage:

1. **In software:** before turning a pair on, the firmware always calls `allRelaysOff()`, waits 10 ms for the contacts to open, and adds a 150 ms dead-time state (see [04 · Arduino firmware](04-arduino-firmware.md)).
2. **In hardware:** a **fuse on each motor terminal**. If the supply is ever shorted, a fuse blows instead of the wiring or relays.

## Bill of materials

| Component | Qty | Cost (RM) |
|---|---|---|
| Mini PC (Intel Core i5, 8 GB RAM) | 1 | 387.00 |
| SLAMTEC RPLiDAR C1 | 1 | 280.00 |
| Electric scooter (frame, batteries, drive motor, speed driver) | 1 | 250.00 |
| Metal (steel bars, welding) | ~ | 90.00 |
| Wood (plywood) | ~ | 80.00 |
| Wheels | 4 | 42.00 |
| Steering motor | 1 | 35.00 |
| Arduino Uno | 1 | 30.00 |
| HD camera (EYD Y435) | 1 | 30.00 |
| 24 V → 220 V inverter | 1 | 27.00 |
| Relay modules | 2 | 25.00 |
| Ultrasonic sensors | 2 | 20.00 |
| Wires | ~ | 20.00 |
| Paint | 1 | 20.00 |
| Wi-Fi adapter | 1 | 18.00 |
| Timing belt and pulley | 1 | 14.80 |
| 24 V → 12 V converter | 1 | 14.00 |
| Lights | 5–6 | 5.50 |
| Screws | ~ | 2.00 |
| Fuses | 2 | 1.20 |
| **Total** | | **1,310.50** |

Next: [04 · Arduino firmware →](04-arduino-firmware.md)
