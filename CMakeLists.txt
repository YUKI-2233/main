idf_component_register(SRCS "main_integrated.c" "motor.c" "steer.c" "uart1.c" "protocol.c" "ring_buffer.c"
                       INCLUDE_DIRS "."
                       REQUIRES driver bt esp_common ps3 nvs_flash)