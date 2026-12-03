import sys
import json
import signal
import subprocess
import os
import rclpy
from rclpy.node import Node
from std_msgs.msg import String
import serial
import time

from PyQt5.QtCore import QTimer, Qt, QThread, pyqtSignal
from PyQt5.QtGui import QImage, QPixmap
from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTextEdit, QStackedWidget, QGroupBox, QGridLayout, QSlider
)
import cv2

# ROS environment setup
ROS_SETUP_1 = "source /opt/ros/jazzy/setup.bash"
ROS_SETUP_2 = "source ~/ros2_ws/install/setup.bash"

# Your commands
CMD_LIDAR_LAUNCH = "ros2 launch rplidar_ros rplidar_c1_launch.py"
CMD_AVOIDANCE_RUN = "ros2 run lidar_reader lidar_obstacle_avoidance"
CMD_QR_FOLLOWER = "ros2 run lidar_reader qr_code_follower"


def bash_cmd(cmd: str):
    return ["/bin/bash", "-lc", cmd]


class CameraThread(QThread):
    """Thread for capturing camera frames"""
    frame_ready = pyqtSignal(object)
    
    def __init__(self):
        super().__init__()
        self.running = True
        self.cap = None
        
    def run(self):
        self.cap = cv2.VideoCapture(0)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        
        while self.running:
            ret, frame = self.cap.read()
            if ret:
                self.frame_ready.emit(frame)
            time.sleep(0.033)  # ~30 FPS
    
    def stop(self):
        self.running = False
        if self.cap:
            self.cap.release()


class StatusSubscriber(Node):
    def __init__(self, on_status_callback):
        super().__init__("lidar_ui_status_sub")
        self._on_status_callback = on_status_callback
        self.sub = self.create_subscription(
            String,
            "/obstacle_avoidance/status",
            self._cb,
            10
        )

    def _cb(self, msg: String):
        try:
            data = json.loads(msg.data)
        except Exception:
            data = {"raw": msg.data}
        self._on_status_callback(data)


class QRStatusSubscriber(Node):
    def __init__(self, on_status_callback):
        super().__init__("qr_ui_status_sub")
        self._on_status_callback = on_status_callback
        self.sub = self.create_subscription(
            String,
            "/qr_follower/status",
            self._cb,
            10
        )

    def _cb(self, msg: String):
        try:
            data = json.loads(msg.data)
        except Exception:
            data = {"raw": msg.data}
        self._on_status_callback(data)


