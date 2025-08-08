from libs.PipeLine import PipeLine, ScopedTiming
from media.media import *
import time
import gc
import sys
import _thread
from machine import UART
import network
import multimedia as mm
import uctypes
import os
from media.vencoder import *
from media.sensor import *
from media.display import *

from person_gesture_cls import PersonKeyPointApp as PoseDetectionApp
from person_detection import run_person_detection
from http_server import Connect_WIFI, generate_html_content, serve_image

# Serial port configuration
UART_PORT = 1
UART_BAUDRATE = 115200
uart = UART(UART_PORT, UART_BAUDRATE)

# RTSP Server class
class RtspServer:
    def __init__(self, session_name="video", port=8554, video_type=mm.multi_media_type.media_h264,
                 enable_audio=False, sensor=None, initMediaManager=False):
        self.session_name = session_name  # Session name
        self.video_type = video_type      # Video type: H.264/H.265
        self.enable_audio = enable_audio  # Whether to enable audio
        self.port = port                  # RTSP port number
        self.rtspserver = mm.rtsp_server()  # Instantiate RTSP server
        self.venc_chn = VENC_CHN_ID_0     # VENC channel
        self.start_stream = False         # Whether to start the streaming thread
        self.runthread_over = False       # Whether the streaming thread has finished
        self.sensor = sensor              # Sensor object
        self.initMediaManager = initMediaManager  # Whether to initialize media manager

    # Start the RTSP server
    def start(self):
        # Initialize stream
        self._init_stream()
        self.rtspserver.rtspserver_init(self.port)  # Initialize RTSP server with specified port
        # Create session
        self.rtspserver.rtspserver_createsession(self.session_name, self.video_type, self.enable_audio)
        # Start RTSP server
        self.rtspserver.rtspserver_start()
        self._start_stream()  # Start streaming

        # Start streaming thread
        self.start_stream = True
        _thread.start_new_thread(self._do_rtsp_stream, ())  # Create a new thread to run the streaming function

    # Stop the RTSP server
    def stop(self):
        if self.start_stream == False:  # If streaming hasn't started, return directly
            return
        # Wait for the streaming thread to exit
        self.start_stream = False
        while not self.runthread_over:  # Loop until the thread ends
            time.sleep(0.1)                 # Check every 0.1 seconds
        self.runthread_over = False    # Reset thread completion flag

        # Stop streaming
        self._stop_stream()
        self.rtspserver.rtspserver_stop()  # Stop RTSP server
        self.rtspserver.rtspserver_deinit()  # Deinitialize RTSP server

    # Get the RTSP URL
    def get_rtsp_url(self):
        return self.rtspserver.rtspserver_getrtspurl(self.session_name)  # Return RTSP URL

    # Initialize the stream
    def _init_stream(self):
        width = 512   # Current width
        height = 288  # Current height

        width = ALIGN_UP(width, 16)  # Align width to a multiple of 16
        # Initialize sensor
        self.sensor = Sensor()       # Create sensor object
        self.sensor.reset()          # Reset sensor
        self.sensor.set_framesize(width=width, height=height, alignment=12)  # Set frame size
        self.sensor.set_pixformat(Sensor.YUV420SP)  # Set pixel format to YUV420SP

        # Instantiate video encoder
        self.encoder = Encoder()     # Create encoder object
        self.encoder.SetOutBufs(self.venc_chn, 8, width, height)  # Set output buffers

        self.link = None  # Initialize link as None
        MediaManager.init()  # Call the media manager's initialization function
        # Create encoder
        chnAttr = ChnAttrStr(self.encoder.PAYLOAD_TYPE_H264, self.encoder.H264_PROFILE_MAIN, width, height, bit_rate=100, dst_frame_rate=5, src_frame_rate=5)

        # Set encoder attributes: H.264 type, main profile, width, height
        self.encoder.Create(self.venc_chn, chnAttr)  # Create encoder channel

    # Start the stream
    def _start_stream(self):
        # Start encoding
        self.encoder.Start(self.venc_chn)  # Start encoder channel
        # Start camera
        self.sensor.run()

    # Stop the stream
    def _stop_stream(self):
        # Stop camera
        self.sensor.stop()
        # Unbind camera and VENC
        del self.link       # Delete link object
        # Stop encoding
        self.encoder.Stop(self.venc_chn)     # Stop encoder channel
        self.encoder.Destroy(self.venc_chn)  # Destroy encoder channel
        # Clear buffer
        MediaManager.deinit()

    # RTSP streaming thread
    def _do_rtsp_stream(self):
        try:
            streamData = StreamData()  # Create stream data object
            frame_info = k_video_frame_info()  # Create video frame info object

            while self.start_stream:  # Loop while streaming flag is True
                # Capture a frame
                rtsp_show_img = self.sensor.snapshot()  # Get one frame from sensor

                if rtsp_show_img == -1:  # If capture fails, skip this iteration
                    continue
                frame_info.v_frame.width = rtsp_show_img.width()    # Set frame width
                frame_info.v_frame.height = rtsp_show_img.height()  # Set frame height
                frame_info.v_frame.pixel_format = Sensor.YUV420SP   # Set pixel format
                frame_info.pool_id = rtsp_show_img.poolid()      # Set buffer pool ID
                frame_info.v_frame.phys_addr[0] = rtsp_show_img.phyaddr()  # Set physical address of the first plane

                # Set the physical address of the second plane based on image size
                if rtsp_show_img.width() == 800 and rtsp_show_img.height() == 480:
                    frame_info.v_frame.phys_addr[1] = frame_info.v_frame.phys_addr[0] + \
                        frame_info.v_frame.width * frame_info.v_frame.height + 1024
                elif rtsp_show_img.width() == 1920 and rtsp_show_img.height() == 1080:
                    frame_info.v_frame.phys_addr[1] = frame_info.v_frame.phys_addr[0] + \
                        frame_info.v_frame.width * frame_info.v_frame.height + 3072
                elif rtsp_show_img.width() == 640 and rtsp_show_img.height() == 360:
                    frame_info.v_frame.phys_addr[1] = frame_info.v_frame.phys_addr[0] + \
                        frame_info.v_frame.width * frame_info.v_frame.height + 3072
                else:
                    frame_info.v_frame.phys_addr[1] = frame_info.v_frame.phys_addr[0] + \
                        frame_info.v_frame.width * frame_info.v_frame.height

                # Send the frame to the encoder
                self.encoder.SendFrame(self.venc_chn, frame_info)
                self.encoder.GetStream(self.venc_chn, streamData)  # Get a frame of stream data

                # Send encoded data to the RTSP server
                for pack_idx in range(0, streamData.pack_cnt):  # Iterate over data packets
                    stream_data = bytes(uctypes.bytearray_at(streamData.data[pack_idx], streamData.data_size[pack_idx]))
                    # Convert data to byte stream
                    self.rtspserver.rtspserver_sendvideodata(self.session_name, stream_data,
                                                             streamData.data_size[pack_idx], 1000)
                    # Send video data to RTSP server

                self.encoder.ReleaseStream(self.venc_chn, streamData)  # Release a frame of stream data

                gc.collect()         # Garbage collection to free memory
                time.sleep_us(10)
                os.exitpoint()       # Check exit point

        except BaseException as e:
            print(f"Exception {e}")  # Catch and print exceptions
        finally:
            self.runthread_over = True  # Set thread completion flag
            # Stop RTSP server
            self.stop()

        self.runthread_over = True  # Ensure thread completion flag is True

