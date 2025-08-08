#include "protocol.h"

#include "stdio.h"
#include "stdlib.h"
#include "string.h"

#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

#include "esp_log.h"

#include "uart1.h"

uint8_t RxBuffer[PTO_BUF_LEN_MAX];
/* Receive data index */
uint8_t RxIndex = 0;
/* Receive state machine */
uint8_t RxFlag = 0;
/* New command receive flag */
uint8_t New_CMD_flag;
/* New command data length */
uint8_t New_CMD_length;


// Clear command data and related flags
void Pto_Clear_CMD_Flag(void)
{
	for (uint8_t i = 0; i < PTO_BUF_LEN_MAX; i++)
	{
		RxBuffer[i] = 0;
	}
	New_CMD_length = 0;
	New_CMD_flag = 0;
}

// Receive data into protocol buffer
void Pto_Data_Receive(uint8_t Rx_Temp)
{
	switch (RxFlag)
	{
	case 0:
		if (Rx_Temp == PTO_HEAD)
		{
			RxBuffer[0] = PTO_HEAD;
			RxFlag = 1;
            RxIndex = 1;
		}
		break;

	case 1:
		RxBuffer[RxIndex] = Rx_Temp;
		RxIndex++;
		if (Rx_Temp == PTO_TAIL)
		{
			// Check if packet length is reasonable
			if (RxIndex >= 10 && RxIndex <= PTO_BUF_LEN_MAX) {
				New_CMD_flag = 1;
				New_CMD_length = RxIndex;
				printf("Valid packet received: length=%d\n", RxIndex);
			} else {
				printf("Invalid packet length: %d\n", RxIndex);
			}
			RxFlag = 0;
			RxIndex = 0;
		}
        else if (RxIndex >= PTO_BUF_LEN_MAX)
        {
            printf("Buffer overflow, resetting\n");
            New_CMD_flag = 0;
            New_CMD_length = 0;
			RxFlag = 0;
			RxIndex = 0;
            Pto_Clear_CMD_Flag();
        }
		break;

	default:
		break;
	}
}

// Convert string number to integer. Example: "12"->12
int Pto_Char_To_Int(char* data)
{
    return atoi(data);
}

/**
 * @Brief: Data analysis
 * @Note: 
 * @Parm: Pass in a received data frame and length
 * @Retval: 
 */
void Pto_Data_Parse(uint8_t *data_buf, uint8_t num)
{
    uint8_t pto_head = data_buf[0];
	uint8_t pto_tail = data_buf[num-1];
    if (!(pto_head == PTO_HEAD && pto_tail == PTO_TAIL))
    {
	    printf("pto error:pto_head=0x%02x , pto_tail=0x%02x\n", pto_head, pto_tail);
        return;
    }
    uint8_t data_index = 0;
    uint8_t field_start[PTO_BUF_LEN_MAX] = {0};
    int i = 0;
    int values[PTO_BUF_LEN_MAX] = {0};
    
    // Record the starting position of each field
    field_start[data_index] = 1;  // First field starts at position 1 (skip $)
    data_index++;
    
    for (i = 1; i < num-1; i++)
    {
        if (data_buf[i] == ',')
        {
            data_buf[i] = 0;  // Replace comma with string terminator
            field_start[data_index] = i + 1;  // Next field starts after comma
            data_index++;
        }
    }
    
    // Parse each field
    for (i = 0; i < data_index; i++)
    {
        values[i] = Pto_Char_To_Int((char*)data_buf + field_start[i]);
    }
    
    uint8_t pto_len = values[0];
    
    if (pto_len != num)
    {
        printf("pto_len error:%d , data_len:%d\n", pto_len, num);
        return;
    }
    uint8_t pto_id = values[1];
    
    // Check if it's a supported function ID
    if (pto_id != PTO_FUNC_ID && pto_id != PTO_FUNC_ID_DIRECTION && pto_id != PTO_FUNC_ID_PHOTO_COMPLETE)
    {
        printf("pto_id error:%d, supported func_ids:%d,%d,%d\n", pto_id, PTO_FUNC_ID, PTO_FUNC_ID_DIRECTION, PTO_FUNC_ID_PHOTO_COMPLETE);
        return;
    }
    
    int x = values[2];
    int y = values[3];
    int w = values[4];
    int h = values[5];
    
    // Process basic person detection information
    if (pto_id == PTO_FUNC_ID) {
        printf("person:x:%d, y:%d, w:%d, h:%d\n", x, y, w, h);
    }
    
    // Process person detection with direction information
    if (pto_id == PTO_FUNC_ID_DIRECTION && data_index >= 7) {
        int direction_code = values[6];
        const char* direction_names[] = {
            "CENTER", "LEFT", "RIGHT", "UP", "DOWN", 
            "UP_LEFT", "UP_RIGHT", "DOWN_LEFT", "DOWN_RIGHT"
        };
        const char* direction_name = (direction_code >= 0 && direction_code < 9) ? 
                                   direction_names[direction_code] : "UNKNOWN";
        printf("person direction: %s (code:%d), x:%d, y:%d, w:%d, h:%d\n", 
               direction_name, direction_code, x, y, w, h);
    }
    
    // Process photo completion signal
    if (pto_id == PTO_FUNC_ID_PHOTO_COMPLETE) {
        printf("Received photo completion signal, starting photo completion motor sequence\n");
    }
}
