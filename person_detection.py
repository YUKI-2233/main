import network  # Network module for handling WiFi connections
import os      # Operating system interface module
import time    # Time module for delay operations
import _thread # Thread module for multithreading operations
import gc      # Garbage collection module for memory management
import sys     # System module for system-related operations
import random  # Random number module
import ujson   # JSON processing module
import utime   # Microsecond-level time module
import ulab.numpy as np  # Numerical computation library
import nncase_runtime as nn  # Neural network runtime library
import aidemo  # AI demo module
import image   # Image processing module
import multimedia as mm  # Multimedia module
from time import sleep  # Import sleep function from time module
from media.vencoder import *  # Import video encoder-related functions from media module
from media.sensor import *    # Import sensor-related functions from media module
from media.media import *     # Import media management functions from media module
from media.display import *   # Import display-related functions from media module
from libs.PipeLine import PipeLine, ScopedTiming  # Import PipeLine and ScopedTiming classes from libs
from libs.AIBase import AIBase  # Import AIBase class from libs
from libs.AI2D import Ai2d      # Import Ai2d class from libs

# Global variables
current_index = 0
photo_countdown = 0
is_waiting_for_photo = False
photo_timer_start = 0

def get_next_available_index():
    global current_index
    current_index += 1
    return current_index

def parse_protocol(data):
    try:
        if data.startswith('$') and data.endswith('#'):
            parts = data[1:-1].split(',')
            if len(parts) >= 2:
                cmd = int(parts[1])
                return cmd
    except Exception as e:
        print("Protocol parsing failed:", e)
    return None

def ensure_dir(directory):
    if not directory or directory == '/':
        return
    directory = directory.rstrip('/')
    try:
        os.stat(directory)
        return
    except OSError:
        if '/' in directory:
            parent = directory[:directory.rindex('/')]
            if parent and parent != directory:
                ensure_dir(parent)
        try:
            os.mkdir(directory)
        except OSError:
            try:
                os.stat(directory)
            except:
                print(f'Error creating directory: {directory}')

# Color palette
color_four = [(255, 220, 20, 60), (255, 119, 11, 32), (255, 0, 0, 142), (255, 0, 0, 230),
        (255, 106, 0, 228), (255, 0, 60, 100), (255, 0, 80, 100), (255, 0, 0, 70),
        (255, 0, 0, 192), (255, 250, 170, 30), (255, 100, 170, 30), (255, 220, 220, 0),
        (255, 175, 116, 175), (255, 250, 0, 30), (255, 165, 42, 42), (255, 255, 77, 255),
        (255, 0, 226, 252), (255, 182, 182, 255), (255, 0, 82, 0), (255, 120, 166, 157),
        (255, 110, 76, 0), (255, 174, 57, 255), (255, 199, 100, 0), (255, 72, 0, 118),
        (255, 255, 179, 240), (255, 0, 125, 92), (255, 209, 0, 151), (255, 188, 208, 182),
        (255, 0, 220, 176), (255, 255, 99, 164), (255, 92, 0, 73), (255, 133, 129, 255),
        (255, 78, 180, 255), (255, 0, 228, 0), (255, 174, 255, 243), (255, 45, 89, 255),
        (255, 134, 134, 103), (255, 145, 148, 174), (255, 255, 208, 186),
        (255, 197, 226, 255), (255, 171, 134, 1), (255, 109, 63, 54), (255, 207, 138, 255),
        (255, 151, 0, 95), (255, 9, 80, 61), (255, 84, 105, 51), (255, 74, 65, 105),
        (255, 166, 196, 102), (255, 208, 195, 210), (255, 255, 109, 65), (255, 0, 143, 149),
        (255, 179, 0, 194), (255, 209, 99, 106), (255, 5, 121, 0), (255, 227, 255, 205),
        (255, 147, 186, 208), (255, 153, 69, 1), (255, 3, 95, 161), (255, 163, 255, 0),
        (255, 119, 0, 170), (255, 0, 182, 199), (255, 0, 165, 120), (255, 183, 130, 88),
        (255, 95, 32, 0), (255, 130, 114, 135), (255, 110, 129, 133), (255, 166, 74, 118),
        (255, 219, 142, 185), (255, 79, 210, 114), (255, 178, 90, 62), (255, 65, 70, 15),
        (255, 127, 167, 115), (255, 59, 105, 106), (255, 142, 108, 45), (255, 196, 172, 0),
        (255, 95, 54, 80), (255, 128, 76, 255), (255, 201, 57, 1), (255, 246, 0, 122),
        (255, 191, 162, 208)]

