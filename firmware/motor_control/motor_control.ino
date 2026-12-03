// ==============================
// ACTIVE-LOW RELAY DEFINITIONS
// ==============================
#define RELAY_ON  LOW
#define RELAY_OFF HIGH

// RIGHT steering relays
const int R1 = 4;
const int R2 = 5;

// LEFT steering relays
const int L1 = 2;
const int L2 = 3;

// DRIVE MOTOR
const int MOTOR_PIN = 9;

// ==============================
// TIMING CONFIG (TUNE THESE)
// ==============================
const unsigned long STEER_TIME = 400;        // ms wheel movement per command
const unsigned long RELAY_SWITCH_DELAY = 150; // ms dead-time between relay switches
const unsigned long CENTER_TIMEOUT = 100;     // ms to ensure center command registers

// ==============================
// STEERING STATE MACHINE
// ==============================
enum SteeringState {
  STEER_IDLE,
  STEER_DEADTIME,
  STEER_LEFT_ACTIVE,
  STEER_RIGHT_ACTIVE,
  STEER_CENTERING
};

SteeringState steeringState = STEER_IDLE;
unsigned long stateStartTime = 0;

// Track current wheel position estimate
enum WheelPosition {
  POS_CENTER,
  POS_LEFT,
  POS_RIGHT,
  POS_UNKNOWN
};

WheelPosition currentPosition = POS_UNKNOWN;
char lastCommand = 'S';  // Track last steering command received

// ==============================
// SETUP
// ==============================
void setup() {
  Serial.begin(115200);
  
  pinMode(R1, OUTPUT);
  pinMode(R2, OUTPUT);
  pinMode(L1, OUTPUT);
  pinMode(L2, OUTPUT);
  pinMode(MOTOR_PIN, OUTPUT);
  
  allRelaysOff();
  analogWrite(MOTOR_PIN, 0);
  
  // At startup, assume we need to center
  currentPosition = POS_UNKNOWN;
  
  Serial.println("Arduino Steering Controller Ready");
  Serial.println("Commands: L (left), R (right), S (straight/center), 0-9 (speed)");
}

// ==============================
// MAIN LOOP
// ==============================
void loop() {
  handleSteeringState();
  handleSerial();
}

// ==============================
// SERIAL HANDLING
// ==============================
void handleSerial() {
  if (!Serial.available()) return;
  
  char cmd = Serial.read();
  
  // Skip newlines and carriage returns
  if (cmd == '\n' || cmd == '\r') return;
  
  // ---- STEERING COMMANDS ----
  if (cmd == 'L') {
    handleLeftCommand();
  }
  else if (cmd == 'R') {
    handleRightCommand();
  }
  else if (cmd == 'S') {
    handleStraightCommand();
  }
  // ---- SPEED COMMANDS (0–9) ----
  else if (cmd >= '0' && cmd <= '9') {
    int level = cmd - '0';
    int speed = map(level, 0, 9, 0, 100);
    analogWrite(MOTOR_PIN, constrain(speed, 0, 100));
  }
}

// ==============================
// STEERING COMMAND HANDLERS
// ==============================
void handleLeftCommand() {
  // Only accept if idle
  if (steeringState != STEER_IDLE) return;
  
  lastCommand = 'L';
  
  // If already at left, ignore (wheel can't go more left)
  if (currentPosition == POS_LEFT) {
    Serial.println("Already at LEFT position");
    return;
  }
  
  // Start left steering
  startSteerLeft();
  currentPosition = POS_LEFT;
  Serial.println("Steering LEFT");
}

void handleRightCommand() {
  // Only accept if idle
  if (steeringState != STEER_IDLE) return;
  
  lastCommand = 'R';
  
  // If already at right, ignore (wheel can't go more right)
  if (currentPosition == POS_RIGHT) {
    Serial.println("Already at RIGHT position");
    return;
  }
  
  // Start right steering
  startSteerRight();
  currentPosition = POS_RIGHT;
  Serial.println("Steering RIGHT");
}

void handleStraightCommand() {
  // Only accept if idle
  if (steeringState != STEER_IDLE) return;
  
  lastCommand = 'S';
  
  // If already centered, ignore
  if (currentPosition == POS_CENTER) {
    Serial.println("Already CENTERED");
    return;
  }
  
  // Determine which way to center based on current position
  if (currentPosition == POS_LEFT) {
    // Turn right to center from left
    Serial.println("Centering from LEFT (turning right)");
    startSteerRight();
    steeringState = STEER_CENTERING;  // Mark as centering operation
  }
  else if (currentPosition == POS_RIGHT) {
    // Turn left to center from right
    Serial.println("Centering from RIGHT (turning left)");
    startSteerLeft();
    steeringState = STEER_CENTERING;  // Mark as centering operation
  }
  else if (currentPosition == POS_UNKNOWN) {
    // Don't know where we are - try brief center pulse
    Serial.println("Position unknown - performing center calibration");
    allRelaysOff();
    steeringState = STEER_IDLE;
    currentPosition = POS_CENTER;
  }
}

// ==============================
// STEERING STATE HANDLER
// ==============================
void handleSteeringState() {
  unsigned long now = millis();
  
  switch (steeringState) {
    case STEER_IDLE:
      // Nothing to do - waiting for command
      break;
      
    case STEER_DEADTIME:
      // Waiting for relays to settle before activating motor direction
      if (now - stateStartTime >= RELAY_SWITCH_DELAY) {
        if (digitalRead(L1) == RELAY_ON) {
          steeringState = STEER_LEFT_ACTIVE;
        } else {
          steeringState = STEER_RIGHT_ACTIVE;
        }
        stateStartTime = now;
      }
      break;
      
    case STEER_LEFT_ACTIVE:
      if (now - stateStartTime >= STEER_TIME) {
        allRelaysOff();
        steeringState = STEER_IDLE;
        Serial.println("LEFT steering complete");
      }
      break;
      
    case STEER_RIGHT_ACTIVE:
      if (now - stateStartTime >= STEER_TIME) {
        allRelaysOff();
        steeringState = STEER_IDLE;
        Serial.println("RIGHT steering complete");
      }
      break;
      
    case STEER_CENTERING:
      // Centering uses same timing as normal steering
      if (now - stateStartTime >= STEER_TIME) {
        allRelaysOff();
        steeringState = STEER_IDLE;
        currentPosition = POS_CENTER;
        Serial.println("Centering complete - now at CENTER");
      }
      break;
  }
}

// ==============================
// STEERING COMMAND STARTERS
// ==============================
void startSteerLeft() {
  allRelaysOff();
  delay(10);  // Brief delay for relay contacts to open
  digitalWrite(L1, RELAY_ON);
  digitalWrite(L2, RELAY_ON);
  steeringState = STEER_DEADTIME;
  stateStartTime = millis();
}

void startSteerRight() {
  allRelaysOff();
  delay(10);  // Brief delay for relay contacts to open
  digitalWrite(R1, RELAY_ON);
  digitalWrite(R2, RELAY_ON);
  steeringState = STEER_DEADTIME;
  stateStartTime = millis();
}

// ==============================
// SAFETY FUNCTIONS
// ==============================
void allRelaysOff() {
  digitalWrite(R1, RELAY_OFF);
  digitalWrite(R2, RELAY_OFF);
  digitalWrite(L1, RELAY_OFF);
  digitalWrite(L2, RELAY_OFF);
}

// ==============================
// EMERGENCY STOP (Optional)
// ==============================
void emergencyStop() {
  allRelaysOff();
  analogWrite(MOTOR_PIN, 0);
  steeringState = STEER_IDLE;
  Serial.println("EMERGENCY STOP");
}
