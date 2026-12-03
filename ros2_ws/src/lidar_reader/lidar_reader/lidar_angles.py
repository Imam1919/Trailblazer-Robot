import rclpy
from rclpy.node import Node
from sensor_msgs.msg import LaserScan
import math


class LidarAngleReader(Node):

    def __init__(self):
        super().__init__('lidar_angle_reader')
        self.subscription = self.create_subscription(
            LaserScan,
            '/scan',
            self.scan_callback,
            10
        )

    def scan_callback(self, msg):
        angle = msg.angle_min
        index = 0

        print("\n--- LIDAR DATA (0° to 180°) ---")

        for distance in msg.ranges:
            angle_deg = math.degrees(angle)

            if 0.0 <= angle_deg <= 180.0:
                if distance > 0.0 and distance < msg.range_max:
                    print(f"Angle: {angle_deg:6.1f}° | Distance: {distance:5.2f} m")

            angle += msg.angle_increment
            index += 1


def main(args=None):
    rclpy.init(args=args)
    node = LidarAngleReader()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