def start_http_server():
    """Start HTTP server"""
    print("Starting HTTP server...")
    
    # Connect to WiFi and get IP
    ip = Connect_WIFI("Magic6 Pro", "qwertyuiop")
    
    # Create socket object
    import socket
    s = socket.socket()
    # Get address info
    ai = socket.getaddrinfo("0.0.0.0", 8081)
    addr = ai[0][-1]
    # Set socket options
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    # Bind address
    s.bind(addr)
    # Start listening
    s.listen(5)
    print("HTTP server started, browser access: http://%s:8081/" % (ip))
    
    return s, ip

def http_server_thread(server_socket):
    """HTTP server thread function"""
    import socket
    import os
    
    while True:
        try:
            # Accept client connection
            res = server_socket.accept()
            client_sock = res[0]
            client_addr = res[1]
            print("HTTP client connected:", client_addr)
            
            # Set non-blocking mode
            client_sock.setblocking(False)
            client_stream = client_sock
            
            # Read HTTP request header
            request_data = b""
            while True:
                h = client_stream.read()
                if h is None or h==b'':
                    continue
                request_data += h
                if h.endswith(b'\r\n\r\n'):
                    break
                os.exitpoint()
            
            # Parse request path
            try:
                request_lines = request_data.decode('utf-8').split('\r\n')
                first_line = request_lines[0]
                if first_line.startswith('GET '):
                    path = first_line.split(' ')[1]
                    print("HTTP request path:", path)
                    
                    # Check if it's an image request
                    if path.startswith('/data/snapshot/expo/') and (path.endswith('.jpg') or path.endswith('.jpeg') or path.endswith('.png') or path.endswith('.jpg?v=1') or path.endswith('.jpeg?v=1') or path.endswith('.png?v=1')):
                        # Handle image request
                        clean_path = path.split('?')[0]
                        serve_image(client_stream, clean_path)
                    else:
                        # Send HTML page
                        client_stream.write(generate_html_content())
                else:
                    # Send HTML page
                    client_stream.write(generate_html_content())
            except Exception as e:
                print("HTTP request parsing error:", e)
                client_stream.write(generate_html_content())
            
            # Close client connection
            client_stream.close()
            
        except Exception as e:
            print("HTTP server error:", e)
            continue

