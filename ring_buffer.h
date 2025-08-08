#pragma once

#ifdef __cplusplus
extern "C" {
#endif

#include "stdbool.h"
#include "stdint.h"

// Ring queue structure
typedef struct
{  
    uint8_t *buffer; // Buffer
    uint16_t head; // Head pointer
    uint16_t tail; // Tail pointer
    uint16_t size; // Ring queue size
} Ring_Buffer_t;

// Create queue
void RingBuffer_Init(Ring_Buffer_t* ringBuf, uint16_t capacity);
// Queue reset
void RingBuffer_Reset(Ring_Buffer_t *ringBuf);
// Destroy queue
void RingBuffer_Destory(Ring_Buffer_t *ringBuf);
// Get queue capacity
uint16_t RingBuffer_Get_Capacity(Ring_Buffer_t *ringBuf);
// Get the number of bytes already stored in the ring queue
uint16_t RingBuffer_Get_Used_Count(Ring_Buffer_t *ringBuf);
// Get remaining free bytes in queue
uint16_t RingBuffer_Get_Free_Count(Ring_Buffer_t *ringBuf);
// Check if queue is empty
uint8_t RingBuffer_IsEmpty(Ring_Buffer_t *ringBuf);
// Check if queue is full
uint8_t RingBuffer_IsFull(Ring_Buffer_t *ringBuf);
// Read the i-th element by index
uint8_t RingBuffer_GetValue_ByIndex(Ring_Buffer_t *ringBuf, uint16_t index);
// Clear queue data (read out all stored data from ring buffer)
void RingBuffer_Clean_Queue(Ring_Buffer_t *ringBuf);
// Write element to queue tail (push)
void RingBuffer_Push(Ring_Buffer_t *ringBuf, uint8_t value);
// Pop the first element (pop)
uint8_t RingBuffer_Pop(Ring_Buffer_t *ringBuf);




// Read single byte
uint8_t RingBuffer_ReadByte(Ring_Buffer_t *ringBuf);
// Read byte array
void RingBuffer_ReadByteArray(Ring_Buffer_t *ringBuf, uint8_t* dest, uint16_t size);
// Read signed Short integer (two bytes)
int16_t RingBuffer_ReadShort(Ring_Buffer_t *ringBuf);
// Read unsigned Short integer (two bytes)
uint16_t RingBuffer_ReadUShort(Ring_Buffer_t *ringBuf);
// Read signed Long integer (four bytes)
int32_t RingBuffer_ReadLong(Ring_Buffer_t *ringBuf);
// Read unsigned Long integer (four bytes)
uint32_t RingBuffer_ReadULong(Ring_Buffer_t *ringBuf);
// Read float (four bytes)
float RingBuffer_ReadFloat(Ring_Buffer_t *ringBuf);


// Write single byte
void RingBuffer_WriteByte(Ring_Buffer_t *ringBuf, uint8_t value);
// Write byte array
void RingBuffer_WriteByteArray(Ring_Buffer_t *ringBuf, uint8_t* src, uint16_t size);
// Write signed Short integer (two bytes)
void RingBuffer_WriteShort(Ring_Buffer_t *ringBuf, int16_t value);
// Write unsigned Short integer (two bytes)
void RingBuffer_WriteUShort(Ring_Buffer_t *ringBuf, uint16_t value);
// Write signed Long integer (four bytes)
void RingBuffer_WriteLong(Ring_Buffer_t *ringBuf, int32_t value);
// Write unsigned Long integer (four bytes)
void RingBuffer_WriteULong(Ring_Buffer_t *ringBuf, uint32_t value);
// Write float (four bytes)
void RingBuffer_WriteFloat(Ring_Buffer_t *ringBuf, float value);


#ifdef __cplusplus
}
#endif
