"""
Gesture-Controlled Warehouse Robot Simulation
Lab Objective: Implement gesture-based control for AI robot navigation and task execution
"""

import cv2
import numpy as np
import random
import time
from enum import Enum
from collections import deque
import sys

# Test MediaPipe installation and validate API
try:
    import mediapipe as mp
except Exception as e:
    print("ERROR: Could not import mediapipe:", e)
    sys.exit(1)

# Validate expected attributes
if not hasattr(mp, "solutions") or not hasattr(mp.solutions, "hands"):
    print("ERROR: Installed 'mediapipe' is not the expected package or is corrupted.")
    print("mp file:", getattr(mp, "__file__", None))
    print("mp dir (first items):", dir(mp)[:40])
    print("Hint: remove any local 'mediapipe.py' file and reinstall the package for the same Python interpreter:")
    print("  python -m pip uninstall mediapipe -y")
    print("  python -m pip install mediapipe")
    sys.exit(1)

class CellType(Enum):
    """Enum for different cell types in the grid"""
    EMPTY = 0
    ROBOT = 1
    PICKUP = 2
    DROPOFF = 3

class Gesture(Enum):
    """Enum for recognized gestures"""
    NONE = 0
    SWIPE_UP = 1
    SWIPE_DOWN = 2
    SWIPE_LEFT = 3
    SWIPE_RIGHT = 4

class GestureDetector:
    """Handles gesture recognition using MediaPipe Hands"""
    
    def __init__(self):
        self.mp_hands = mp.solutions.hands
        self.mp_drawing = mp.solutions.drawing_utils
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=1,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.5
        )
        self.hand_positions = deque(maxlen=10)
        self.last_gesture_time = 0
        self.gesture_cooldown = 1.0  # seconds
        
    def detect_gesture(self, frame):
        """
        Detect hand gestures from video frame
        
        Args:
            frame: Input video frame
            
        Returns:
            Gesture: Detected gesture type
        """
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.hands.process(rgb_frame)
        
        current_time = time.time()
        gesture = Gesture.NONE
        
        if results.multi_hand_landmarks:
            for hand_landmarks in results.multi_hand_landmarks:
                # Draw hand landmarks
                self.mp_drawing.draw_landmarks(
                    frame, hand_landmarks, self.mp_hands.HAND_CONNECTIONS
                )
                
                # Get wrist position (landmark 0)
                wrist = hand_landmarks.landmark[0]
                self.hand_positions.append((wrist.x, wrist.y))
                
                # Detect swipe gesture if cooldown passed
                if (current_time - self.last_gesture_time > self.gesture_cooldown 
                    and len(self.hand_positions) >= 5):
                    gesture = self._analyze_swipe()
                    if gesture != Gesture.NONE:
                        self.last_gesture_time = current_time
                        self.hand_positions.clear()
        
        return gesture, frame
    
    def _analyze_swipe(self):
        """Analyze hand position history to detect swipe direction"""
        if len(self.hand_positions) < 2:
            return Gesture.NONE
        
        start = self.hand_positions[0]
        end = self.hand_positions[-1]
        
        dx = end[0] - start[0]
        dy = end[1] - start[1]
        
        threshold = 0.1
        
        if abs(dx) > abs(dy) and abs(dx) > threshold:
            return Gesture.SWIPE_RIGHT if dx > 0 else Gesture.SWIPE_LEFT
        elif abs(dy) > threshold:
            return Gesture.SWIPE_DOWN if dy > 0 else Gesture.SWIPE_UP
        
        return Gesture.NONE
    
    def release(self):
        """Release resources"""
        self.hands.close()

