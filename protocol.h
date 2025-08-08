#pragma once
#ifdef __cplusplus
extern "C" {
#endif
#include "stdint.h"

#define PTO_BUF_LEN_MAX           (50)

#define PTO_HEAD                  (0x24)
#define PTO_TAIL                  (0x23)

// Function ID definitions
#define PTO_FUNC_ID        9
#define PTO_FUNC_ID_DIRECTION 10
#define PTO_FUNC_ID_PHOTO_COMPLETE 15

// External variable declarations
extern uint8_t RxBuffer[PTO_BUF_LEN_MAX];
extern uint8_t New_CMD_flag;
extern uint8_t New_CMD_length;

// Function declarations
void Pto_Data_Receive(uint8_t Rx_Temp);
void Pto_Data_Parse(uint8_t *data_buf, uint8_t num);
void Pto_Clear_CMD_Flag(void);
int Pto_Char_To_Int(char* data);


#ifdef __cplusplus
}
#endif