class StartPage(QWidget):
    def __init__(self, on_lidar_clicked, on_qr_clicked, on_manual_clicked):
        super().__init__()
        layout = QVBoxLayout()

        title = QLabel("Autonomous Vehicle Controller")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("font-size: 24px; font-weight: 700; margin-bottom: 20px;")
        layout.addWidget(title)

        desc = QLabel("Choose a mode to start:")
        desc.setAlignment(Qt.AlignCenter)
        desc.setStyleSheet("font-size: 14px; color: #666; margin-bottom: 30px;")
        layout.addWidget(desc)

        # LIDAR Obstacle Avoidance Button
        self.btn_lidar = QPushButton("🛡️ LIDAR Obstacle Avoidance")
        self.btn_lidar.setStyleSheet("""
            font-size: 16px; 
            padding: 20px; 
            font-weight: 600;
            background-color: #2196F3;
            color: white;
            border-radius: 8px;
            margin: 10px;
        """)
        self.btn_lidar.clicked.connect(on_lidar_clicked)
        layout.addWidget(self.btn_lidar)

        lidar_desc = QLabel("• Autonomous navigation with obstacle detection\n• Real-time LIDAR sensor data processing")
        lidar_desc.setAlignment(Qt.AlignCenter)
        lidar_desc.setStyleSheet("font-size: 12px; color: #888; margin-bottom: 20px;")
        layout.addWidget(lidar_desc)

        # Object Tracing Button
        self.btn_qr = QPushButton("🎯 Object Tracing")
        self.btn_qr.setStyleSheet("""
            font-size: 16px; 
            padding: 20px; 
            font-weight: 600;
            background-color: #4CAF50;
            color: white;
            border-radius: 8px;
            margin: 10px;
        """)
        self.btn_qr.clicked.connect(on_qr_clicked)
        layout.addWidget(self.btn_qr)

        qr_desc = QLabel("• QR code detection and following\n• Camera-based visual tracking")
        qr_desc.setAlignment(Qt.AlignCenter)
        qr_desc.setStyleSheet("font-size: 12px; color: #888; margin-bottom: 20px;")
        layout.addWidget(qr_desc)

        # Manual Control Button
        self.btn_manual = QPushButton("🎮 Manual Control")
        self.btn_manual.setStyleSheet("""
            font-size: 16px; 
            padding: 20px; 
            font-weight: 600;
            background-color: #FF9800;
            color: white;
            border-radius: 8px;
            margin: 10px;
        """)
        self.btn_manual.clicked.connect(on_manual_clicked)
        layout.addWidget(self.btn_manual)

        manual_desc = QLabel("• Direct vehicle control with camera feed\n• Manual steering and speed control")
        manual_desc.setAlignment(Qt.AlignCenter)
        manual_desc.setStyleSheet("font-size: 12px; color: #888; margin-bottom: 20px;")
        layout.addWidget(manual_desc)

        self.status = QLabel("Status: Ready")
        self.status.setAlignment(Qt.AlignCenter)
        self.status.setStyleSheet("font-size: 13px; color: #555; margin-top: 20px;")
        layout.addWidget(self.status)

        layout.addStretch(1)
        self.setLayout(layout)

    def set_status(self, text: str):
        self.status.setText(f"Status: {text}")