display_mode="lcd"
if display_mode=="lcd":
    DISPLAY_WIDTH = ALIGN_UP(640, 16)
    DISPLAY_HEIGHT = 480
else:
    DISPLAY_WIDTH = ALIGN_UP(1920, 16)
    DISPLAY_HEIGHT = 1080

OUT_RGB888P_WIDTH = ALIGN_UP(1080, 16)
OUT_RGB888P_HEIGH = 720


debug_mode=1

class ScopedTiming:
    def __init__(self, info="", enable_profile=True):
        self.info = info
        self.enable_profile = enable_profile

    def __enter__(self):
        if self.enable_profile:
            self.start_time = time.time_ns()
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        if self.enable_profile:
            elapsed_time = time.time_ns() - self.start_time
            print(f"{self.info} took {elapsed_time / 1000000:.2f} ms")

def read_deploy_config(config_path):
    with open(config_path, 'r') as json_file:
        try:
            config = ujson.load(json_file)
        except ValueError as e:
            print("JSON parsing error:", e)
    return config

# Function to determine if person is in center area
def is_person_in_center(x1, y1, w, h, display_size):
    """
    Determine if person is in the 3/5 area of the screen (slightly below center)
    x1, y1: Detection box top-left corner
    w, h: Detection box width and height
    display_size: [width, height]
    """
    person_center_x = x1 + w / 2
    person_center_y = y1 + h / 2
    screen_center_x = display_size[0] / 2
    # Target area Y coordinate: 3/5 of screen height (slightly below center)
    target_y = display_size[1] * 0.6
    center_area_width = display_size[0] * 0.1
    center_area_height = display_size[1] * 0.1
    in_center_x = abs(person_center_x - screen_center_x) < center_area_width / 2
    in_center_y = abs(person_center_y - target_y) < center_area_height / 2
    return in_center_x and in_center_y

# Function to determine person's center direction
def get_person_direction(x1, y1, w, h, display_size):
    """
    Determine person's center direction relative to the 3/5 area
    x1, y1: Detection box top-left corner
    w, h: Detection box width and height
    display_size: [width, height]
    Returns: Direction string ("CENTER", "LEFT", "RIGHT", "UP", "DOWN", "UP_LEFT", "UP_RIGHT", "DOWN_LEFT", "DOWN_RIGHT")
    """
    person_center_x = x1 + w / 2
    person_center_y = y1 + h / 2
    screen_center_x = display_size[0] / 2
    # Target area Y coordinate: 3/5 of screen height (slightly below center)
    target_y = display_size[1] * 0.6
    center_area_width = display_size[0] * 0.1
    center_area_height = display_size[1] * 0.1
    
    # Check if in target area
    in_center_x = abs(person_center_x - screen_center_x) < center_area_width / 2
    in_center_y = abs(person_center_y - target_y) < center_area_height / 2
    
    if in_center_x and in_center_y:
        return "CENTER"
    
    # Determine horizontal direction
    if person_center_x < screen_center_x - center_area_width / 2:
        horizontal = "LEFT"
    elif person_center_x > screen_center_x + center_area_width / 2:
        horizontal = "RIGHT"
    else:
        horizontal = "CENTER"
    
    # Determine vertical direction (relative to target area)
    if person_center_y < target_y - center_area_height / 2:
        vertical = "UP"
    elif person_center_y > target_y + center_area_height / 2:
        vertical = "DOWN"
    else:
        vertical = "CENTER"
    
    # Combine directions
    if horizontal == "CENTER" and vertical == "CENTER":
        return "CENTER"
    elif horizontal == "CENTER":
        return vertical
    elif vertical == "CENTER":
        return horizontal
    else:
        return f"{vertical}_{horizontal}"

