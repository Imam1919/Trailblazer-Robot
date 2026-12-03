import rclpy
from rclpy.node import Node
from sensor_msgs.msg import LaserScan
import math
import serial
import time


class LidarSteering(Node):

    def __init__(self):
        super().__init__('lidar_steering')

        self.subscription = self.create_subscription(
            LaserScan,
            '/scan',
            self.scan_callback,
            10
        )

        self.ser = serial.Serial('/dev/arduino', 115200, timeout=1)
        time.sleep(2)

        self.last_cmd = ""
        self.last_speed = ""

    def scan_callback(self, msg):
        left, front, right = [], [], []
        angle = msg.angle_min

        for dist in msg.ranges:
            angle_deg = math.degrees(angle)

            if 0 < dist < msg.range_max:
                if 0 <= angle_deg <= 60:
                    left.append(dist)
                elif 80 <= angle_deg <= 100:
                    front.append(dist)
                elif 120 <= angle_deg <= 180:
                    right.append(dist)

            angle += msg.angle_increment

        if not front:
            return

        min_front = min(front)
        avg_left = sum(left)/len(left) if left else 0.0
        avg_right = sum(right)/len(right) if right else 0.0

        # ---------------- SPEED LOGIC ----------------
        if min_front < 1.0:
            speed = '2'   # 20%
        elif min_front < 2.0:
            speed = '4'   # 40%
        else:
            speed = '9'   # 100%

        # ---------------- STEERING LOGIC ----------------
        steer = 'S'
        if min_front < 1.0:
            steer = 'L' if avg_left > avg_right else 'R'

        # ---------------- SEND COMMANDS ----------------
        if steer != self.last_cmd:
            self.ser.write(steer.encode())
            self.last_cmd = steer
            self.get_logger().info(f"Steering: {steer}")

        if speed != self.last_speed:
            self.ser.write(speed.encode())
            self.last_speed = speed
            self.get_logger().info(f"Speed level: {speed}")


def main(args=None):
    rclpy.init(args=args)
    node = LidarSteering()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()