class WarehouseRobot:
    """Represents the robot navigating the warehouse grid"""
    
    def __init__(self, grid_size=5):
        self.grid_size = grid_size
        self.position = [0, 0]
        self.has_package = False
        self.pickup_zones = []
        self.dropoff_zones = []
        self.move_count = 0
        self.path = []
        self.completed_deliveries = 0
        self.initialize_grid()
        
    def initialize_grid(self):
        """Initialize the warehouse grid with random positions"""
        # Generate all possible positions
        all_positions = [(x, y) for x in range(self.grid_size) 
                        for y in range(self.grid_size)]
        random.shuffle(all_positions)
        
        # Assign positions
        self.position = list(all_positions[0])
        self.pickup_zones = [list(all_positions[1]), list(all_positions[2])]
        self.dropoff_zones = [list(all_positions[3]), list(all_positions[4])]
        
        self.path = [tuple(self.position)]
        self.has_package = False
        self.move_count = 0
        self.completed_deliveries = 0
        
    def move(self, direction):
        """
        Move robot in specified direction
        
        Args:
            direction: Gesture enum indicating movement direction
            
        Returns:
            bool: True if move was successful
        """
        new_pos = self.position.copy()
        
        if direction == Gesture.SWIPE_UP:
            new_pos[1] = max(0, new_pos[1] - 1)
        elif direction == Gesture.SWIPE_DOWN:
            new_pos[1] = min(self.grid_size - 1, new_pos[1] + 1)
        elif direction == Gesture.SWIPE_LEFT:
            new_pos[0] = max(0, new_pos[0] - 1)
        elif direction == Gesture.SWIPE_RIGHT:
            new_pos[0] = min(self.grid_size - 1, new_pos[0] + 1)
        else:
            return False
        
        # Check if position changed
        if new_pos != self.position:
            self.position = new_pos
            self.move_count += 1
            self.path.append(tuple(self.position))
            self._check_position()
            return True
        
        return False
    
    def _check_position(self):
        """Check if robot is at pickup or dropoff zone"""
        pos_tuple = tuple(self.position)
        
        # Check pickup zones
        if not self.has_package:
            for i, pickup in enumerate(self.pickup_zones):
                if tuple(pickup) == pos_tuple:
                    self.has_package = True
                    self.pickup_zones.pop(i)
                    print(f"\n[+] Package picked up at {pos_tuple}!")
                    return
        
        # Check dropoff zones
        if self.has_package:
            for i, dropoff in enumerate(self.dropoff_zones):
                if tuple(dropoff) == pos_tuple:
                    self.has_package = False
                    self.dropoff_zones.pop(i)
                    self.completed_deliveries += 1
                    print(f"\n[+] Package delivered at {pos_tuple}!")
                    print(f"  Deliveries completed: {self.completed_deliveries}/2")
                    return
    
    def get_status(self):
        """Get current status message"""
        if self.completed_deliveries == 2:
            return f"All deliveries complete! Total moves: {self.move_count}"
        elif self.has_package:
            return f"Carrying package - Navigate to dropoff (D)"
        elif len(self.pickup_zones) > 0:
            return f"Navigate to pickup zone (P)"
        else:
            return "Task complete!"
    
    def is_task_complete(self):
        """Check if all deliveries are complete"""
        return self.completed_deliveries == 2