# Function to send direction information to ESP32
def send_direction_to_esp32(direction, x1, y1, w, h, uart_obj):
    """
    Send person direction information to ESP32
    direction: Direction string
    x1, y1, w, h: Detection box coordinates and dimensions
    uart_obj: UART object
    """
    try:
        # Protocol format: $length,functionID,x,y,w,h,directionCode#
        # Direction codes: 0=CENTER, 1=LEFT, 2=RIGHT, 3=UP, 4=DOWN, 5=UP_LEFT, 6=UP_RIGHT, 7=DOWN_LEFT, 8=DOWN_RIGHT
        
        direction_code = {
            "CENTER": 0,
            "LEFT": 1,
            "RIGHT": 2,
            "UP": 3,
            "DOWN": 4,
            "UP_LEFT": 5,
            "UP_RIGHT": 6,
            "DOWN_LEFT": 7,
            "DOWN_RIGHT": 8
        }
        
        code = direction_code.get(direction, 0)
        
        # Build data packet: $length,functionID,x,y,w,h,directionCode#
        # Convert floating point numbers to integers
        x1_int = int(x1)
        y1_int = int(y1)
        w_int = int(w)
        h_int = int(h)
        
        # First build the data part (excluding length field)
        data_part = f"10,{x1_int},{y1_int},{w_int},{h_int},{code}"
        
        # Calculate total length (including $ and #)
        estimated_length = len(data_part) + 2  # Initial estimate
        length_str = str(estimated_length)
        actual_data_part = f"{length_str},{data_part}"
        actual_length = len(actual_data_part) + 2  # +2 for $ and #
        
        # If length changes, recalculate
        if actual_length != estimated_length:
            length_str = str(actual_length)
            actual_data_part = f"{length_str},{data_part}"
        
        data_str = f"${actual_data_part}#"
        
        # Send data
        uart_obj.write(data_str.encode())
        print(f"Sending direction information: {data_str}")
        
    except Exception as e:
        print(f"Failed to send direction information: {e}")

# Function to send photo completion signal to ESP32
def send_photo_complete_signal(uart_obj):
    """
    Send photo completion signal to ESP32
    uart_obj: UART object
    """
    try:
        # Protocol format: $length,functionID,dataContent#
        # Function ID=15 indicates photo completion signal
        # Data format: $17,15,1,0,0,0,0#
        
        data_str = "$17,15,1,0,0,0,0#"
        
        # Send data
        uart_obj.write(data_str.encode())
        print(f"Sending photo completion signal: {data_str}")
        
    except Exception as e:
        print(f"Failed to send photo completion signal: {e}")

# Add anti-shake variable
last_direction = None
direction_stable_count = 0
DIRECTION_STABLE_THRESHOLD = 3  # Need to be the same direction for 3 times to confirm

# Function to check if person is in center area and send direction information
def check_person_position_and_send(x1, y1, w, h, display_size, uart_obj, is_waiting_for_photo=False):
    """
    Check person position and send direction information
    Returns: (Is in center, Direction string)
    """
    global last_direction, direction_stable_count
    
    # Determine if in center
    in_center = is_person_in_center(x1, y1, w, h, display_size)
    
    # Get direction
    direction = get_person_direction(x1, y1, w, h, display_size)
    
    # Anti-shake logic: only send if direction is stable
    if direction == last_direction:
        direction_stable_count += 1
    else:
        direction_stable_count = 0
        last_direction = direction
    
    # Condition to send direction information:
    if (direction_stable_count >= DIRECTION_STABLE_THRESHOLD and not in_center) or is_waiting_for_photo:
        send_direction_to_esp32(direction, x1, y1, w, h, uart_obj)
    
    return in_center, direction

