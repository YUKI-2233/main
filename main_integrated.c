#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "driver/gpio.h"
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>
#include "esp_err.h"
#include "esp_bt.h"
#include "esp_bt_main.h"
#include "esp_bt_device.h"
#include "motor.h"
#include "steer.h"
#include "ps3.h"
#include "nvs_flash.h"
#include "uart1.h"
#include "protocol.h"

// PS3 controller MAC address
static uint8_t ps3_mac_address[6] = {0x20, 0x00, 0x00, 0x00, 0x77, 0x74};

// System status enumeration
typedef enum {
    SYSTEM_STANDBY = 0,    // Standby mode
    SYSTEM_MANUAL = 1,     // Manual control mode
    SYSTEM_AUTO = 2        // Auto photo mode
} system_mode_t;

// Global variables
static bool ps3_connected = false;
static system_mode_t current_mode = SYSTEM_STANDBY;
static bool mode_changed = false;

// PS3 controller connection status callback function
static void ps3_connection_callback(uint8_t is_connected) {
    ps3_connected = is_connected;
    if (is_connected) {
        printf("PS3 controller connected! Entering standby mode\n");
        current_mode = SYSTEM_STANDBY;
        mode_changed = true;
        
        // Set LED to indicate connection status
        ps3_cmd_t cmd = {0};
        cmd.led1 = 1;
        ps3Cmd(cmd);
    } else {
        printf("PS3 controller disconnected\n");
        current_mode = SYSTEM_STANDBY;
        mode_changed = true;
        
        // Stop all motors
        set_all_motors(0, 0);
        
        // Turn off LED
        ps3_cmd_t cmd = {0};
        cmd.led1 = 0;
        ps3Cmd(cmd);
    }
}

// Controller event callback function
static void ps3_event_callback(ps3_t ps3, ps3_event_t event) {
    // Handle mode switching buttons - check button press events
    if (event.button_down.triangle) {
        printf("Pressed triangle button - switching to manual control mode\n");
        current_mode = SYSTEM_MANUAL;
        mode_changed = true;
        
        // Send RTSP mode command to K230
        uint8_t rtsp_cmd[] = "$17,30,1,0,0,0,0#";  // Function ID=30 indicates RTSP mode command, total length 17
        int data_len = sizeof(rtsp_cmd) - 1;
        printf("Preparing to send RTSP mode command: '%s', string length: %d, sizeof-1: %d\n", rtsp_cmd, strlen((char*)rtsp_cmd), data_len);
        
        int sent_bytes = Uart1_Send_Data(rtsp_cmd, data_len);
        printf("RTSP mode command sent to K230: %s (sent bytes: %d)\n", rtsp_cmd, sent_bytes);
        return;
    }
    
    if (event.button_down.square) {
        printf("Pressed square button - switching to auto photo mode\n");
        current_mode = SYSTEM_AUTO;
        mode_changed = true;
        
        // Send photo command to K230
        uint8_t photo_cmd[] = "$17,20,1,0,0,0,0#";  // Function ID=20 indicates photo command, total length 15
        int data_len = sizeof(photo_cmd) - 1;
        printf("Preparing to send data: '%s', string length: %d, sizeof-1: %d\n", photo_cmd, strlen((char*)photo_cmd), data_len);
        
        int sent_bytes = Uart1_Send_Data(photo_cmd, data_len);
        printf("Photo command sent to K230: %s (sent bytes: %d)\n", photo_cmd, sent_bytes);
        return;
    }
    
    // Only process joystick control in manual mode
    if (current_mode != SYSTEM_MANUAL) {
        return;
    }
    
    // Process left joystick data - control motors
    int left_x = ps3.analog.stick.lx;
    int left_y = ps3.analog.stick.ly;
    
    // Process right joystick data - control servos
    int right_x = ps3.analog.stick.rx;
    int right_y = ps3.analog.stick.ry;
    
    // Apply dead zone
    if (abs(left_x) < 5) left_x = 0;
    if (abs(left_y) < 5) left_y = 0;
    if (abs(right_x) < 5) right_x = 0;
    if (abs(right_y) < 5) right_y = 0;
    
    // ========== Left joystick controls motors ==========
    // Calculate motor speeds
    int left_speed = 0, right_speed = 0;
    
    // Forward/backward control (Y-axis)
    if (left_y > 0) {
        left_speed = 1; right_speed = 1;
    } else if (left_y < 0) {
        left_speed = -1; right_speed = -1;
    }
    
    // Turning control (X-axis)
    if (left_x < 0) {
        if (left_speed > 0) { left_speed = 1; right_speed = 0; }
        else if (left_speed < 0) { left_speed = -1; right_speed = 0; }
    } else if (left_x > 0) {
        if (right_speed > 0) { left_speed = 0; right_speed = 1; }
        else if (right_speed < 0) { left_speed = 0; right_speed = -1; }
    }
    
    // Apply motor control
    if (left_speed == 0 && right_speed == 0) {
        set_all_motors(0, 0);
    } else if (left_speed > 0 && right_speed > 0) {
        set_all_motors(1, 1);
    } else if (left_speed < 0 && right_speed < 0) {
        set_all_motors(-1, -1);
    } else if (left_speed > 0 && right_speed == 0) {
        set_left_right_motors(1, 0);
    } else if (left_speed == 0 && right_speed > 0) {
        set_left_right_motors(0, 1);
    } else if (left_speed < 0 && right_speed == 0) {
        set_left_right_motors(-1, 0);
    } else if (left_speed == 0 && right_speed < 0) {
        set_left_right_motors(0, -1);
    }
    
    // ========== Right joystick controls servos ==========
    // 270-degree servo control (right joystick X-axis) - direction reversed
    if (right_x > 0) {
        servo_move_270_counterclockwise();  // When right joystick moves right, servo counterclockwise
    } else if (right_x < 0) {
        servo_move_270_clockwise();         // When right joystick moves left, servo clockwise
    }
    
    // 180-degree servo control (right joystick Y-axis)
    if (right_y > 0) {
        servo_move_180_clockwise();
    } else if (right_y < 0) {
        servo_move_180_counterclockwise();
    }
    
    // Handle special buttons
    if (ps3.button.select) {
        printf("Pressed SELECT button - stop all motors\n");
        set_all_motors(0, 0);
    }
}