class ManualControlPage(QWidget):
    def __init__(self, on_stop_clicked):
        super().__init__()
        self.serial_conn = None
        self.current_speed = '0'
        self.current_steering = 'S'
        
        # Main layout
        main_layout = QHBoxLayout()
        
        # Left side - Speed controls
        left_panel = QVBoxLayout()
        left_panel.setAlignment(Qt.AlignTop)
        
        speed_box = QGroupBox("Speed Control")
        speed_box.setStyleSheet("font-size: 14px; font-weight: 600;")
        speed_layout = QVBoxLayout()
        
        # Speed display
        self.speed_label = QLabel("Speed: 0")
        self.speed_label.setAlignment(Qt.AlignCenter)
        self.speed_label.setStyleSheet("font-size: 20px; font-weight: 700; margin: 10px;")
        speed_layout.addWidget(self.speed_label)
        
        # Speed slider
        self.speed_slider = QSlider(Qt.Vertical)
        self.speed_slider.setMinimum(0)
        self.speed_slider.setMaximum(9)
        self.speed_slider.setValue(0)
        self.speed_slider.setTickPosition(QSlider.TicksRight)
        self.speed_slider.setTickInterval(1)
        self.speed_slider.valueChanged.connect(self.on_speed_change)
        self.speed_slider.setStyleSheet("""
            QSlider::groove:vertical {
                background: #ddd;
                width: 20px;
                border-radius: 10px;
            }
            QSlider::handle:vertical {
                background: #FF9800;
                height: 30px;
                border-radius: 15px;
                margin: -5px 0;
            }
        """)
        speed_layout.addWidget(self.speed_slider, alignment=Qt.AlignCenter)
        
        # Go/Stop buttons
        self.btn_forward = QPushButton("⬆ GO FORWARD")
        self.btn_forward.setStyleSheet("""
            font-size: 14px; 
            padding: 15px; 
            font-weight: 600;
            background-color: #4CAF50;
            color: white;
            border-radius: 8px;
            margin: 5px;
        """)
        self.btn_forward.pressed.connect(self.go_forward)
        self.btn_forward.released.connect(self.stop_vehicle)
        speed_layout.addWidget(self.btn_forward)
        
        self.btn_stop = QPushButton("⏹ STOP")
        self.btn_stop.setStyleSheet("""
            font-size: 14px; 
            padding: 15px; 
            font-weight: 600;
            background-color: #f44336;
            color: white;
            border-radius: 8px;
            margin: 5px;
        """)
        self.btn_stop.clicked.connect(self.emergency_stop)
        speed_layout.addWidget(self.btn_stop)
        
        speed_box.setLayout(speed_layout)
        left_panel.addWidget(speed_box)
        
        # Status log
        log_box = QGroupBox("Control Log")
        log_layout = QVBoxLayout()
        self.log = QTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumHeight(150)
        log_layout.addWidget(self.log)
        log_box.setLayout(log_layout)
        left_panel.addWidget(log_box)
        
        left_panel.addStretch()
        
        # Center - Camera feed
        center_panel = QVBoxLayout()
        
        self.camera_label = QLabel()
        self.camera_label.setMinimumSize(640, 480)
        self.camera_label.setMaximumSize(640, 480)
        self.camera_label.setStyleSheet("border: 2px solid #333; background-color: #000;")
        self.camera_label.setAlignment(Qt.AlignCenter)
        center_panel.addWidget(self.camera_label)
        
        # Right side - Steering controls
        right_panel = QVBoxLayout()
        right_panel.setAlignment(Qt.AlignTop)
        
        steer_box = QGroupBox("Steering Control")
        steer_box.setStyleSheet("font-size: 14px; font-weight: 600;")
        steer_layout = QVBoxLayout()
        
        # Steering indicator
        self.steer_label = QLabel("◉ CENTER")
        self.steer_label.setAlignment(Qt.AlignCenter)
        self.steer_label.setStyleSheet("font-size: 18px; font-weight: 700; margin: 10px;")
        steer_layout.addWidget(self.steer_label)
        
        # Left button
        self.btn_left = QPushButton("⬅ LEFT")
        self.btn_left.setStyleSheet("""
            font-size: 16px; 
            padding: 20px; 
            font-weight: 600;
            background-color: #2196F3;
            color: white;
            border-radius: 8px;
            margin: 10px;
        """)
        self.btn_left.pressed.connect(self.steer_left)
        self.btn_left.released.connect(self.steer_center)
        steer_layout.addWidget(self.btn_left)
        
        # Right button
        self.btn_right = QPushButton("RIGHT ➡")
        self.btn_right.setStyleSheet("""
            font-size: 16px; 
            padding: 20px; 
            font-weight: 600;
            background-color: #2196F3;
            color: white;
            border-radius: 8px;
            margin: 10px;
        """)
        self.btn_right.pressed.connect(self.steer_right)
        self.btn_right.released.connect(self.steer_center)
        steer_layout.addWidget(self.btn_right)
        
        steer_box.setLayout(steer_layout)
        right_panel.addWidget(steer_box)
        right_panel.addStretch()
        
        # Exit button
        self.btn_exit = QPushButton("⏹ Exit Manual Control")
        self.btn_exit.setStyleSheet("""
            font-size: 14px; 
            padding: 10px; 
            font-weight: 600;
            background-color: #555;
            color: white;
            border-radius: 8px;
        """)
        self.btn_exit.clicked.connect(on_stop_clicked)
        right_panel.addWidget(self.btn_exit)
        
        # Add panels to main layout
        main_layout.addLayout(left_panel, 1)
        main_layout.addLayout(center_panel, 2)
        main_layout.addLayout(right_panel, 1)
        
        self.setLayout(main_layout)
        
        # Camera thread
        self.camera_thread = None
        
    def start_camera(self):
        """Start camera feed"""
        try:
            self.camera_thread = CameraThread()
            self.camera_thread.frame_ready.connect(self.update_frame)
            self.camera_thread.start()
            self.log.append("📷 Camera started")
        except Exception as e:
            self.log.append(f"❌ Camera error: {e}")
    
    def stop_camera(self):
        """Stop camera feed"""
        if self.camera_thread:
            self.camera_thread.stop()
            self.camera_thread.wait()
            self.camera_thread = None
    
    def update_frame(self, frame):
        """Update camera display"""
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb_frame.shape
        bytes_per_line = ch * w
        qt_image = QImage(rgb_frame.data, w, h, bytes_per_line, QImage.Format_RGB888)
        self.camera_label.setPixmap(QPixmap.fromImage(qt_image))
    
    def connect_serial(self):
        """Connect to Arduino"""
        try:
            self.serial_conn = serial.Serial('/dev/arduino', 115200, timeout=1)
            time.sleep(2)
            self.log.append("✅ Connected to Arduino")
            return True
        except Exception as e:
            self.log.append(f"❌ Serial connection error: {e}")
            return False
    
    def disconnect_serial(self):
        """Disconnect from Arduino"""
        if self.serial_conn:
            try:
                self.serial_conn.write(b'0')  # Stop
                self.serial_conn.write(b'S')  # Center
                self.serial_conn.close()
                self.log.append("🔌 Disconnected from Arduino")
            except:
                pass
            self.serial_conn = None
    
    def send_command(self, cmd):
        """Send command to Arduino"""
        if self.serial_conn:
            try:
                self.serial_conn.write(cmd.encode())
                return True
            except Exception as e:
                self.log.append(f"❌ Send error: {e}")
                return False
        return False
    
    def on_speed_change(self, value):
        """Handle speed slider change"""
        self.current_speed = str(value)
        self.speed_label.setText(f"Speed: {value}")
    
    def go_forward(self):
        """Send forward command with current speed"""
        if self.send_command(self.current_speed):
            self.log.append(f"⚡ Forward at speed {self.current_speed}")
    
    def stop_vehicle(self):
        """Stop vehicle movement"""
        if self.send_command('0'):
            self.log.append("⏹ Vehicle stopped")
    
    def emergency_stop(self):
        """Emergency stop"""
        self.speed_slider.setValue(0)
        self.current_speed = '0'
        if self.send_command('0'):
            self.log.append("🚨 EMERGENCY STOP")
    
    def steer_left(self):
        """Steer left"""
        self.current_steering = 'L'
        if self.send_command('L'):
            self.steer_label.setText("⬅ LEFT")
            self.steer_label.setStyleSheet("font-size: 18px; font-weight: 700; margin: 10px; color: #2196F3;")
            self.log.append("↩ Steering LEFT")
    
    def steer_right(self):
        """Steer right"""
        self.current_steering = 'R'
        if self.send_command('R'):
            self.steer_label.setText("RIGHT ➡")
            self.steer_label.setStyleSheet("font-size: 18px; font-weight: 700; margin: 10px; color: #2196F3;")
            self.log.append("↪ Steering RIGHT")
    
    def steer_center(self):
        """Center steering"""
        self.current_steering = 'S'
        if self.send_command('S'):
            self.steer_label.setText("◉ CENTER")
            self.steer_label.setStyleSheet("font-size: 18px; font-weight: 700; margin: 10px; color: #000;")
            self.log.append("⊙ Steering CENTER")


