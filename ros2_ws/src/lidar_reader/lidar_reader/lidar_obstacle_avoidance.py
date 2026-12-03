import rclpy
from rclpy.node import Node
from sensor_msgs.msg import LaserScan
import math
import serial
import time
from std_msgs.msg import String
import json

class LidarObstacleAvoidance(Node):

    def __init__(self):
        super().__init__('lidar_obstacle_avoidance')
        
        # Serial connection to Arduino
        self.ser = serial.Serial('/dev/arduino', 115200, timeout=1)
        time.sleep(2)
        
        # LIDAR subscription
        self.subscription = self.create_subscription(
            LaserScan,
            '/scan',
            self.scan_callback,
            10
        )
        self.status_pub = self.create_publisher(String, '/obstacle_avoidance/status', 10)
        
        # State tracking
        self.last_speed = ""
        self.stuck_counter = 0
        self.last_turn_direction = 'R'
        
        # Simplified steering state
        self.current_steering = 'S'  # Current steering command: 'L', 'R', or 'S' (straight)
        self.last_steering_cmd = None
        self.last_steering_time = 0
        
        # Command timing (prevents command spam)
        self.MIN_CMD_INTERVAL = 0.15  # Minimum time between steering commands (seconds)
        
        # Safety parameters (in meters)
        self.CRITICAL_DIST = 0.5
        self.CLOSE_DIST = 1.0
        self.SAFE_DIST = 2.0
        self.SIDE_CLEARANCE = 0.8
        
        # Auto-center timer: force center if no obstacles for a while
        self.last_obstacle_time = time.time()
        self.AUTO_CENTER_TIMEOUT = 2.0  # seconds of clear path before forcing center
        
        self.get_logger().info("LIDAR Obstacle Avoidance Node Started (Improved)")

    def scan_callback(self, msg):
        current_time = time.time()
        
        # Divide scan into sectors
        left_side = []
        left_front = []
        front = []
        right_front = []
        right_side = []
        
        angle = msg.angle_min
        
        for dist in msg.ranges:
            angle_deg = math.degrees(angle)
            
            if msg.range_min < dist < msg.range_max:
                if 0 <= angle_deg < 45:
                    left_side.append(dist)
                elif 45 <= angle_deg < 75:
                    left_front.append(dist)
                elif 75 <= angle_deg <= 105:
                    front.append(dist)
                elif 105 < angle_deg <= 135:
                    right_front.append(dist)
                elif 135 < angle_deg <= 180:
                    right_side.append(dist)
            
            angle += msg.angle_increment
        
        # Calculate sector metrics
        front_min = min(front) if front else float('inf')
        left_front_min = min(left_front) if left_front else float('inf')
        right_front_min = min(right_front) if right_front else float('inf')
        left_side_avg = sum(left_side) / len(left_side) if left_side else float('inf')
        right_side_avg = sum(right_side) / len(right_side) if right_side else float('inf')
        
        # Decision making
        desired_steer, speed = self.decide_action(
            front_min, 
            left_front_min, 
            right_front_min,
            left_side_avg, 
            right_side_avg,
            current_time
        )
        
        # Execute steering command
        self.execute_steering(desired_steer, current_time)
        
        # Send speed command
        self.send_speed(speed)
        
        # Publish status
        status = {
            "timestamp": current_time,
            "front_min": front_min,
            "left_front_min": left_front_min,
            "right_front_min": right_front_min,
            "left_side_avg": left_side_avg,
            "right_side_avg": right_side_avg,
            "desired_steer": desired_steer,
            "current_steering": self.current_steering,
            "speed": speed
        }
        out = String()
        out.data = json.dumps(status)
        self.status_pub.publish(out)
        
        # Logging
        self.get_logger().info(
            f"F:{front_min:.2f} LF:{left_front_min:.2f} RF:{right_front_min:.2f} "
            f"| Desired:{desired_steer} Current:{self.current_steering} Speed:{speed}"
        )

    def decide_action(self, front_min, left_front_min, right_front_min, 
                      left_side_avg, right_side_avg, current_time):
        """
        Main decision logic for obstacle avoidance
        Returns: (steering_command, speed_level)
        """
        
        # CRITICAL: Emergency stop
        if front_min < self.CRITICAL_DIST:
            self.last_obstacle_time = current_time
            self.stuck_counter += 1
            
            if self.stuck_counter > 10:
                self.get_logger().warn("Vehicle may be stuck! Attempting recovery...")
                # Recovery: try opposite of last turn
                steer = 'R' if self.last_turn_direction == 'L' else 'L'
                self.last_turn_direction = steer
                self.stuck_counter = 0
                return steer, '0'
            
            # Turn away from obstacle - prefer more open side
            if left_front_min > right_front_min + 0.2:
                steer = 'L'
                self.last_turn_direction = 'L'
            elif right_front_min > left_front_min + 0.2:
                steer = 'R'
                self.last_turn_direction = 'R'
            else:
                # Equal distances - use side clearance to decide
                steer = 'L' if left_side_avg > right_side_avg else 'R'
                self.last_turn_direction = steer
            
            return steer, '0'
        
        self.stuck_counter = 0
        
        # CAUTION: Obstacle close ahead
        if front_min < self.CLOSE_DIST:
            self.last_obstacle_time = current_time
            
            if left_front_min > right_front_min + 0.3:
                steer = 'L'
                self.last_turn_direction = 'L'
            elif right_front_min > left_front_min + 0.3:
                steer = 'R'
                self.last_turn_direction = 'R'
            else:
                # Use side averages to break tie
                steer = 'L' if left_side_avg > right_side_avg else 'R'
                self.last_turn_direction = steer
            
            return steer, '4'
        
        # MODERATE: Obstacle approaching
        if front_min < self.SAFE_DIST:
            self.last_obstacle_time = current_time
            
            if left_front_min > right_front_min + 0.2:
                steer = 'L'
            elif right_front_min > left_front_min + 0.2:
                steer = 'R'
            else:
                steer = 'S'  # Path clear enough to go straight
            
            return steer, '5'
        
        # CLEAR: Path is clear
        # Check side clearance for corridor navigation
        if left_side_avg < self.SIDE_CLEARANCE:
            self.last_obstacle_time = current_time
            steer = 'R'  # Too close to left wall
        elif right_side_avg < self.SIDE_CLEARANCE:
            self.last_obstacle_time = current_time
            steer = 'L'  # Too close to right wall
        else:
            # All clear - go straight
            steer = 'S'
        
        # AUTO-CENTER: If path has been clear for a while, force center
        if current_time - self.last_obstacle_time > self.AUTO_CENTER_TIMEOUT:
            if self.current_steering != 'S':
                self.get_logger().info("Auto-centering: path clear for extended period")
                steer = 'S'
        
        return steer, '7'

    def execute_steering(self, desired_steer, current_time):
        """
        Execute steering command with proper debouncing and state tracking
        """
        # Check if enough time has passed since last command
        time_since_last = current_time - self.last_steering_time
        
        # If command hasn't changed and we sent it recently, skip
        if desired_steer == self.current_steering and time_since_last < self.MIN_CMD_INTERVAL:
            return
        
        # If command changed OR enough time passed, send it
        if desired_steer != self.current_steering or time_since_last >= self.MIN_CMD_INTERVAL:
            self.send_steering_command(desired_steer)
            self.current_steering = desired_steer
            self.last_steering_time = current_time

    def send_steering_command(self, cmd):
        """
        Send steering command to Arduino
        cmd should be 'L', 'R', or 'S' (straight/center)
        """
        if cmd != self.last_steering_cmd:
            self.ser.write(cmd.encode())
            self.last_steering_cmd = cmd
            
            cmd_name = {"L": "LEFT", "R": "RIGHT", "S": "STRAIGHT"}
            self.get_logger().info(f"📤 Steering: {cmd_name.get(cmd, cmd)}")

    def send_speed(self, speed):
        """Send speed command to Arduino"""
        if speed != self.last_speed:
            self.ser.write(speed.encode())
            self.last_speed = speed
            self.get_logger().info(f"⚡ Speed: {speed}")

    def __del__(self):
        """Cleanup: Stop the vehicle and center steering when node shuts down"""
        try:
            self.ser.write(b'0')  # Stop speed
            self.ser.write(b'S')  # Center steering
            self.ser.close()
        except:
            pass


def main(args=None):
    rclpy.init(args=args)
    node = LidarObstacleAvoidance()
    
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        node.get_logger().info("Shutting down...")
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