// Control servos by direction
void control_servo_by_direction(int direction_code) {
    printf("Auto mode servo control - direction code: %d\n", direction_code);
    
    switch (direction_code) {
        case 1: // LEFT - 270-degree servo clockwise movement
            printf("Direction: LEFT - 270-degree servo clockwise\n");
            servo_move_270_clockwise();
            break;
            
        case 2: // RIGHT - 270-degree servo counterclockwise movement
            printf("Direction: RIGHT - 270-degree servo counterclockwise\n");
            servo_move_270_counterclockwise();
            break;
            
        case 3: // UP - 180-degree servo clockwise movement
            printf("Direction: UP - 180-degree servo clockwise\n");
            servo_move_180_clockwise();
            break;
            
        case 4: // DOWN - 180-degree servo counterclockwise movement
            printf("Direction: DOWN - 180-degree servo counterclockwise\n");
            servo_move_180_counterclockwise();
            break;
            
        case 5: // UP_LEFT - both servos move simultaneously
            printf("Direction: UP_LEFT - both servos move simultaneously\n");
            servo_move_180_clockwise();
            servo_move_270_clockwise();
            break;
            
        case 6: // UP_RIGHT - both servos move simultaneously
            printf("Direction: UP_RIGHT - both servos move simultaneously\n");
            servo_move_180_clockwise();
            servo_move_270_counterclockwise();
            break;
            
        case 7: // DOWN_LEFT - both servos move simultaneously
            printf("Direction: DOWN_LEFT - both servos move simultaneously\n");
            servo_move_180_counterclockwise();
            servo_move_270_clockwise();
            break;
            
        case 8: // DOWN_RIGHT - both servos move simultaneously
            printf("Direction: DOWN_RIGHT - both servos move simultaneously\n");
            servo_move_180_counterclockwise();
            servo_move_270_counterclockwise();
            break;
            
        case 0: // CENTER - no movement needed
            printf("Direction: CENTER - no movement needed\n");
            break;
            
        default:
            printf("Unknown direction code: %d\n", direction_code);
            break;
    }
}

