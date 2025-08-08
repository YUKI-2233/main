#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "driver/gpio.h"
#include <stdio.h>
#include <stdint.h>
#include <math.h>
#include "steer.h"

// --------- Global variables ----------
static float servo_180_current_angle = 0.0;  // 180-degree servo current angle
static float servo_270_current_angle = 0.0;  // 270-degree servo current angle

// --------- Servo control functions ----------
void servo_init() {
    // Configure servo GPIO pins as output
    gpio_config_t io_conf = {
        .mode = GPIO_MODE_OUTPUT,
        .pin_bit_mask = (1ULL<<SERVO_180_PIN) | (1ULL<<SERVO_270_PIN)
    };
    gpio_config(&io_conf);
    
    // Initialize pins to low level
    gpio_set_level(SERVO_180_PIN, 0);
    gpio_set_level(SERVO_270_PIN, 0);
    
    // Initialize servo angles: 180-degree servo to 90 degrees, 270-degree servo to 135 degrees
    servo_180_current_angle = 90.0;
    servo_270_current_angle = 135.0;
    
    // Set servos to initial positions
    set_servo_180_angle(servo_180_current_angle);
    set_servo_270_angle(servo_270_current_angle);
    
    printf("Servo initialization completed: 180-degree servo pin=%d(initial 90°), 270-degree servo pin=%d(initial 135°)\n", 
           SERVO_180_PIN, SERVO_270_PIN);
}

// Send servo pulse
static void send_servo_pulse(int pin, uint32_t pulse_width_us) {
    // Servo needs 20ms period, pulse width 1-2ms
    gpio_set_level(pin, 1);
    // Use microsecond delay to ensure precise pulse width
    esp_rom_delay_us(pulse_width_us);
    gpio_set_level(pin, 0);
    // Wait for period completion (20ms - pulse width)
    vTaskDelay(pdMS_TO_TICKS(20));
}

void set_servo_180_angle(float angle) {
    // Limit angle range
    if (angle < 0) angle = 0;
    if (angle > SERVO_180_MAX_DEGREE) angle = SERVO_180_MAX_DEGREE;
    
    // Calculate pulse width
    uint32_t pulse_width = SERVO_180_MIN_PULSEWIDTH + (angle / SERVO_180_MAX_DEGREE) * 
                          (SERVO_180_MAX_PULSEWIDTH - SERVO_180_MIN_PULSEWIDTH);
    
    // Send pulse
    send_servo_pulse(SERVO_180_PIN, pulse_width);
}

void set_servo_270_angle(float angle) {
    // Limit angle range
    if (angle < 0) angle = 0;
    if (angle > SERVO_270_MAX_DEGREE) angle = SERVO_270_MAX_DEGREE;
    
    // Calculate pulse width
    uint32_t pulse_width = SERVO_270_MIN_PULSEWIDTH + (angle / SERVO_270_MAX_DEGREE) * 
                          (SERVO_270_MAX_PULSEWIDTH - SERVO_270_MIN_PULSEWIDTH);
    
    // Send pulse
    send_servo_pulse(SERVO_270_PIN, pulse_width);
}

// --------- Servo movement functions ----------
void servo_move_180_clockwise() {
    if (servo_180_current_angle < SERVO_180_MAX_DEGREE) {
        servo_180_current_angle += SERVO_STEP_SIZE;
        if (servo_180_current_angle > SERVO_180_MAX_DEGREE) {
            servo_180_current_angle = SERVO_180_MAX_DEGREE;
        }
        set_servo_180_angle(servo_180_current_angle);
        printf("180-degree servo: clockwise to %.1f degrees\n", servo_180_current_angle);
    } else {
        printf("180-degree servo: already at maximum angle %.1f degrees\n", servo_180_current_angle);
    }
    // Feed the watchdog
    vTaskDelay(pdMS_TO_TICKS(1));
}

void servo_move_180_counterclockwise() {
    if (servo_180_current_angle > 0) {
        servo_180_current_angle -= SERVO_STEP_SIZE;
        if (servo_180_current_angle < 0) {
            servo_180_current_angle = 0;
        }
        set_servo_180_angle(servo_180_current_angle);
        printf("180-degree servo: counterclockwise to %.1f degrees\n", servo_180_current_angle);
    } else {
        printf("180-degree servo: already at minimum angle %.1f degrees\n", servo_180_current_angle);
    }
    // Feed the watchdog
    vTaskDelay(pdMS_TO_TICKS(1));
}

void servo_move_270_clockwise() {
    if (servo_270_current_angle < SERVO_270_MAX_DEGREE) {
        servo_270_current_angle += SERVO_STEP_SIZE;
        if (servo_270_current_angle > SERVO_270_MAX_DEGREE) {
            servo_270_current_angle = SERVO_270_MAX_DEGREE;
        }
        set_servo_270_angle(servo_270_current_angle);
        printf("270-degree servo: clockwise to %.1f degrees\n", servo_270_current_angle);
    } else {
        printf("270-degree servo: already at maximum angle %.1f degrees\n", servo_270_current_angle);
    }
    // Feed the watchdog
    vTaskDelay(pdMS_TO_TICKS(1));
}

void servo_move_270_counterclockwise() {
    if (servo_270_current_angle > 0) {
        servo_270_current_angle -= SERVO_STEP_SIZE;
        if (servo_270_current_angle < 0) {
            servo_270_current_angle = 0;
        }
        set_servo_270_angle(servo_270_current_angle);
        // Only keep key debug information
        printf("270-degree servo: counterclockwise to %.1f degrees\n", servo_270_current_angle);
    } else {
        // Only print once when reaching minimum angle
        printf("270-degree servo: already at minimum angle %.1f degrees\n", servo_270_current_angle);
    }
    // Feed the watchdog
    vTaskDelay(pdMS_TO_TICKS(1));
}

 