class WarehouseSimulation:
    """Main simulation class with visualization"""
    
    def __init__(self):
        self.robot = WarehouseRobot()
        self.gesture_detector = GestureDetector()
        self.cell_size = 100
        self.grid_offset = 50
        
    def draw_grid(self, frame):
        """
        Draw the warehouse grid on the frame
        
        Args:
            frame: Video frame to draw on
        """
        height, width = frame.shape[:2]
        
        # Create visualization panel
        panel_width = 600
        required_height = self.grid_offset + self.robot.grid_size * self.cell_size + 200
        panel_height = max(height, required_height)
        panel = np.ones((panel_height, panel_width, 3), dtype=np.uint8) * 240
        
        if panel_height > height:
            pad_bottom = panel_height - height
            frame = cv2.copyMakeBorder(frame, 0, pad_bottom, 0, 0, cv2.BORDER_CONSTANT, value=[0,0,0])
        
        # Draw grid
        start_x = 50
        start_y = 50
        
        for y in range(self.robot.grid_size):
            for x in range(self.robot.grid_size):
                x1 = start_x + x * self.cell_size
                y1 = start_y + y * self.cell_size
                x2 = x1 + self.cell_size
                y2 = y1 + self.cell_size
                
                # Determine cell color
                pos = (x, y)
                color = (255, 255, 255)  # White
                
                # Check if in path
                if pos in self.robot.path:
                    color = (230, 230, 255)  # Light blue
                
                # Check for pickup zones
                if list(pos) in self.robot.pickup_zones:
                    color = (100, 255, 255)  # Yellow
                
                # Check for dropoff zones
                if list(pos) in self.robot.dropoff_zones:
                    color = (200, 150, 255)  # Purple
                
                # Draw cell
                cv2.rectangle(panel, (x1, y1), (x2, y2), (100, 100, 100), 2)
                cv2.rectangle(panel, (x1+2, y1+2), (x2-2, y2-2), color, -1)
                
                # Draw labels
                if list(pos) in self.robot.pickup_zones:
                    cv2.putText(panel, 'P', (x1+35, y1+60), 
                              cv2.FONT_HERSHEY_DUPLEX, 1.5, (0, 0, 0), 3)
                elif list(pos) in self.robot.dropoff_zones:
                    cv2.putText(panel, 'D', (x1+35, y1+60), 
                              cv2.FONT_HERSHEY_DUPLEX, 1.5, (0, 0, 0), 3)
                
                # Draw robot
                if [x, y] == self.robot.position:
                    robot_color = (0, 200, 0) if self.robot.has_package else (255, 100, 0)
                    cv2.circle(panel, (x1+50, y1+50), 30, robot_color, -1)
                    cv2.putText(panel, 'R', (x1+35, y1+60), 
                              cv2.FONT_HERSHEY_DUPLEX, 1.5, (255, 255, 255), 3)
        
        # Draw status information
        info_y = start_y + self.robot.grid_size * self.cell_size + 40
        
        cv2.putText(panel, f"Moves: {self.robot.move_count}", 
                   (start_x, info_y), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2)
        
        cv2.putText(panel, f"Deliveries: {self.robot.completed_deliveries}/2", 
                   (start_x, info_y + 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2)
        
        status_text = "Has Package" if self.robot.has_package else "No Package"
        cv2.putText(panel, f"Status: {status_text}", 
                   (start_x, info_y + 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2)
        
        # Draw legend
        legend_y = info_y + 100
        cv2.putText(panel, "Legend:", (start_x, legend_y), 
                   cv2.FONT_HERSHEY_DUPLEX, 0.7, (0, 0, 0), 2)
        cv2.rectangle(panel, (start_x, legend_y+10), (start_x+30, legend_y+40), 
                     (100, 255, 255), -1)
        cv2.putText(panel, "Pickup (P)", (start_x+40, legend_y+30), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 1)
        
        cv2.rectangle(panel, (start_x, legend_y+50), (start_x+30, legend_y+80), 
                     (200, 150, 255), -1)
        cv2.putText(panel, "Dropoff (D)", (start_x+40, legend_y+70), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 1)
        
        # Combine camera and panel
        combined = np.hstack([frame, panel])
        return combined
    
    def run(self):
        """Run the main simulation loop"""
        cap = cv2.VideoCapture(0)
        
        if not cap.isOpened():
            print("Error: Could not open camera")
            return
        
        print("=" * 60)
        print("GESTURE-CONTROLLED WAREHOUSE ROBOT SIMULATION")
        print("=" * 60)
        print("\nControls:")
        print("  Swipe UP/DOWN/LEFT/RIGHT - Move robot")
        print("  'r' - Reset simulation")
        print("  'q' - Quit")
        print("\nTask: Pick up packages (P) and deliver to dropoff zones (D)")
        print("=" * 60)
        print("PYTHON:", sys.executable, sys.version)
        print("MEDIAPIPE:", mp.__version__)
        
        try:
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                frame = cv2.flip(frame, 1)
                
                # Detect gesture
                gesture, processed_frame = self.gesture_detector.detect_gesture(frame)
                
                # Move robot based on gesture
                if gesture != Gesture.NONE:
                    print(f"\nGesture detected: {gesture.name}")
                    if self.robot.move(gesture):
                        print(f"Moved to position: {self.robot.position}")
                        print(f"Total moves: {self.robot.move_count}")
                        print(self.robot.get_status())
                
                # Draw visualization
                display = self.draw_grid(processed_frame)
                
                # Add instructions
                cv2.putText(display, "Make hand gestures to move robot", 
                           (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                
                cv2.imshow('Gesture-Controlled Warehouse Robot', display)
                
                # Handle keyboard input
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q'):
                    print("\nExiting program...")
                    break
                elif key == ord('r'):
                    print("\n" + "=" * 60)
                    print("RESETTING SIMULATION")
                    print("=" * 60)
                    self.robot.initialize_grid()
                
                # Check if task is complete
                if self.robot.is_task_complete():
                    print("\n" + "=" * 60)
                    print("TASK COMPLETED!")
                    print(f"Total moves: {self.robot.move_count}")
                    print("Press 'r' to restart or 'q' to quit")
                    print("=" * 60)
        
        except Exception as e:
            print(f"\nError occurred: {e}")
            print("Program will close in 5 seconds...")
            time.sleep(5)
        
        finally:
            cap.release()
            cv2.destroyAllWindows()
            self.gesture_detector.release()

def main():
    """Main entry point"""
    simulation = WarehouseSimulation()
    simulation.run()

if __name__ == "__main__":
    main()