#ifndef STEER_H
#define STEER_H

#include <stdint.h>
#include <stdbool.h>

// --------- Servo pin definitions ----------
#define SERVO_180_PIN 15   // 180-degree servo signal pin
#define SERVO_270_PIN 27   // 270-degree servo signal pin

// --------- Servo control parameters ----------
#define SERVO_180_MIN_PULSEWIDTH 500   // 180-degree servo minimum pulse width (0 degrees)
#define SERVO_180_MAX_PULSEWIDTH 2500  // 180-degree servo maximum pulse width (180 degrees)
#define SERVO_180_MAX_DEGREE 180        // 180-degree servo maximum angle

#define SERVO_270_MIN_PULSEWIDTH 500   // 270-degree servo minimum pulse width (0 degrees)
#define SERVO_270_MAX_PULSEWIDTH 2500  // 270-degree servo maximum pulse width (270 degrees)
#define SERVO_270_MAX_DEGREE 270        // 270-degree servo maximum angle

// --------- Servo movement parameters ----------
#define SERVO_STEP_SIZE 2.0             // Angle step size for each movement
#define SERVO_MOVE_DELAY 50             // Movement delay (ms)
#define SERVO_PROTECTION_DELAY 100      // Protection delay (ms)

// --------- Servo control function declarations ----------
void servo_init();
void set_servo_180_angle(float angle);
void set_servo_270_angle(float angle);

// --------- Servo movement function declarations ----------
void servo_move_180_clockwise();
void servo_move_180_counterclockwise();
void servo_move_270_clockwise();
void servo_move_270_counterclockwise();

// --------- Servo direction control function declarations ----------
void control_servo_by_direction(int direction_code);

#endif // STEER_H 