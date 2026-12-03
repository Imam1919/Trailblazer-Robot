import rclpy
from rclpy.node import Node
import cv2
import serial
import time
import numpy as np
from std_msgs.msg import String
import json

class QRCodeFollower(Node):
    def __init__(self):
        super().__init__('qr_code_follower')
        
        # Serial connection to Arduino
        try:
            self.ser = serial.Serial('/dev/arduino', 115200, timeout=1)
            time.sleep(2)
            self.get_logger().info("✅ Arduino connected")
        except Exception as e:
            self.get_logger().error(f"❌ Arduino connection failed: {e}")
            self.ser = None
        
        # Direct camera connection with optimal settings
        self.camera = cv2.VideoCapture('/dev/video0')  # Changed from /dev/camera
        if not self.camera.isOpened():
            self.get_logger().error("❌ Failed to open camera at /dev/video0")
            raise RuntimeError("Camera not available")
        
        # ========== SET OPTIMAL RESOLUTION ==========
        # Set to 1280x720 MJPG at 30 FPS (best for QR following)
        self.camera.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG'))
        self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        self.camera.set(cv2.CAP_PROP_FPS, 30)
        
        # Verify settings
        actual_width = int(self.camera.get(cv2.CAP_PROP_FRAME_WIDTH))
        actual_height = int(self.camera.get(cv2.CAP_PROP_FRAME_HEIGHT))
        actual_fps = self.camera.get(cv2.CAP_PROP_FPS)
        fourcc = int(self.camera.get(cv2.CAP_PROP_FOURCC))
        codec = "".join([chr((fourcc >> 8 * i) & 0xFF) for i in range(4)])
        
        self.get_logger().info("="*60)
        self.get_logger().info("📷 CAMERA CONFIGURATION")
        self.get_logger().info(f"   Resolution: {actual_width}x{actual_height}")
        self.get_logger().info(f"   FPS: {actual_fps}")
        self.get_logger().info(f"   Codec: {codec}")
        self.get_logger().info("="*60)
        
        if actual_width == 1280 and actual_height == 720:
            self.get_logger().info("✅ Camera configured to optimal settings")
        else:
            self.get_logger().warn(f"⚠️  Camera using {actual_width}x{actual_height} instead of 1280x720")
        
        self.get_logger().info("🔄 Camera will be flipped 180 degrees")
        
        # Status publisher
        self.status_pub = self.create_publisher(String, '/qr_follower/status', 10)
        
        # QR Code detector
        self.qr_detector = cv2.QRCodeDetector()
        
        # State tracking
        self.last_speed = ""
        self.last_steering_cmd = ""
        self.last_detection_time = 0
        self.no_qr_counter = 0
        
        # Steering parameters
        self.current_steering = 'S'
        self.last_steering_time = 0
        self.MIN_CMD_INTERVAL = 0.15
        
        # QR detection parameters
        self.FRAME_CENTER_X = None
        self.LEFT_THRESHOLD = 0.35
        self.RIGHT_THRESHOLD = 0.65
        self.CENTER_DEADZONE = 0.15
        
        # Distance estimation
        self.MIN_QR_SIZE = 50
        self.CLOSE_SIZE = 300
        self.MED_SIZE = 150
        self.FAR_SIZE = 80
        
        # Lost QR timeout
        self.QR_LOST_TIMEOUT = 2.0
        
        # ========== SCANNING MODE ==========
        self.scanning_mode = True
        self.following_mode = False
        self.target_qr_data = None
        self.scan_confirmed = False
        self.scan_confirm_counter = 0
        self.SCAN_CONFIRM_FRAMES = 10
        
        # Create window for camera display
        cv2.namedWindow('QR Code Follower', cv2.WINDOW_NORMAL)
        cv2.resizeWindow('QR Code Follower', 800, 600)
        
        # Create timer to process camera frames (30 FPS)
        self.timer = self.create_timer(0.033, self.process_frame)
        
        self.get_logger().info("="*60)
        self.get_logger().info("🎥 QR CODE FOLLOWER - READY!")
        self.get_logger().info("="*60)
        self.get_logger().info("📷 Camera window opened - showing live feed")
        self.get_logger().info("🔍 MODE: SCANNING")
        self.get_logger().info("")
        self.get_logger().info("INSTRUCTIONS:")
        self.get_logger().info("1. Show a QR code to the camera")
        self.get_logger().info("2. Press 'S' key to START FOLLOWING")
        self.get_logger().info("3. Press 'R' key to RESET and scan again")
        self.get_logger().info("4. Press 'Q' key to QUIT")
        self.get_logger().info("="*60)
    
    def process_frame(self):
        """Process camera frame - called by timer"""
        current_time = time.time()
        
        try:
            # Read frame from camera
            ret, frame = self.camera.read()
            if not ret:
                self.get_logger().error("Failed to read camera frame")
                return
            
            # ========== FLIP CAMERA 180 DEGREES ==========
            # Rotate the frame 180 degrees to correct upside-down camera
            frame = cv2.rotate(frame, cv2.ROTATE_180)
            
            height, width = frame.shape[:2]
            
            # Set frame center on first frame
            if self.FRAME_CENTER_X is None:
                self.FRAME_CENTER_X = width / 2
                self.get_logger().info(f"📐 Frame size: {width}x{height}")
            
            # Detect QR code
            data, bbox, _ = self.qr_detector.detectAndDecode(frame)
            
            # Create display image
            display_image = frame.copy()
            
            # ========== SCANNING MODE ==========
            if self.scanning_mode:
                display_image = self.handle_scanning_mode(
                    display_image, data, bbox, width, height
                )
            
            # ========== FOLLOWING MODE ==========
            elif self.following_mode:
                display_image = self.handle_following_mode(
                    display_image, data, bbox, width, height, current_time
                )
            
            # Show the image with OpenCV
            cv2.imshow('QR Code Follower', display_image)
            
            # Handle keyboard input
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q') or key == ord('Q'):
                self.get_logger().info("🛑 Quit key pressed - shutting down...")
                rclpy.shutdown()
            elif key == ord('s') or key == ord('S'):
                if self.scanning_mode and self.scan_confirmed and self.target_qr_data:
                    self.start_following()
            elif key == ord('r') or key == ord('R'):
                self.reset_to_scanning()
        
        except Exception as e:
            self.get_logger().error(f"Error processing frame: {e}")
    
    def handle_scanning_mode(self, image, data, bbox, width, height):
        """Handle scanning mode - looking for QR code to follow"""
        # Add scanning overlay
        overlay = image.copy()
        cv2.rectangle(overlay, (0, 0), (width, 80), (0, 0, 0), -1)
        cv2.addWeighted(overlay, 0.7, image, 0.3, 0, image)
        
        # Title
        cv2.putText(image, "QR CODE SCANNER", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 255, 255), 3)
        cv2.putText(image, "Show QR code to camera", (10, 60),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
        
        if bbox is not None and len(bbox) > 0 and data:
            # QR detected
            bbox_array = bbox[0].astype(int)
            
            # Calculate QR size
            qr_width = np.max(bbox_array[:, 0]) - np.min(bbox_array[:, 0])
            qr_height = np.max(bbox_array[:, 1]) - np.min(bbox_array[:, 1])
            qr_size = (qr_width + qr_height) / 2
            
            if qr_size > self.MIN_QR_SIZE:
                # Valid QR detected
                self.scan_confirm_counter += 1
                
                # Draw green box around QR
                cv2.polylines(image, [bbox_array], True, (0, 255, 0), 3)
                
                # Draw center point
                cx = int(np.mean(bbox_array[:, 0]))
                cy = int(np.mean(bbox_array[:, 1]))
                cv2.circle(image, (cx, cy), 8, (0, 255, 0), -1)
                
                # Show QR data
                data_display = data[:30] + "..." if len(data) > 30 else data
                cv2.putText(image, f"QR: {data_display}", (10, height - 80),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                
                # Check if scan confirmed
                if self.scan_confirm_counter >= self.SCAN_CONFIRM_FRAMES:
                    self.scan_confirmed = True
                    self.target_qr_data = data
                    
                    # Show ready message
                    cv2.putText(image, "QR CODE LOCKED!", (10, height - 40),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 3)
                    cv2.putText(image, "Press 'S' to START FOLLOWING", (10, height - 10),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
                else:
                    # Scanning in progress
                    progress = int((self.scan_confirm_counter / self.SCAN_CONFIRM_FRAMES) * 100)
                    cv2.putText(image, f"Scanning... {progress}%", (10, height - 20),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
            else:
                # QR too small
                self.scan_confirm_counter = 0
                self.scan_confirmed = False
        else:
            # No QR detected
            self.scan_confirm_counter = 0
            self.scan_confirmed = False
            cv2.putText(image, "No QR code detected", (10, height - 20),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
        
        # Instructions at bottom
        cv2.putText(image, "Press 'Q' to quit | 'R' to reset", (width - 350, height - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)
        
        return image
    
    def handle_following_mode(self, image, data, bbox, width, height, current_time):
        """Handle following mode - actively following the QR code"""
        # Add following overlay
        overlay = image.copy()
        cv2.rectangle(overlay, (0, 0), (width, 80), (0, 100, 0), -1)
        cv2.addWeighted(overlay, 0.7, image, 0.3, 0, image)
        
        # Title
        cv2.putText(image, "FOLLOWING MODE - ACTIVE", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 255, 0), 3)
        
        # Draw center line and thresholds
        cv2.line(image, (width//2, 0), (width//2, height), (255, 0, 0), 2)
        left_x = int(width * self.LEFT_THRESHOLD)
        right_x = int(width * self.RIGHT_THRESHOLD)
        cv2.line(image, (left_x, 0), (left_x, height), (255, 255, 0), 1)
        cv2.line(image, (right_x, 0), (right_x, height), (255, 255, 0), 1)
        
        if bbox is not None and len(bbox) > 0:
            # QR code detected
            self.last_detection_time = current_time
            self.no_qr_counter = 0
            
            bbox_array = bbox[0].astype(int)
            qr_center_x = np.mean(bbox_array[:, 0])
            qr_center_y = np.mean(bbox_array[:, 1])
            qr_width = np.max(bbox_array[:, 0]) - np.min(bbox_array[:, 0])
            qr_height = np.max(bbox_array[:, 1]) - np.min(bbox_array[:, 1])
            qr_size = (qr_width + qr_height) / 2
            
            if qr_size > self.MIN_QR_SIZE:
                # Decide action
                desired_steer, speed = self.decide_action(
                    qr_center_x, qr_center_y, qr_size, width, height
                )
                
                # Execute commands
                self.execute_steering(desired_steer, current_time)
                self.send_speed(speed)
                
                # Draw QR detection
                cv2.polylines(image, [bbox_array], True, (0, 255, 0), 3)
                cv2.circle(image, (int(qr_center_x), int(qr_center_y)), 8, (0, 0, 255), -1)
                
                # Status display
                position_pct = (qr_center_x / width) * 100
                steer_text = {"L": "LEFT", "R": "RIGHT", "S": "STRAIGHT"}[desired_steer]
                steer_color = {"L": (255, 0, 255), "R": (255, 165, 0), "S": (0, 255, 0)}[desired_steer]
                
                cv2.putText(image, f"Position: {position_pct:.1f}%", (10, 60),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
                cv2.putText(image, f"Steering: {steer_text}", (10, height - 80),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, steer_color, 3)
                cv2.putText(image, f"Speed: {speed}", (10, height - 50),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
                cv2.putText(image, f"Size: {qr_size:.0f}px", (10, height - 20),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
                
                # Draw direction arrow
                self.draw_steering_arrow(image, desired_steer, width, height)
                
                # Publish status
                self.publish_status(current_time, True, qr_center_x, qr_size, 
                                    desired_steer, speed, data)
            else:
                self.handle_no_qr_visual(image, current_time, width, height)
        else:
            self.handle_no_qr_visual(image, current_time, width, height)
            self.handle_no_qr_logic(current_time)
        
        # Instructions
        cv2.putText(image, "Press 'R' to stop and rescan | 'Q' to quit", 
                    (width - 450, height - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)
        
        return image
    
    def handle_no_qr_visual(self, image, current_time, width, height):
        """Visual feedback when QR is lost"""
        time_since_last = current_time - self.last_detection_time
        if time_since_last > self.QR_LOST_TIMEOUT:
            cv2.putText(image, "QR CODE LOST - STOPPED", (10, height - 50),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 3)
        else:
            cv2.putText(image, f"Searching... ({time_since_last:.1f}s)", (10, height - 50),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
    
    def handle_no_qr_logic(self, current_time):
        """Logic when no QR code is detected in following mode"""
        self.no_qr_counter += 1
        time_since_last = current_time - self.last_detection_time
        if time_since_last > self.QR_LOST_TIMEOUT:
            self.execute_steering('S', current_time)
            self.send_speed('0')
    
    def draw_steering_arrow(self, image, steer, width, height):
        """Draw a visual arrow showing steering direction"""
        arrow_y = 120
        center_x = width // 2
        
        if steer == 'L':
            cv2.arrowedLine(image, (center_x, arrow_y), (center_x - 100, arrow_y),
                            (255, 0, 255), 5, tipLength=0.3)
        elif steer == 'R':
            cv2.arrowedLine(image, (center_x, arrow_y), (center_x + 100, arrow_y),
                            (255, 165, 0), 5, tipLength=0.3)
        else:
            cv2.arrowedLine(image, (center_x, arrow_y + 20), (center_x, arrow_y - 40),
                            (0, 255, 0), 5, tipLength=0.3)
    
    def publish_status(self, timestamp, qr_detected, qr_x, qr_size, steer, speed, qr_data):
        """Publish detection status"""
        status = {
            "timestamp": timestamp,
            "qr_detected": qr_detected,
            "qr_position_x": float(qr_x),
            "qr_size": float(qr_size),
            "steering": steer,
            "speed": speed,
            "qr_data": qr_data if qr_data else ""
        }
        msg = String()
        msg.data = json.dumps(status)
        self.status_pub.publish(msg)
    
    def start_following(self):
        """Switch from scanning to following mode"""
        self.scanning_mode = False
        self.following_mode = True
        self.last_detection_time = time.time()
        
        self.get_logger().info("="*60)
        self.get_logger().info("🚀 FOLLOWING MODE ACTIVATED!")
        self.get_logger().info(f"🎯 Target QR: {self.target_qr_data[:50]}")
        self.get_logger().info("="*60)
    
    def reset_to_scanning(self):
        """Reset back to scanning mode"""
        self.scanning_mode = True
        self.following_mode = False
        self.scan_confirmed = False
        self.scan_confirm_counter = 0
        self.target_qr_data = None
        
        # Stop vehicle
        if self.ser:
            self.ser.write(b'0')
            self.ser.write(b'S')
        
        self.get_logger().info("="*60)
        self.get_logger().info("🔄 RESET TO SCANNING MODE")
        self.get_logger().info("="*60)
    
    def decide_action(self, qr_x, qr_y, qr_size, frame_width, frame_height):
        """Decide steering and speed based on QR position and size"""
        qr_position = qr_x / frame_width
        center_offset = abs(qr_position - 0.5)
        
        # Steering
        if qr_position < self.LEFT_THRESHOLD:
            steer = 'L'
        elif qr_position > self.RIGHT_THRESHOLD:
            steer = 'R'
        else:
            if center_offset < self.CENTER_DEADZONE:
                steer = 'S'
            elif qr_position < 0.5:
                steer = 'L'
            else:
                steer = 'R'
        
        # Speed based on size
        if qr_size > self.CLOSE_SIZE:
            speed = '2'
        elif qr_size > self.MED_SIZE:
            speed = '4'
        elif qr_size > self.FAR_SIZE:
            speed = '6'
        else:
            speed = '7'
        
        return steer, speed
    
    def execute_steering(self, desired_steer, current_time):
        """Execute steering with debouncing"""
        time_since_last = current_time - self.last_steering_time
        
        if desired_steer != self.current_steering or time_since_last >= self.MIN_CMD_INTERVAL:
            self.send_steering_command(desired_steer)
            self.current_steering = desired_steer
            self.last_steering_time = current_time
    
    def send_steering_command(self, cmd):
        """Send steering to Arduino"""
        if cmd != self.last_steering_cmd and self.ser:
            try:
                self.ser.write(cmd.encode())
                self.last_steering_cmd = cmd
            except Exception as e:
                self.get_logger().error(f"Steering error: {e}")
    
    def send_speed(self, speed):
        """Send speed to Arduino"""
        if speed != self.last_speed and self.ser:
            try:
                self.ser.write(speed.encode())
                self.last_speed = speed
            except Exception as e:
                self.get_logger().error(f"Speed error: {e}")
    
    def __del__(self):
        """Cleanup"""
        if hasattr(self, 'camera'):
            self.camera.release()
        cv2.destroyAllWindows()
        
        try:
            if self.ser:
                self.ser.write(b'0')
                self.ser.write(b'S')
                self.ser.close()
        except:
            pass

def main(args=None):
    rclpy.init(args=args)
    node = QRCodeFollower()
    
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        node.get_logger().info("Shutting down...")
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
