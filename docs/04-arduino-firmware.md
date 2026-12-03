# 04 · Arduino Firmware

[← Back to README](../README.md) · Source: [`firmware/motor_control/motor_control.ino`](../firmware/motor_control/motor_control.ino)

The Arduino Uno is the robot's motor controller. It does two jobs:

1. reads single-character commands from the mini PC over USB serial,
2. drives the **steering relays** and the **drive-motor PWM**, with safe timing.

## Serial protocol

`115200` baud. One ASCII character per command; newlines are ignored.

| Char | Meaning | Effect |
|---|---|---|
| `L` | steer left | Pulse the left relay pair for `STEER_TIME` |
| `R` | steer right | Pulse the right relay pair for `STEER_TIME` |
| `S` | straight / centre | Pulse back toward centre from the last known side |
| `0`–`9` | speed level | `analogWrite(9, map(level, 0, 9, 0, 100))` |

Speed `0` stops the drive motor. Level `9` gives a PWM value of 100 out of 255 (about 39% duty). That cap is deliberate: it keeps a heavily loaded robot at a safe walking pace.

You can test the whole drivetrain without the PC: open the Arduino Serial Monitor at 115200 and type `5`, `L`, `S`, `0`.

## Why a state machine?

The steering motor has **no position sensor**. The firmware steers by timing: power the motor for 400 ms and the wheel ends up at its left or right position. A simple `delay(400)` would freeze the Arduino and it would miss incoming commands, so the code uses a **non-blocking state machine** driven by `millis()`:

```mermaid
stateDiagram-v2
    [*] --> IDLE
    IDLE --> DEADTIME: L or R received (relays off, 10 ms, pair ON)
    IDLE --> CENTERING: S received while wheel is LEFT or RIGHT
    DEADTIME --> LEFT_ACTIVE: 150 ms elapsed, L1 on
    DEADTIME --> RIGHT_ACTIVE: 150 ms elapsed, R1 on
    LEFT_ACTIVE --> IDLE: 400 ms elapsed → all relays off
    RIGHT_ACTIVE --> IDLE: 400 ms elapsed → all relays off
    CENTERING --> IDLE: 400 ms elapsed → relays off, position = CENTER
```

Tunable constants at the top of the sketch:

| Constant | Default | Purpose |
|---|---|---|
| `STEER_TIME` | 400 ms | How long the steering motor runs per command |
| `RELAY_SWITCH_DELAY` | 150 ms | Dead-time so relay contacts settle |
| `CENTER_TIMEOUT` | 100 ms | Reserved for centre calibration |

## Open-loop position tracking

Without an encoder, the firmware **remembers** where it left the wheel:

```
enum WheelPosition { POS_CENTER, POS_LEFT, POS_RIGHT, POS_UNKNOWN };
```

- `L` when already `POS_LEFT` → ignored ("Already at LEFT position").
- `S` when `POS_LEFT` → pulses **right** to come back to centre (and the reverse from right).
- At power-up the position is `POS_UNKNOWN`. The first `S` just marks it as centre, so the wheel should be centred by hand before starting.
- New steering commands are **only accepted while IDLE**, so commands can't pile up while the motor is moving.

## Safety

- `allRelaysOff()` runs at boot and before every new steering pulse, so a left pair and a right pair can never be on together (that would short the supply; see [03 · Electrical](03-electrical-design.md#reversing-a-dc-motor-with-4-relays-an-h-bridge-made-of-relays)).
- `emergencyStop()` turns off every relay, sets the drive PWM to 0 and resets the state machine.
- On the PC side, every node sends `0` then `S` when it shuts down, so the robot stops and centres.

## Flowchart (from the report)

![Arduino and power flowchart](images/flowchart-arduino-and-power.png)

Next: [05 · ROS 2 software →](05-ros2-software.md)
