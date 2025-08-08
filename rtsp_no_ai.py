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

# Connect to WiFi
def Connect_WIFI(ID, PASSWORD):
    sta = network.WLAN(0)  # Create WLAN object, 0 indicates station mode
    if sta.isconnected():  # Check if already connected
        sta.disconnect()   # Disconnect if already connected
        time.sleep(1)      # Wait for 1 second

    sta.connect(ID, PASSWORD)  # Connect to the specified WiFi network
    # Check if connection is successful
    while sta.ifconfig()[0] == '0.0.0.0':  # If IP address is '0.0.0.0', it means not connected
        time.sleep(1)                      # Check every second

    print(sta.ifconfig()[0])  # Print the obtained IP address
    return sta.isconnected()  # Return connection status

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
            sleep(0.1)                 # Check every 0.1 seconds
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
        # Set video resolution (commented sections are other options)
        # width = 1280
        # height = 720
        # width = 640
        # height = 360
        # width = 1920
        # height = 1080
        width = 512
        height = 288
        # width = 384
        # height = 216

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
        # Initialize media manager
        MediaManager.init()  # Call the media manager’s initialization function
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
                os.exitpoint()

        except BaseException as e:
            print(f"Exception {e}")
        finally:
            self.runthread_over = True  # Set thread completion flag
            # Stop RTSP server
            self.stop()

        self.runthread_over = True  # Ensure thread completion flag is True

if __name__ == "__main__":
    print("[WIFI] Connecting to network ...")  # Indicate network connection in progress
    # Connect to WiFi network
    isConnected = Connect_WIFI("Magic6 Pro", "qwertyuiop")  # Connect using specified ID and password
    if isConnected:
        print("[WIFI] Network connection successful")  # Connection successful message
    else:
        import sys
        print("[WIFI] Network connection failed! Please check the configuration")
        # Connection failed message
        time.sleep_ms(10)
        sys.exit()

    print("[RTSP] Starting ...")
    time.sleep(1)

    # Create RTSP server object
    rtspserver = RtspServer()
    # Start RTSP server
    rtspserver.start()
    # Print RTSP URL
    rtsp_address = rtspserver.get_rtsp_url()
    print("[RTSP] Started successfully, address:", rtsp_address)  # Started successfully and show address

    while True:
        time.sleep_ms(10)
    # Stop RTSP server
    rtspserver.stop()
    print("done")
