# 02 · Mechanical Design

[← Back to README](../README.md)

The robot is built on an **electric scooter**. The scooter supplies the frame, the rear drive motor, the batteries and the steering column. Everything else was designed and fabricated by hand.

![3D design](images/design-3d.png)

## 1. Base: electric scooter

The stock scooter is rated for about **80 kg**. The target was 100 kg+, so the platform needed more area, more strength and more wheels.

<img src="images/hw-01-scooter-base.jpg" width="420" alt="Scooter base">

## 2. Load platform: wood + welded steel composite

- Two layers of **9 mm plywood** stacked on top of each other.
- A frame of **3 mm steel bars**, welded together and sandwiched between the plywood layers, screwed through.
- This stops the plywood from sagging. Deflection stayed **under 5 mm at 100 kg**.
- Usable area: about **800 × 600 mm**.

<img src="images/hw-02-main-board.jpg" width="420" alt="Main load board">

## 3. Stability: four extra wheels

The bigger platform made the two-wheel scooter tip over easily, so I added **4 support wheels**:

- 2 fixed wheels at the back,
- 2 × 360° caster wheels at the front, so the robot can still steer.

After this the robot stayed stable up to **150 kg** static.

<img src="images/hw-03-extra-wheels.jpg" width="420" alt="Extra wheels">

## 4. Steering mechanism

The scooter's steering column is turned by a **12 V DC motor** (a reused Toyota Hilux wiper motor) through a **timing belt**.

- **Motor side:** an 11 mm pulley on the motor shaft.
- **Steering-rod side:** no second pulley. The belt is clamped under the bolt that ties the steering rod to the fork's control arm, so tightening that bolt locks the belt to the rod.
- **Tensioner:** 4 bent steel rods. Two of them push the motor away from the rod to keep the belt tight. The other two hold the motor bracket steady from the LiDAR side so no motion is lost.

| Pulley and belt | Motor and tensioner rods |
|---|---|
| ![Pulley](images/hw-05-pulley-timing-belt.jpg) | ![Tensioner](images/hw-06-steering-motor-tensioner.jpg) |

## 5. Sensor mounts: one turns with the wheel, one doesn't

The two sensors need opposite things:

| Sensor | Must… | Solution |
|---|---|---|
| **LiDAR** | always face the robot's **front**, even when the wheel turns | A welded 3-sided steel box around the steering rod. The LiDAR is fixed on the front and the motor on the back, and the rod turns freely inside. The LiDAR sits **on its side**, so only 180° of its scan looks forward. |
| **Camera** | face **where the robot is going** | Mounted directly on the top of the steering rod, so it turns with the wheel. |

| LiDAR + steering mount | Camera on steering rod |
|---|---|
| ![LiDAR mount](images/hw-04-lidar-steering-mount.jpg) | ![Camera](images/hw-07-camera-on-steering-rod.jpg) |

## 6. Electronics bay

A smaller, thinner board sits between the scooter base and the load platform. It holds and protects the electronics. The batteries and the rear drive motor are underneath it.

<img src="images/hw-08-electronics-board.jpg" width="420" alt="Electronics board">

## Stack-up, bottom to top

1. Scooter chassis with batteries and drive motor
2. Electronics board (Arduino, relays, converters, mini PC)
3. Plywood/steel load platform on its own support wheels
4. Steering motor + LiDAR mount around the steering rod
5. Camera at the top of the steering rod

## Lessons learned

- The structure can hold **150 kg**, but steering gets heavy above about **80–100 kg**. The belt-and-wiper-motor drive is the weak link, not the platform.
- Turning radius grows by about 20% above 80 kg.
- Switching to manual (rideable scooter) mode means unhooking the steering motor by hand, which takes about 2 minutes. A clutch or quick-release would fix this.

Next: [03 · Electrical design →](03-electrical-design.md)
