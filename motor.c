#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "driver/gpio.h"
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include "esp_err.h"
#include "motor.h"

// Motor running status
static bool motor_running = false;

// --------- Motor control functions ----------
void set_motor(int in1, int in2, int state) {
    // state: 1=forward, -1=reverse, 0=stop
    if (state == 1) {
        gpio_set_level(in1, 1);
        gpio_set_level(in2, 0);
        motor_running = true;
    } else if (state == -1) {
        gpio_set_level(in1, 0);
        gpio_set_level(in2, 1);
        motor_running = true;
    } else {
        gpio_set_level(in1, 0);
        gpio_set_level(in2, 0);
        motor_running = false;
    }
}

void set_all_motors(int l_state, int r_state) {
    printf("Set all motors - Left: %d, Right: %d\n", l_state, r_state);
    
    set_motor(L1_IN1, L1_IN2, l_state);
    set_motor(L2_IN1, L2_IN2, l_state);
    set_motor(L3_IN1, L3_IN2, l_state);
    set_motor(R1_IN1, R1_IN2, r_state);
    set_motor(R2_IN1, R2_IN2, r_state);
    set_motor(R3_IN1, R3_IN2, r_state);
}

void set_left_right_motors(int l_state, int r_state) {
    printf("Set left-right motors - Left: %d, Right: %d\n", l_state, r_state);
    
    // Control left three motors
    set_motor(L1_IN1, L1_IN2, l_state);
    set_motor(L2_IN1, L2_IN2, l_state);
    set_motor(L3_IN1, L3_IN2, l_state);
    // Control right three motors
    set_motor(R1_IN1, R1_IN2, r_state);
    set_motor(R2_IN1, R2_IN2, r_state);
    set_motor(R3_IN1, R3_IN2, r_state);
}

void stop_all_motors(void) {
    printf("Stop all motors\n");
    set_all_motors(0, 0);
}

bool is_motor_running(void) {
    return motor_running;
}

// --------- GPIO initialization ----------
void motors_gpio_init(void) {
    printf("Initialize motor GPIO pins\n");
    
    gpio_config_t io_conf = {
        .mode = GPIO_MODE_OUTPUT,
        .pin_bit_mask = (1ULL<<L1_IN1)|(1ULL<<L1_IN2)|(1ULL<<L2_IN1)|(1ULL<<L2_IN2)|
                        (1ULL<<L3_IN1)|(1ULL<<L3_IN2)|(1ULL<<R1_IN1)|(1ULL<<R1_IN2)|
                        (1ULL<<R2_IN1)|(1ULL<<R2_IN2)|(1ULL<<R3_IN1)|(1ULL<<R3_IN2)|
                        (1ULL<<PHOTO_MOTOR_IN1)|(1ULL<<PHOTO_MOTOR_IN2),
        .pull_up_en = GPIO_PULLUP_DISABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type = GPIO_INTR_DISABLE
    };
    
    esp_err_t ret = gpio_config(&io_conf);
    if (ret != ESP_OK) {
        printf("GPIO configuration failed: %s\n", esp_err_to_name(ret));
        return;
    }
    
    // Set all motor pins to low level immediately after initialization to ensure motors stop
    gpio_set_level(L1_IN1, 0);
    gpio_set_level(L1_IN2, 0);
    gpio_set_level(L2_IN1, 0);
    gpio_set_level(L2_IN2, 0);
    gpio_set_level(L3_IN1, 0);
    gpio_set_level(L3_IN2, 0);
    gpio_set_level(R1_IN1, 0);
    gpio_set_level(R1_IN2, 0);
    gpio_set_level(R2_IN1, 0);
    gpio_set_level(R2_IN2, 0);
    gpio_set_level(R3_IN1, 0);
    gpio_set_level(R3_IN2, 0);
    gpio_set_level(PHOTO_MOTOR_IN1, 0);
    gpio_set_level(PHOTO_MOTOR_IN2, 0);
    
    motor_running = false;
    printf("Motor GPIO initialization completed\n");
}

// --------- Photo completion motor control functions ----------
// Non-blocking motor control variables
static bool photo_motor_running = false;
static uint32_t photo_motor_start_time = 0;
static uint8_t photo_motor_state = 0; // 0=stop, 1=forward, 2=wait, 3=reverse

// Non-blocking motor sequence start
void photo_motor_sequence_nonblocking(void) {
    if (!photo_motor_running) {
        photo_motor_running = true;
        photo_motor_start_time = xTaskGetTickCount();
        photo_motor_state = 1;
        gpio_set_level(PHOTO_MOTOR_IN1, 1);
        gpio_set_level(PHOTO_MOTOR_IN2, 0);
        printf("Start photo completion motor sequence (non-blocking)\n");
        printf("Photo completion motor: forward for 3 seconds\n");
    }
}

// Check motor status (non-blocking)
void check_photo_motor_status(void) {
    if (!photo_motor_running) return;
    
    uint32_t current_time = xTaskGetTickCount();
    uint32_t elapsed = current_time - photo_motor_start_time;
    
    switch (photo_motor_state) {
        case 1: // Forward
            if (elapsed >= pdMS_TO_TICKS(3000)) {
                photo_motor_state = 2;
                gpio_set_level(PHOTO_MOTOR_IN1, 0);
                gpio_set_level(PHOTO_MOTOR_IN2, 0);
                photo_motor_start_time = current_time;
                printf("Photo completion motor: stop for 10 seconds\n");
            }
            break;
        case 2: // Stop
            if (elapsed >= pdMS_TO_TICKS(10000)) {
                photo_motor_state = 3;
                gpio_set_level(PHOTO_MOTOR_IN1, 0);
                gpio_set_level(PHOTO_MOTOR_IN2, 1);
                photo_motor_start_time = current_time;
                printf("Photo completion motor: reverse for 3 seconds\n");
            }
            break;
        case 3: // Reverse
            if (elapsed >= pdMS_TO_TICKS(3000)) {
                photo_motor_state = 0;
                photo_motor_running = false;
                gpio_set_level(PHOTO_MOTOR_IN1, 0);
                gpio_set_level(PHOTO_MOTOR_IN2, 0);
                printf("Photo completion motor sequence ended\n");
            }
            break;
    }
} 