def parse_uart_command(data):
    """
    Parse UART command
    Format: $length,functionID,data#
    Example: $8,20,1,0,0,0,0# represents photo command with function ID=20
    """
    try:
        # Check start and end markers
        if not data.startswith('$') or not data.endswith('#'):
            return None, None
        
        # Remove start and end markers
        content = data[1:-1]
        
        # Split by comma
        parts = content.split(',')
        if len(parts) < 2:
            return None, None
        
        # Parse length and function ID
        try:
            length = int(parts[0])
            func_id = int(parts[1])
        except ValueError:
            return None, None
        
        # Validate length
        if length != len(data):
            print(f"Length mismatch: Expected {length}, actual {len(data)}")
            return None, None
        
        return func_id, parts[2:] if len(parts) > 2 else []
        
    except Exception as e:
        print(f"Error parsing UART command: {e}")
        return None, None

def wait_for_esp32_command():
    """
    Wait for ESP32 UART command
    Returns: True if photo command received, False for other cases
    """
    print("Waiting for ESP32 UART command...")
    print("Serial port status check: any() =", uart.any())
    
    buffer = ""
    timeout_counter = 0
    
    while True:
        try:
            # Check if serial port has data
            available = uart.any()
            if available > 0:
                print(f"Serial port has data: {available} bytes")
                # Read all available data
                data = uart.read()
                if data:
                    # Process each character individually
                    for byte in data:
                        char_str = chr(byte)
                        buffer += char_str
                        print(f"Received character: '{char_str}' (ASCII: {byte})")
                    
                    # Check if complete data packet received
                    if buffer.endswith('#'):
                        print(f"Received complete data packet: '{buffer}' (length: {len(buffer)})")
                        
                        # Parse command
                        func_id, params = parse_uart_command(buffer)
                        print(f"Parsing result: func_id={func_id}, params={params}")
                        
                        if func_id == 20:  # Photo command
                            print("Received ESP32 photo command, starting person detection")
                            return True
                        elif func_id == 30:  # RTSP mode command
                            print("Received ESP32 RTSP mode command, starting RTSP server")
                            return "RTSP_MODE"
                        else:
                            print(f"Received unknown function ID: {func_id}")
                        
                        # Clear buffer
                        buffer = ""
                        timeout_counter = 0
                    elif len(buffer) > 50:  # Prevent buffer overflow
                        print("Buffer overflow, clearing buffer")
                        buffer = ""
                        timeout_counter = 0
                else:
                    timeout_counter += 1
            else:
                timeout_counter += 1
            
            # Periodically print waiting status
            if timeout_counter % 1000 == 0 and timeout_counter > 0:
                print(f"Waiting for ESP32 command... (count: {timeout_counter})")
            
            # Brief delay to prevent watchdog timeout
            time.sleep(0.001)  # Reduce delay to improve responsiveness
            
        except Exception as e:
            print(f"Serial port read error: {e}")
            time.sleep(0.1)

