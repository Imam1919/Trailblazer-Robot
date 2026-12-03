# Firmware

`motor_control/motor_control.ino`: Arduino Uno sketch that receives one-character commands over serial (115200 baud) and drives the steering relays and drive-motor PWM.

| Command | Action |
|---|---|
| `L` / `R` / `S` | steer left / right / back to centre |
| `0`–`9` | drive speed (0 = stop) |

Full explanation: [docs/04-arduino-firmware.md](../docs/04-arduino-firmware.md)
