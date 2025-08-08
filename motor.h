#ifndef MOTOR_H
#define MOTOR_H

#include <stdint.h>
#include <stdbool.h>

// --------- L298N motor pin definitions ----------
#define L1_IN1 5
#define L1_IN2 18
#define L2_IN1 22
#define L2_IN2 23
#define L3_IN1 2
#define L3_IN2 4
#define R1_IN1 19
#define R1_IN2 21
#define R2_IN1 32
#define R2_IN2 33
#define R3_IN1 25
#define R3_IN2 26

// --------- Photo completion motor pin definitions ----------
#define PHOTO_MOTOR_IN1 13
#define PHOTO_MOTOR_IN2 14

// --------- Motor control function declarations ----------
void set_motor(int in1, int in2, int state);
void set_all_motors(int l_state, int r_state);
void set_left_right_motors(int l_state, int r_state);
void motors_gpio_init(void);
void stop_all_motors(void);
bool is_motor_running(void);

// --------- Photo completion motor control function declarations ----------
void photo_motor_sequence_nonblocking(void);
void check_photo_motor_status(void);

#endif // MOTOR_H 