// Modified protocol parsing function with servo control integration
void Pto_Data_Parse_With_Servo_Control(uint8_t *data_buf, uint8_t num) {
    uint8_t pto_head = data_buf[0];
    uint8_t pto_tail = data_buf[num-1];
    if (!(pto_head == PTO_HEAD && pto_tail == PTO_TAIL)) {
        printf("Protocol error: pto_head=0x%02x, pto_tail=0x%02x\n", pto_head, pto_tail);
        return;
    }
    
    uint8_t data_index = 0;
    uint8_t field_start[PTO_BUF_LEN_MAX] = {0};
    int i = 0;
    int values[PTO_BUF_LEN_MAX] = {0};
    
    // Record the starting position of each field
    field_start[data_index] = 1;  // First field starts at position 1 (skip $)
    data_index++;
    
    for (i = 1; i < num-1; i++) {
        if (data_buf[i] == ',') {
            data_buf[i] = 0;  // Replace comma with string terminator
            field_start[data_index] = i + 1;  // Next field starts after comma
            data_index++;
        }
    }
    
    // Parse each field
    for (i = 0; i < data_index; i++) {
        values[i] = Pto_Char_To_Int((char*)data_buf + field_start[i]);
    }
    
    uint8_t pto_len = values[0];
    if (pto_len != num) {
        printf("Length error: pto_len=%d, data_len=%d\n", pto_len, num);
        return;
    }
    
    uint8_t pto_id = values[1];
    if (pto_id != PTO_FUNC_ID && pto_id != PTO_FUNC_ID_DIRECTION && pto_id != PTO_FUNC_ID_PHOTO_COMPLETE) {
        printf("Function ID error: %d, supported function IDs: %d, %d, %d\n", pto_id, PTO_FUNC_ID, PTO_FUNC_ID_DIRECTION, PTO_FUNC_ID_PHOTO_COMPLETE);
        return;
    }
    
    int x = values[2];
    int y = values[3];
    int w = values[4];
    int h = values[5];
    
    if (pto_id == PTO_FUNC_ID) {
        printf("Person detection: x=%d, y=%d, w=%d, h=%d\n", x, y, w, h);
    } else if (pto_id == PTO_FUNC_ID_DIRECTION && data_index >= 7) {
        int direction_code = values[6];
        const char* direction_names[] = {
            "CENTER", "LEFT", "RIGHT", "UP", "DOWN", 
            "UP_LEFT", "UP_RIGHT", "DOWN_LEFT", "DOWN_RIGHT"
        };
        const char* direction_name = (direction_code >= 0 && direction_code < 9) ? 
                                   direction_names[direction_code] : "UNKNOWN";
        printf("Person direction: %s (code:%d), x=%d, y=%d, w=%d, h=%d\n", 
               direction_name, direction_code, x, y, w, h);
        
        // Only control servos in auto mode
        if (current_mode == SYSTEM_AUTO) {
            control_servo_by_direction(direction_code);
        }
    }
    else if (pto_id == PTO_FUNC_ID_PHOTO_COMPLETE) {
        printf("Received photo completion signal, starting photo completion motor sequence\n");
        // Start photo completion motor sequence (non-blocking)
        photo_motor_sequence_nonblocking();
    }
}

// Auto mode task
static void auto_mode_task(void *pvParameters) {
    uint16_t rx_count = 0;
    uint32_t idle_counter = 0;
    
    while (1) {
        if (current_mode == SYSTEM_AUTO) {
            rx_count = Uart1_Available();
            if (rx_count > 0) {
                Pto_Data_Receive(Uart1_Read());
                idle_counter = 0;
            } else {
                idle_counter++;
            }

            if (New_CMD_flag) {
                Pto_Data_Parse_With_Servo_Control((uint8_t*)RxBuffer, New_CMD_length);
                Pto_Clear_CMD_Flag();
                idle_counter = 0;
            }
            
            // Check photo completion motor status (non-blocking)
            check_photo_motor_status();
            
            // Adjust delay based on idle status
            if (idle_counter > 50) {
                vTaskDelay(pdMS_TO_TICKS(20));
            } else {
                vTaskDelay(pdMS_TO_TICKS(5));
            }
            
            // Periodically print status information
            if (idle_counter % 1000 == 0 && idle_counter > 0) {
                printf("Auto mode: waiting for K230 data... (idle count: %lu)\n", idle_counter);
            }
        } else {
            vTaskDelay(pdMS_TO_TICKS(100));  // Lower frequency when not in auto mode
        }
    }
}