def run_ai_detection_program():
    """
    Run AI detection program (core logic of original main function)
    """
    print("Starting AI detection program")

    import gc
    gc.collect()  # Clean memory
    
    # Display mode settings
    display_mode = "lcd"
    rgb888p_size = [640, 360]  # RGB image size
    
    if display_mode == "hdmi":
        display_size = [640, 360]  # HDMI display size
    else:
        display_size = [640, 480]  # LCD display size

    # Initialize PipeLine
    pl = PipeLine(rgb888p_size=rgb888p_size, display_size=display_size, display_mode=display_mode)
    pl.create()
    
    pose_detector = None
    
    try:
        # Phase 1: Pose Detection
        print("=== Phase 1: Pose Detection ===")
        
        # Pose detection model parameters
        pose_kmodel_path = "/sdcard/kmodel/yolov8n-pose.kmodel"
        confidence_threshold = 0.2
        nms_threshold = 0.5

        # Initialize pose detection application
        pose_detector = PoseDetectionApp(
            pose_kmodel_path,
            model_input_size=[320, 320],
            confidence_threshold=confidence_threshold,
            nms_threshold=nms_threshold,
            rgb888p_size=rgb888p_size,
            display_size=display_size,
            debug_mode=0
        )
        
        pose_detector.config_preprocess()
        
        # Run pose detection until target pose is detected
        pose_detected = pose_detector.run_pose_detection(pl)
        
        if pose_detected:
            print("Target pose detected! Switching to person detection mode")
            
            # Release pose detection resources
            if pose_detector:
                pose_detector.deinit()
                pose_detector = None
            
            # Phase 2: Person Detection and Photo Capture
            print("=== Phase 2: Person Detection and Photo Capture ===")
            
            # Run person detection and photo capture
            run_person_detection(pl, uart)
            
            print("Photo captured, starting resource cleanup")
        else:
            print("Target pose not detected, program ending")
            
    except Exception as e:
        print(f"Program execution error: {e}")
    finally:
        # Clean up pose detector resources
        try:
            if pose_detector:
                pose_detector.deinit()
                print("Pose detector deinitialized successfully")
        except Exception as e:
            print(f"pose detector deinit error: {e}")
        
        # Destroy PipeLine
        try:
            pl.destroy()
            print("PipeLine destroyed successfully")
        except Exception as e:
            print(f"pipeline destroy error: {e}")
        
        # Final garbage collection
        gc.collect()
        
        print("All AI resources released")

def main():
    """
    Main program: Wait for ESP32 UART command after power on, start AI detection after receiving photo command
    """
    print("=== K230 System Starting ===")
    print("Serial port configuration: UART%d, %d baud rate" % (UART_PORT, UART_BAUDRATE))
    
    try:
        # Wait for ESP32 command
        print("Starting to wait for ESP32 command...")
        command_result = wait_for_esp32_command()
        
        if command_result == True:
            print("=== Starting AI Detection Program ===")
            
            # Run AI detection program
            run_ai_detection_program()
            
            print("AI detection program completed")
            
            # After AI detection completes, start HTTP server as program endpoint
            print("=== Starting HTTP server (after AI detection) ===")
            
            # HTTP server startup retry mechanism (maximum 10 attempts)
            max_retries = 10
            retry_count = 0
            
            while retry_count < max_retries:
                try:
                    print(f"Attempting to start HTTP server (attempt {retry_count + 1})...")
                    # Start HTTP server
                    server_socket, server_ip = start_http_server()
                    
                    # Run HTTP server in new thread
                    _thread.start_new_thread(http_server_thread, (server_socket,))
                    
                    print("HTTP server started, browser access: http://%s:8081/" % (server_ip))
                    
                    # Keep main thread running
                    while True:
                        time.sleep(1)
                        
                except Exception as e:
                    retry_count += 1
                    print(f"HTTP server startup failed (attempt {retry_count}): {e}")
                    
                    if retry_count < max_retries:
                        print(f"Waiting 1 second before retry... ({max_retries - retry_count} attempts remaining)")
                        time.sleep(1)
                    else:
                        print("HTTP server startup failed, reached maximum retry attempts(10), exiting program")
                        return
                
        elif command_result == "RTSP_MODE":
            print("=== Starting RTSP Server ===")
            
            # Connect to WiFi
            print("[WIFI] Connecting to network ...")
            isConnected = Connect_WIFI("Magic6 Pro", "qwertyuiop")
            if isConnected:
                print("[WIFI] Network connection successful")
            else:
                print("[WIFI] Network connection failed!")
                return
            
            # Start RTSP server
            print("[RTSP] Starting ...")
            time.sleep(1)
            
            # Create RTSP server object
            rtspserver = RtspServer()
            # Start RTSP server
            rtspserver.start()
            # Print RTSP address
            rtsp_address = rtspserver.get_rtsp_url()
            print("[RTSP] Started successfully, address:", rtsp_address)
            
            # Streaming continues running - keep main thread running, let RTSP server work in background
            print("[RTSP] Streaming started, press Ctrl+C to stop")
            try:
                while True:
                    time.sleep_ms(10)  # Loop every 10 milliseconds to keep main thread active
            except KeyboardInterrupt:
                print("[RTSP] Received interrupt signal, stopping server...")
            finally:
                # Stop RTSP server
                rtspserver.stop()
                print("RTSP server stopped")
        else:
            print("No valid command received")
            
    except KeyboardInterrupt:
        print("Program interrupted by user")
    except Exception as e:
        print(f"Main program execution error: {e}")

if __name__ == "__main__":
    main() 