class DashboardPage(QWidget):
    def __init__(self, on_stop_clicked):
        super().__init__()
        main = QVBoxLayout()

        header = QHBoxLayout()
        title = QLabel("LIDAR Dashboard")
        title.setStyleSheet("font-size: 20px; font-weight: 700;")
        header.addWidget(title)

        header.addStretch(1)

        self.btn_stop = QPushButton("⏹ Stop System")
        self.btn_stop.setStyleSheet("font-size: 14px; padding: 8px; font-weight: 600;")
        self.btn_stop.clicked.connect(on_stop_clicked)
        header.addWidget(self.btn_stop)

        main.addLayout(header)

        box = QGroupBox("LIDAR Metrics + Decision")
        grid = QGridLayout()

        self.lbl_front = QLabel("-")
        self.lbl_lf = QLabel("-")
        self.lbl_rf = QLabel("-")
        self.lbl_ls = QLabel("-")
        self.lbl_rs = QLabel("-")
        self.lbl_steer = QLabel("-")
        self.lbl_wheel = QLabel("-")
        self.lbl_speed = QLabel("-")

        def add_row(r, name, widget):
            n = QLabel(name)
            n.setStyleSheet("font-weight: 600;")
            grid.addWidget(n, r, 0)
            grid.addWidget(widget, r, 1)

        add_row(0, "Front min (m)", self.lbl_front)
        add_row(1, "Left-Front min (m)", self.lbl_lf)
        add_row(2, "Right-Front min (m)", self.lbl_rf)
        add_row(3, "Left side avg (m)", self.lbl_ls)
        add_row(4, "Right side avg (m)", self.lbl_rs)
        add_row(5, "Desired steer", self.lbl_steer)
        add_row(6, "Wheel position", self.lbl_wheel)
        add_row(7, "Speed cmd", self.lbl_speed)

        box.setLayout(grid)
        main.addWidget(box)

        logbox = QGroupBox("Live Log")
        v = QVBoxLayout()
        self.log = QTextEdit()
        self.log.setReadOnly(True)
        v.addWidget(self.log)
        logbox.setLayout(v)
        main.addWidget(logbox)

        self.setLayout(main)

    def update_status(self, data: dict):
        def fmt(key, default="-"):
            val = data.get(key, default)
            if isinstance(val, float):
                return f"{val:.2f}"
            return str(val)

        self.lbl_front.setText(fmt("front_min"))
        self.lbl_lf.setText(fmt("left_front_min"))
        self.lbl_rf.setText(fmt("right_front_min"))
        self.lbl_ls.setText(fmt("left_side_avg"))
        self.lbl_rs.setText(fmt("right_side_avg"))

        steer = fmt("desired_steer")
        wheel = fmt("wheel_position")
        speed = fmt("speed")

        self.lbl_steer.setText(steer)
        self.lbl_wheel.setText(wheel)
        self.lbl_speed.setText(speed)

        if steer == "L":
            self.lbl_steer.setStyleSheet("font-weight: 800; color: #1e88e5; font-size: 16px;")
        elif steer == "R":
            self.lbl_steer.setStyleSheet("font-weight: 800; color: #e53935; font-size: 16px;")
        elif steer == "C":
            self.lbl_steer.setStyleSheet("font-weight: 800; color: #43a047; font-size: 16px;")
        else:
            self.lbl_steer.setStyleSheet("font-weight: 700;")

        line = (
            f"F:{fmt('front_min')} LF:{fmt('left_front_min')} RF:{fmt('right_front_min')} "
            f"LS:{fmt('left_side_avg')} RS:{fmt('right_side_avg')} "
            f"| Steer:{steer} Wheel:{wheel} Speed:{speed}"
        )
        self.log.append(line)
        self.log.moveCursor(self.log.textCursor().End)