// Main task
void app_main(void) {
    // ========== NVS initialization ==========
    esp_err_t ret = nvs_flash_init();
    if (ret == ESP_ERR_NVS_NO_FREE_PAGES || ret == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        ESP_ERROR_CHECK(nvs_flash_erase());
        ret = nvs_flash_init();
    }
    ESP_ERROR_CHECK(ret);

    printf("=== Integrated Control System Starting ===\n");
    
    // Initialize motors
    motors_gpio_init();
    
    // Initialize servos
    servo_init();
    
    // Initialize UART
    Uart1_Init();
    
    // Immediately stop all motors
    set_all_motors(0, 0);
    printf("Motor initialization completed, all motors stopped\n");
    printf("Servo initialization completed\n");
    printf("UART initialization completed\n");
    
    printf("=== System Mode Description ===\n");
    printf("1. Standby mode: Default state after PS3 controller connection\n");
    printf("2. Manual control mode: Press triangle button to enter, can control motors and servos\n");
    printf("3. Auto photo mode: Press square button to enter, receive K230 data to control servos\n");
    
    printf("=== PS3 Controller Pairing ===\n");
    printf("Set MAC address: %02X:%02X:%02X:%02X:%02X:%02X\n", 
           ps3_mac_address[0], ps3_mac_address[1], ps3_mac_address[2],
           ps3_mac_address[3], ps3_mac_address[4], ps3_mac_address[5]);
    
    // Set PS3 controller to use specified MAC address
    ps3SetBluetoothMacAddress(ps3_mac_address);
    
    // Set PS3 controller connection callback
    ps3SetConnectionCallback(ps3_connection_callback);
    
    // Set event callback
    ps3SetEventCallback(ps3_event_callback);
    
    // Initialize PS3 controller
    ps3Init();
    
    printf("Control instructions:\n");
    printf("- Triangle button: Switch to manual control mode\n");
    printf("- Square button: Switch to auto photo mode\n");
    printf("- Left joystick Y-axis: Forward/backward (manual mode)\n");
    printf("- Left joystick X-axis: Left/right turn (manual mode)\n");
    printf("- Right joystick X-axis: 270-degree servo left/right control (manual mode)\n");
    printf("- Right joystick Y-axis: 180-degree servo up/down control (manual mode)\n");
    printf("- SELECT button: Emergency stop (manual mode)\n");
    
    // Create auto mode task
    xTaskCreate(auto_mode_task, "auto_mode_task", 8*1024, NULL, 3, NULL);
    
    // Wait for PS3 controller connection
    printf("Waiting for PS3 controller connection...\n");
    while (!ps3IsConnected()) {
        vTaskDelay(10 / portTICK_PERIOD_MS);
    }
    
    printf("PS3 controller connected! Entering standby mode\n");
    
    // Main loop - monitor connection status and mode changes
    int status_counter = 0;
    
    // Check if received test message from K230
    if (Uart1_Available() > 0) {
        uint8_t received_char = Uart1_Read();
        printf("Received K230 data: 0x%02x ('%c')\n", received_char, (received_char >= 32 && received_char <= 126) ? received_char : '?');
    }
    
    while (1) {
        status_counter++;
        
        // Handle mode changes
        if (mode_changed) {
            switch (current_mode) {
                case SYSTEM_STANDBY:
                    printf("=== Entering standby mode ===\n");
                    printf("Press triangle button to enter manual control mode\n");
                    printf("Press square button to enter auto photo mode\n");
                    set_all_motors(0, 0);  // Stop all motors
                    break;
                    
                case SYSTEM_MANUAL:
                    printf("=== Entering manual control mode ===\n");
                    printf("Left joystick controls motors, right joystick controls servos\n");
                    break;
                    
                case SYSTEM_AUTO:
                    printf("=== Entering auto photo mode ===\n");
                    printf("Waiting for K230 to send person detection data...\n");
                    set_all_motors(0, 0);  // Stop all motors
                    break;
            }
            mode_changed = false;
        }
        
        // Check UART data
        uint16_t available_data = Uart1_Available();
        if (available_data > 0) {
            printf("UART has data available: %d bytes\n", available_data);
            uint8_t received_char = Uart1_Read();
            printf("Received K230 data: 0x%02x ('%c')\n", received_char, (received_char >= 32 && received_char <= 126) ? received_char : '?');
        }
        
        // Check photo completion motor status (also check in main loop for responsiveness)
        check_photo_motor_status();
        
        if (ps3IsConnected()) {
            if (status_counter % 200 == 0) {
                printf("✓ PS3 controller connected - Current mode: ");
                switch (current_mode) {
                    case SYSTEM_STANDBY: printf("Standby mode\n"); break;
                    case SYSTEM_MANUAL: printf("Manual control mode\n"); break;
                    case SYSTEM_AUTO: printf("Auto photo mode\n"); break;
                }
            }
        } else {
            printf("⏳ PS3 controller disconnected, waiting for reconnection...\n");
            set_all_motors(0, 0);
        }
        
        vTaskDelay(pdMS_TO_TICKS(20));
    }
} 