# Import PersonDetectionApp from 01.py
from libs.PipeLine import PipeLine, ScopedTiming
from libs.AIBase import AIBase
from libs.AI2D import Ai2d

# Custom person detection class (based on PersonDetectionApp from 01.py)
class PersonDetectionApp(AIBase):
    def __init__(self, kmodel_path, model_input_size, labels, anchors, confidence_threshold=0.2, nms_threshold=0.5, nms_option=False, strides=[8, 16, 32], rgb888p_size=[224, 224], display_size=[640, 360], debug_mode=0, uart_obj=None):
        super().__init__(kmodel_path, model_input_size, rgb888p_size, debug_mode)
        self.kmodel_path = kmodel_path
        self.model_input_size = model_input_size
        self.labels = labels
        self.anchors = anchors
        self.strides = strides
        self.confidence_threshold = confidence_threshold
        self.nms_threshold = nms_threshold
        self.nms_option = nms_option
        self.rgb888p_size = [ALIGN_UP(rgb888p_size[0], 16), rgb888p_size[1]]
        self.display_size = [ALIGN_UP(display_size[0], 16), display_size[1]]
        self.debug_mode = debug_mode
        self.ai2d = Ai2d(debug_mode)
        self.ai2d.set_ai2d_dtype(nn.ai2d_format.NCHW_FMT, nn.ai2d_format.NCHW_FMT, np.uint8, np.uint8)
        
        # Add photo control variables
        self.last_photo_time = 0
        self.photo_interval = 5000  # Photo interval (ms)
        self.sensor = None  # Will be set during initialization
        self.photo_countdown = -1  # Countdown after photo
        self.uart_obj = uart_obj  # UART object
        
        # Non-blocking photo control variables
        self.photo_wait_start_time = 0  # Timestamp when waiting starts
        self.is_waiting_for_photo = False  # Whether waiting for photo
        self.photo_wait_duration = 5000  # Waiting time (ms)

    def config_preprocess(self, input_image_size=None):
        with ScopedTiming("set preprocess config", self.debug_mode > 0):
            ai2d_input_size = input_image_size if input_image_size else self.rgb888p_size
            top, bottom, left, right = self.get_padding_param()
            self.ai2d.pad([0, 0, 0, 0, top, bottom, left, right], 0, [0, 0, 0])
            self.ai2d.resize(nn.interp_method.tf_bilinear, nn.interp_mode.half_pixel)
            self.ai2d.build([1, 3, ai2d_input_size[1], ai2d_input_size[0]], [1, 3, self.model_input_size[1], self.model_input_size[0]])

    def postprocess(self, results):
        with ScopedTiming("postprocess", self.debug_mode > 0):
            dets = aicube.anchorbasedet_post_process(results[0], results[1], results[2], self.model_input_size, self.rgb888p_size, self.strides, len(self.labels), self.confidence_threshold, self.nms_threshold, self.anchors, self.nms_option)
            return dets

    def draw_result(self, pl, dets):
        with ScopedTiming("display_draw", self.debug_mode > 0):
            # Clear screen before each drawing
            pl.osd_img.clear()
            
            # Draw target area (3/5 area)
            screen_center_x = self.display_size[0] / 2
            # Target area Y coordinate: 3/5 of screen height (slightly below center)
            target_y = self.display_size[1] * 0.6
            center_area_width = self.display_size[0] * 0.1
            center_area_height = self.display_size[1] * 0.1
            target_x1 = int(screen_center_x - center_area_width / 2)
            target_y1 = int(target_y - center_area_height / 2)
            target_x2 = int(screen_center_x + center_area_width / 2)
            target_y2 = int(target_y + center_area_height / 2)
            
            # Draw target area border (dashed line)
            pl.osd_img.draw_rectangle(target_x1, target_y1, target_x2 - target_x1, target_y2 - target_y1, 
                                    color=(0, 255, 255, 128), thickness=2)  # Cyan semi-transparent
            pl.osd_img.draw_string_advanced(target_x1, target_y1 - 30, 20, "TARGET AREA", 
                                          color=(0, 255, 255, 255))
            
            if dets:
                for det_box in dets:
                    # Calculate detection box coordinates and dimensions in display resolution
                    x1, y1, x2, y2 = det_box[2], det_box[3], det_box[4], det_box[5]
                    w = float(x2 - x1) * self.display_size[0] // self.rgb888p_size[0]
                    h = float(y2 - y1) * self.display_size[1] // self.rgb888p_size[1]
                    x1 = int(x1 * self.display_size[0] // self.rgb888p_size[0])
                    y1 = int(y1 * self.display_size[1] // self.rgb888p_size[1])
                    x2 = int(x2 * self.display_size[0] // self.rgb888p_size[0])
                    y2 = int(y2 * self.display_size[1] // self.rgb888p_size[1])

                    # Filter out small detection boxes
                    if (h < (0.1 * self.display_size[0])):
                        continue
                    if (w < (0.25 * self.display_size[0]) and ((x1 < (0.03 * self.display_size[0])) or (x2 > (0.97 * self.display_size[0])))):
                        continue
                    if (w < (0.15 * self.display_size[0]) and ((x1 < (0.01 * self.display_size[0])) or (x2 > (0.99 * self.display_size[0])))):
                        continue

                    # Draw detection box and label on canvas
                    pl.osd_img.draw_rectangle(x1, y1, int(w), int(h), color=(255, 0, 255, 0), thickness=2)
                    pl.osd_img.draw_string_advanced(x1, y1 - 50, 32, " " + self.labels[det_box[0]] + " " + str(round(det_box[1], 2)), color=(255, 0, 255, 0))
                    
                    # Check person position and send direction information
                    in_center, direction = check_person_position_and_send(x1, y1, w, h, self.display_size, self.uart_obj, self.is_waiting_for_photo)
                    
                    # Draw different markers based on direction
                    if in_center:
                        # Mark central area on detection box
                        pl.osd_img.draw_rectangle(x1, y1, int(w), int(h), color=(0, 255, 0, 255), thickness=3)
                        pl.osd_img.draw_string_advanced(x1, y1 - 80, 25, "CENTER", color=(0, 255, 0, 255))
                        
                        # Non-blocking photo waiting logic
                        current_time = time.ticks_ms()
                        
                        # If not already waiting and enough time since last photo
                        if not self.is_waiting_for_photo and current_time - self.last_photo_time >= self.photo_interval:
                            # Start waiting
                            self.is_waiting_for_photo = True
                            self.photo_wait_start_time = current_time
                            print("Person in center, starting to wait for 5 seconds...")
                        
                        # If waiting, check if waiting is complete
                        elif self.is_waiting_for_photo:
                            elapsed_time = current_time - self.photo_wait_start_time
                            remaining_time = self.photo_wait_duration - elapsed_time
                            
                            # Display countdown
                            if remaining_time > 0:
                                countdown_seconds = int(remaining_time / 1000) + 1
                                pl.osd_img.draw_string_advanced(
                                    self.display_size[0] // 2 - 100, 50, 30, 
                                    f"Photo countdown: {countdown_seconds} seconds", 
                                    color=(255, 255, 0, 255)
                                )
                            
                            # Wait complete, execute photo
                            if elapsed_time >= self.photo_wait_duration:
                                if self.save_snapshot(pl):
                                    self.last_photo_time = current_time
                                    print("Photo taken after waiting 5 seconds")
                                    # Continue running for a while before exiting
                                    self.photo_countdown = 10  # Continue running for 10 seconds
                                
                                # Reset waiting state
                                self.is_waiting_for_photo = False
                                self.photo_wait_start_time = 0
                    else:
                        # Person not in center area, but still during photo waiting period
                        if self.is_waiting_for_photo:
                            current_time = time.ticks_ms()
                            elapsed_time = current_time - self.photo_wait_start_time
                            remaining_time = self.photo_wait_duration - elapsed_time
                            
                            # Display countdown (even if person is not in center area)
                            if remaining_time > 0:
                                countdown_seconds = int(remaining_time / 1000) + 1
                                pl.osd_img.draw_string_advanced(
                                    self.display_size[0] // 2 - 100, 50, 30, 
                                    f"Photo countdown: {countdown_seconds} seconds", 
                                    color=(255, 255, 0, 255)
                                )
                            
                            # Wait complete, execute photo (even if person is not in center area)
                            if elapsed_time >= self.photo_wait_duration:
                                if self.save_snapshot(pl):
                                    self.last_photo_time = current_time
                                    print("Photo taken after waiting 5 seconds (person might have left center area)")
                                    # Continue running for a while before exiting
                                    self.photo_countdown = 10  # Continue running for 10 seconds
                                
                                # Reset waiting state
                                self.is_waiting_for_photo = False
                                self.photo_wait_start_time = 0
                        
                        # Mark direction on detection box
                        color_map = {
                            "LEFT": (255, 0, 0, 255),      # Red
                            "RIGHT": (0, 0, 255, 255),     # Blue
                            "UP": (255, 255, 0, 255),      # Yellow
                            "DOWN": (255, 0, 255, 255),    # Purple
                            "UP_LEFT": (255, 128, 0, 255), # Orange
                            "UP_RIGHT": (0, 255, 255, 255), # Cyan
                            "DOWN_LEFT": (128, 0, 255, 255), # Violet
                            "DOWN_RIGHT": (0, 255, 0, 255)  # Green
                        }
                        color = color_map.get(direction, (255, 255, 255, 255))
                        pl.osd_img.draw_rectangle(x1, y1, int(w), int(h), color=color, thickness=2)
                        pl.osd_img.draw_string_advanced(x1, y1 - 80, 25, direction, color=color)
            else:
                # No person detected, screen is already cleared
                pass
        
        # If in countdown, display countdown information
        if self.photo_countdown >= 0:
            countdown_text = f"Photo complete, exiting in {self.photo_countdown} seconds"
            pl.osd_img.draw_string_advanced(
                10, self.display_size[1] - 60, 25, countdown_text, (255, 255, 0, 255)
            )
        
        return False

    def save_snapshot(self, pl):
        """Save snapshot image"""
        global current_index
        try:
            ensure_dir(save_path)
            
            # Get next available index
            next_index = get_next_available_index()
            path = save_path + str(next_index) + ".jpg"
            print("Person in center, auto-photo taken, saved to:", path)
            
            # Use sensor to take photo (same method as detect_snap.py)
            try:
                snap_img = self.sensor.snapshot(chn=CAM_CHN_ID_1)  # Prioritize channel 1
            except Exception as e:
                print("Channel 1 photo failed, trying channel 0:", e)
                snap_img = self.sensor.snapshot(chn=CAM_CHN_ID_0)
            try:
                snap_img.save(path)
                print("Image saved successfully")
            except Exception as e:
                print("Image saving failed:", e)
                return False
            current_index = next_index + 1  # Update global index
            return True
        except Exception as e:
            print("Image saving failed:", e)
            return False

    def get_padding_param(self):
        dst_w = self.model_input_size[0]
        dst_h = self.model_input_size[1]
        input_width = self.rgb888p_size[0]
        input_high = self.rgb888p_size[1]
        ratio_w = dst_w / input_width
        ratio_h = dst_h / input_high
        if ratio_w < ratio_h:
            ratio = ratio_w
        else:
            ratio = ratio_h
        new_w = (int)(ratio * input_width)
        new_h = (int)(ratio * input_high)
        dw = (dst_w - new_w) / 2
        dh = (dst_h - new_h) / 2
        top = int(round(dh - 0.1))
        bottom = int(round(dh + 0.1))
        left = int(round(dw - 0.1))
        right = int(round(dw - 0.1))
        return top, bottom, left, right

def exce_demo(pl):
    """Execute person detection demo"""
    global person_det

    display_mode = pl.display_mode
    rgb888p_size = pl.rgb888p_size
    display_size = pl.display_size

    # Set model path and other parameters (same as 01.py)
    kmodel_path = "/sdcard/kmodel/person_detect_yolov5n.kmodel"
    confidence_threshold = 0.2
    nms_threshold = 0.6
    labels = ["person"]
    anchors = [10, 13, 16, 30, 33, 23, 30, 61, 62, 45, 59, 119, 116, 90, 156, 198, 373, 326]

    try:
        # Initialize custom person detection instance
        person_det = PersonDetectionApp(kmodel_path, model_input_size=[640, 640], labels=labels, anchors=anchors, confidence_threshold=confidence_threshold, nms_threshold=nms_threshold, nms_option=False, strides=[8, 16, 32], rgb888p_size=rgb888p_size, display_size=display_size, debug_mode=0)
        # Set sensor object
        person_det.sensor = pl.sensor
        person_det.config_preprocess()
        while True:
            with ScopedTiming("total", 1):
                # Get current frame data
                img = pl.get_frame()
                # Run inference on current frame
                res = person_det.run(img)
                # Draw results to PipeLine's osd image
                should_exit = person_det.draw_result(pl, res)
                # Display current drawing results
                pl.show_image()
                gc.collect()
                
                # If photo taken, exit program
                if should_exit:
                    print("Photo taken, exiting program")
                    break
    except Exception as e:
        print("Person detection function exited")
    finally:
        # Release all resources
        if person_det:
            person_det.deinit()
        # Release sensor resources
        if pl.sensor:
            try:
                pl.sensor.stop()
            except Exception as e:
                print(f"sensor stop error: {e}")
        # Release display resources
        Display.deinit()
        # Release media manager resources
        MediaManager.deinit()
        # Garbage collection
        gc.collect()
        # Wait for resources to be released
        time.sleep(1)
        # Release neural network memory pool
        nn.shrink_memory_pool()

def run_person_detection(pl, uart_obj=None):
    """
    Run person detection and photo capture functionality
    Args:
        pl: PipeLine instance (PipeLine instance)
        uart_obj: UART object (UART object)
    """
    print("Starting person detection and photo capture mode")
    
    display_mode = pl.display_mode
    rgb888p_size = pl.rgb888p_size
    display_size = pl.display_size

    # Set model path and other parameters
    kmodel_path = "/sdcard/kmodel/person_detect_yolov5n.kmodel"
    confidence_threshold = 0.2
    nms_threshold = 0.6
    labels = ["person"]
    anchors = [10, 13, 16, 30, 33, 23, 30, 61, 62, 45, 59, 119, 116, 90, 156, 198, 373, 326]

    person_det = None
    try:
        # Initialize custom person detection instance
        person_det = PersonDetectionApp(
            kmodel_path, 
            model_input_size=[640, 640], 
            labels=labels, 
            anchors=anchors, 
            confidence_threshold=confidence_threshold, 
            nms_threshold=nms_threshold, 
            nms_option=False, 
            strides=[8, 16, 32], 
            rgb888p_size=rgb888p_size, 
            display_size=display_size, 
            debug_mode=0,
            uart_obj=uart_obj
        )
        # Set sensor object
        person_det.sensor = pl.sensor
        person_det.config_preprocess()
        
        while True:
            with ScopedTiming("total", 1):
                # Get current frame data
                img = pl.get_frame()
                # Run inference on current frame
                res = person_det.run(img)
                # Draw results to PipeLine's osd image
                should_exit = person_det.draw_result(pl, res)
                # Display current drawing results
                pl.show_image()
                gc.collect()
                
                # Check countdown
                if person_det.photo_countdown > 0:
                    person_det.photo_countdown -= 1
                    print(f"Photo complete, exiting in {person_det.photo_countdown} seconds...")
                elif person_det.photo_countdown == 0:
                    print("Countdown finished, sending photo completion signal")
                    # Send photo completion signal to ESP32
                    if uart_obj:
                        try:
                            send_photo_complete_signal(uart_obj)
                            print("Photo completion signal sent to ESP32")
                        except Exception as e:
                            print(f"Failed to send photo completion signal: {e}")
                    
                    print("Countdown finished, exiting person detection program")
                    break
                    
    except Exception as e:
        print(f"Person detection function error: {e}")
        print(f"Person detection error: {e}")
    finally:
        print("Entering finally block...")
        # Stop sensor operation (if sensor object exists)
        if person_det and hasattr(person_det, 'sensor') and person_det.sensor:
            try:
                person_det.sensor.stop()
                print("Sensor stopped successfully")
            except Exception as e:
                print(f"sensor stop error: {e}")
        
        # Deinitialize display
        try:
            Display.deinit()
            print("Display deinitialized successfully")
        except Exception as e:
            print(f"display error: {e}")
        
        # Set exit point to allow sleep mode
        try:
            os.exitpoint(os.EXITPOINT_ENABLE_SLEEP)
        except Exception as e:
            print(f"exitpoint error: {e}")
        
        time.sleep_ms(100)
        
        # Release media buffer
        try:
            MediaManager.deinit()
            print("MediaManager deinitialized successfully")
        except Exception as e:
            print(f"media error: {e}")
        
        # Release person detection resources (before nn.shrink)
        #try:
        #    if person_det:
        #        print("Starting person detector deinit...")
        #        person_det.deinit()
        #        print("Person detector deinitialized successfully")
        #except Exception as e:
        #    print(f"person detector deinit error: {e}")
        
        # Release neural network memory pool
        #try:
        #    print("Starting nn.shrink_memory_pool...")
        #    nn.shrink_memory_pool()
        #    print("Neural network memory pool shrunk")
        #except Exception as e:
        #    print(f"nn shrink error: {e}")

        print("finally block completed")


















def main():
    print("det_infer start")
    
    # Set display mode
    display_mode = "lcd"
    rgb888p_size = [640, 360]
    display_size = [640, 480]

    # Initialize PipeLine
    pl = PipeLine(rgb888p_size=rgb888p_size, display_size=display_size, display_mode=display_mode)
    pl.create()
    
    try:
        exce_demo(pl)
    except Exception as e:
        print(f"An error occurred: {e}")
    finally:
        # Always perform cleanup

        # Stop sensor operation (if sensor object exists)
        if hasattr(pl, 'sensor') and pl.sensor:
            try:
                pl.sensor.stop()
                print("Sensor stopped successfully")
            except Exception as e:
                print(f"sensor stop error: {e}")
        
        # Deinitialize display
        try:
            Display.deinit()
            print("Display deinitialized successfully")
        except Exception as e:
            print(f"display error: {e}")
        
        # Set exit point to allow sleep mode
        try:
            os.exitpoint(os.EXITPOINT_ENABLE_SLEEP)
        except Exception as e:
            print(f"exitpoint error: {e}")
        
        # Brief delay of 100 milliseconds
        time.sleep_ms(100)
        
        # Release media buffer
        try:
            MediaManager.deinit()
            print("MediaManager deinitialized successfully")
        except Exception as e:
            print(f"media error: {e}")
        
        # Destroy PipeLine
        try:
            pl.destroy()
            print("PipeLine destroyed successfully")
        except Exception as e:
            print(f"pipeline destroy error: {e}")
        
        # Final garbage collection
        gc.collect()
        print("Program exited, all resources released")

if __name__=="__main__":
    main() 