class QRDashboardPage(QWidget):
    def __init__(self, on_stop_clicked):
        super().__init__()
        main = QVBoxLayout()

        header = QHBoxLayout()
        title = QLabel("QR Code Follower Dashboard")
        title.setStyleSheet("font-size: 20px; font-weight: 700;")
        header.addWidget(title)

        header.addStretch(1)

        self.btn_stop = QPushButton("⏹ Stop System")
        self.btn_stop.setStyleSheet("font-size: 14px; padding: 8px; font-weight: 600;")
        self.btn_stop.clicked.connect(on_stop_clicked)
        header.addWidget(self.btn_stop)

        main.addLayout(header)

        info = QLabel(
            "📷 Camera window opened separately\n"
            "🎯 Follow QR code instructions in camera window:\n"
            "   • Show QR code to camera\n"
            "   • Press 'S' to start following\n"
            "   • Press 'R' to reset\n"
            "   • Press 'Q' to quit"
        )
        info.setStyleSheet("font-size: 13px; padding: 15px; background-color: #f0f0f0; border-radius: 5px;")
        main.addWidget(info)

        box = QGroupBox("QR Detection Status")
        grid = QGridLayout()

        self.lbl_detected = QLabel("-")
        self.lbl_position = QLabel("-")
        self.lbl_size = QLabel("-")
        self.lbl_steering = QLabel("-")
        self.lbl_speed = QLabel("-")
        self.lbl_qr_data = QLabel("-")

        def add_row(r, name, widget):
            n = QLabel(name)
            n.setStyleSheet("font-weight: 600;")
            grid.addWidget(n, r, 0)
            grid.addWidget(widget, r, 1)

        add_row(0, "QR Detected", self.lbl_detected)
        add_row(1, "Position X", self.lbl_position)
        add_row(2, "QR Size", self.lbl_size)
        add_row(3, "Steering", self.lbl_steering)
        add_row(4, "Speed", self.lbl_speed)
        add_row(5, "QR Data", self.lbl_qr_data)

        box.setLayout(grid)
        main.addWidget(box)

        logbox = QGroupBox("Live Log")
        v = QVBoxLayout()
        self.log = QTextEdit()
        self.log.setReadOnly(True)
        v.addWidget(self.log)
        logbox.setLayout(v)
        main.addWidget(logbox)

        self.setLayout(main)

    def update_status(self, data: dict):
        def fmt(key, default="-"):
            val = data.get(key, default)
            if isinstance(val, float):
                return f"{val:.2f}"
            return str(val)

        detected = "✅ Yes" if data.get("qr_detected", False) else "❌ No"
        self.lbl_detected.setText(detected)
        self.lbl_position.setText(fmt("qr_position_x"))
        self.lbl_size.setText(fmt("qr_size"))
        
        steer = fmt("steering")
        self.lbl_steering.setText(steer)
        
        if steer == "L":
            self.lbl_steering.setStyleSheet("font-weight: 800; color: #9C27B0; font-size: 16px;")
        elif steer == "R":
            self.lbl_steering.setStyleSheet("font-weight: 800; color: #FF9800; font-size: 16px;")
        elif steer == "S":
            self.lbl_steering.setStyleSheet("font-weight: 800; color: #4CAF50; font-size: 16px;")
        else:
            self.lbl_steering.setStyleSheet("font-weight: 700;")
        
        self.lbl_speed.setText(fmt("speed"))
        
        qr_data = data.get("qr_data", "-")
        if len(qr_data) > 40:
            qr_data = qr_data[:40] + "..."
        self.lbl_qr_data.setText(qr_data)

        line = (
            f"Detected:{detected} | Pos:{fmt('qr_position_x')} Size:{fmt('qr_size')} "
            f"| Steer:{steer} Speed:{fmt('speed')}"
        )
        self.log.append(line)
        self.log.moveCursor(self.log.textCursor().End)


class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Autonomous Vehicle Control Center")
        self.resize(1200, 700)

        self.stack = QStackedWidget()
        self.start_page = StartPage(self.start_lidar_system, self.start_qr_system, self.start_manual_control)
        self.dashboard_page = DashboardPage(self.stop_lidar_system)
        self.qr_dashboard_page = QRDashboardPage(self.stop_qr_system)
        self.manual_control_page = ManualControlPage(self.stop_manual_control)

        self.stack.addWidget(self.start_page)
        self.stack.addWidget(self.dashboard_page)
        self.stack.addWidget(self.qr_dashboard_page)
        self.stack.addWidget(self.manual_control_page)

        layout = QVBoxLayout()
        layout.addWidget(self.stack)
        self.setLayout(layout)

        self.lidar_proc = None
        self.avoid_proc = None
        self.qr_proc = None
        self.current_mode = None  # 'lidar', 'qr', or 'manual'

        rclpy.init(args=None)
        self.lidar_node = StatusSubscriber(self.on_lidar_status)
        self.qr_node = QRStatusSubscriber(self.on_qr_status)

        self.spin_timer = QTimer()
        self.spin_timer.timeout.connect(self.spin_once)
        self.spin_timer.start(20)

        signal.signal(signal.SIGINT, self._sig_close)
        signal.signal(signal.SIGTERM, self._sig_close)

        self._got_first_lidar_status = False
        self._got_first_qr_status = False

    def spin_once(self):
        rclpy.spin_once(self.lidar_node, timeout_sec=0.0)
        rclpy.spin_once(self.qr_node, timeout_sec=0.0)

    def on_lidar_status(self, data: dict):
        if not self._got_first_lidar_status and self.current_mode == 'lidar':
            self._got_first_lidar_status = True
            self.stack.setCurrentWidget(self.dashboard_page)
        if self.current_mode == 'lidar':
            self.dashboard_page.update_status(data)

    def on_qr_status(self, data: dict):
        if not self._got_first_qr_status and self.current_mode == 'qr':
            self._got_first_qr_status = True
            self.stack.setCurrentWidget(self.qr_dashboard_page)
        if self.current_mode == 'qr':
            self.qr_dashboard_page.update_status(data)

    def start_manual_control(self):
        if self.lidar_proc or self.avoid_proc or self.qr_proc:
            self.start_page.set_status("A system is already running")
            return

        self.start_page.set_status("Starting Manual Control...")
        self.current_mode = 'manual'

        # Connect to Arduino and start camera
        if self.manual_control_page.connect_serial():
            self.manual_control_page.start_camera()
            self.stack.setCurrentWidget(self.manual_control_page)
        else:
            self.start_page.set_status("Failed to connect to Arduino")
            self.current_mode = None

    def stop_manual_control(self):
        self.manual_control_page.log.append("=== STOPPING MANUAL CONTROL... ===")
        
        # Stop camera
        self.manual_control_page.stop_camera()
        
        # Disconnect serial
        self.manual_control_page.disconnect_serial()
        
        self.current_mode = None
        self.manual_control_page.log.append("=== MANUAL CONTROL STOPPED ===")
        self.stack.setCurrentWidget(self.start_page)
        self.start_page.set_status("Manual control stopped")

    def start_lidar_system(self):
        if self.lidar_proc or self.avoid_proc or self.qr_proc:
            self.start_page.set_status("A system is already running")
            return

        self.start_page.set_status("Starting LIDAR system...")
        self.current_mode = 'lidar'

        cmd1 = f"{ROS_SETUP_1} && {ROS_SETUP_2} && {CMD_LIDAR_LAUNCH}"
        cmd2 = f"{ROS_SETUP_1} && {ROS_SETUP_2} && {CMD_AVOIDANCE_RUN}"

        try:
            self.lidar_proc = subprocess.Popen(
                bash_cmd(cmd1),
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                preexec_fn=os.setsid
            )

            self.avoid_proc = subprocess.Popen(
                bash_cmd(cmd2),
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                preexec_fn=os.setsid
            )
        except Exception as e:
            self.start_page.set_status(f"Failed: {e}")
            self.lidar_proc = None
            self.avoid_proc = None
            self.current_mode = None
            return

        self._got_first_lidar_status = False
        self.stack.setCurrentWidget(self.dashboard_page)

    def start_qr_system(self):
        if self.lidar_proc or self.avoid_proc or self.qr_proc:
            self.start_page.set_status("A system is already running")
            return

        self.start_page.set_status("Starting QR Code Follower...")
        self.current_mode = 'qr'

        cmd = f"{ROS_SETUP_1} && {ROS_SETUP_2} && {CMD_QR_FOLLOWER}"

        try:
            self.qr_proc = subprocess.Popen(
                bash_cmd(cmd),
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                preexec_fn=os.setsid
            )
            self.qr_dashboard_page.log.append("✅ QR Code Follower started")
            self.qr_dashboard_page.log.append("📷 Check camera window for QR detection")
        except Exception as e:
            self.start_page.set_status(f"Failed: {e}")
            self.qr_proc = None
            self.current_mode = None
            return

        self._got_first_qr_status = False
        self.stack.setCurrentWidget(self.qr_dashboard_page)

    def stop_lidar_system(self):
        self.dashboard_page.log.append("=== STOPPING LIDAR SYSTEM... ===")
        
        for p in [self.avoid_proc, self.lidar_proc]:
            if p is not None:
                try:
                    pgid = os.getpgid(p.pid)
                    os.killpg(pgid, signal.SIGINT)
                    self.dashboard_page.log.append(f"Sent SIGINT to process group {pgid}")
                except ProcessLookupError:
                    self.dashboard_page.log.append("Process already terminated")
                except Exception as e:
                    self.dashboard_page.log.append(f"Error sending SIGINT: {e}")
        
        import time
        time.sleep(1)
        
        for p in [self.avoid_proc, self.lidar_proc]:
            if p is not None:
                try:
                    p.wait(timeout=3)
                    self.dashboard_page.log.append(f"Process {p.pid} terminated gracefully")
                except subprocess.TimeoutExpired:
                    self.dashboard_page.log.append(f"Process {p.pid} didn't stop, force killing...")
                    try:
                        pgid = os.getpgid(p.pid)
                        os.killpg(pgid, signal.SIGKILL)
                        p.wait(timeout=2)
                        self.dashboard_page.log.append(f"Process {p.pid} force killed")
                    except Exception as e:
                        self.dashboard_page.log.append(f"Error force killing: {e}")
                except Exception as e:
                    self.dashboard_page.log.append(f"Error waiting for process: {e}")

        self.avoid_proc = None
        self.lidar_proc = None
        self.current_mode = None
        self._got_first_lidar_status = False

        self.dashboard_page.log.append("=== SYSTEM STOPPED ===")
        self.stack.setCurrentWidget(self.start_page)
        self.start_page.set_status("LIDAR system stopped")

    def stop_qr_system(self):
        self.qr_dashboard_page.log.append("=== STOPPING QR SYSTEM... ===")
        
        if self.qr_proc is not None:
            try:
                pgid = os.getpgid(self.qr_proc.pid)
                os.killpg(pgid, signal.SIGINT)
                self.qr_dashboard_page.log.append(f"Sent SIGINT to process group {pgid}")
            except ProcessLookupError:
                self.qr_dashboard_page.log.append("Process already terminated")
            except Exception as e:
                self.qr_dashboard_page.log.append(f"Error sending SIGINT: {e}")
        
        import time
        time.sleep(1)
        
        if self.qr_proc is not None:
            try:
                self.qr_proc.wait(timeout=3)
                self.qr_dashboard_page.log.append(f"Process {self.qr_proc.pid} terminated gracefully")
            except subprocess.TimeoutExpired:
                self.qr_dashboard_page.log.append(f"Process {self.qr_proc.pid} didn't stop, force killing...")
                try:
                    pgid = os.getpgid(self.qr_proc.pid)
                    os.killpg(pgid, signal.SIGKILL)
                    self.qr_proc.wait(timeout=2)
                    self.qr_dashboard_page.log.append(f"Process {self.qr_proc.pid} force killed")
                except Exception as e:
                    self.qr_dashboard_page.log.append(f"Error force killing: {e}")
            except Exception as e:
                self.qr_dashboard_page.log.append(f"Error waiting for process: {e}")

        self.qr_proc = None
        self.current_mode = None
        self._got_first_qr_status = False

        self.qr_dashboard_page.log.append("=== SYSTEM STOPPED ===")
        self.stack.setCurrentWidget(self.start_page)
        self.start_page.set_status("QR system stopped")

    def _sig_close(self, *_):
        self.close()

    def closeEvent(self, event):
        if self.current_mode == 'lidar':
            self.stop_lidar_system()
        elif self.current_mode == 'qr':
            self.stop_qr_system()
        elif self.current_mode == 'manual':
            self.stop_manual_control()
        
        try:
            self.spin_timer.stop()
        except Exception:
            pass
        try:
            self.lidar_node.destroy_node()
        except Exception:
            pass
        try:
            self.qr_node.destroy_node()
        except Exception:
            pass
        try:
            rclpy.shutdown()
        except Exception:
            pass
        event.accept()


def main():
    app = QApplication(sys.argv)
    w = MainWindow()
    w.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
