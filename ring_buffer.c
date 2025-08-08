#include "ring_buffer.h"
#include <stdio.h>
#include <string.h>
#include <stdlib.h>

// Queue reset
void RingBuffer_Reset(Ring_Buffer_t *ringBuf)
{
    // Both head and tail pointers point to the first address of buffer
    ringBuf->head = 0;
    ringBuf->tail = 0;
    // Initialize all values to 0
    for (uint16_t i = 0; i < ringBuf->size; i++)
    {
        ringBuf->buffer[i] = 0;
    }
}

// Create queue
void RingBuffer_Init(Ring_Buffer_t *ringBuf, uint16_t capacity)
{
    // Size needs to be one larger than capacity
    ringBuf->size = capacity + 1;

    // Allocate buffer memory
    ringBuf->buffer = (uint8_t *)malloc(ringBuf->size);
    
    // Reset queue data
    RingBuffer_Reset(ringBuf);
    // printf("[RingBuffer_Init] ring buffer init pbuffer=%p\n", ringBuf->buffer);
}

// Destroy queue
void RingBuffer_Destory(Ring_Buffer_t *ringBuf)
{
	free(ringBuf->buffer);
	free(ringBuf);
}

// Get ring queue capacity
uint16_t RingBuffer_Get_Capacity(Ring_Buffer_t *ringBuf)
{
    return ringBuf->size - 1;
}

// Get the number of bytes already stored in the ring queue
uint16_t RingBuffer_Get_Used_Count(Ring_Buffer_t *ringBuf)
{
    if (ringBuf->head > ringBuf->tail)
    {
        return RingBuffer_Get_Capacity(ringBuf) - (ringBuf->head - ringBuf->tail - 1);
    }
    else
    {
        return ringBuf->tail - ringBuf->head;
    }
}

// Get remaining capacity of queue
uint16_t RingBuffer_Get_Free_Count(Ring_Buffer_t *ringBuf)
{
    return RingBuffer_Get_Capacity(ringBuf) - RingBuffer_Get_Used_Count(ringBuf);
}

// Check if ring queue is empty
uint8_t RingBuffer_IsEmpty(Ring_Buffer_t *ringBuf)
{
    return RingBuffer_Get_Free_Count(ringBuf) == RingBuffer_Get_Capacity(ringBuf);
}

// Check if ring queue is full
uint8_t RingBuffer_IsFull(Ring_Buffer_t *ringBuf)
{
    return RingBuffer_Get_Free_Count(ringBuf) == 0;
}

// Read the i-th element by index
uint8_t RingBuffer_GetValue_ByIndex(Ring_Buffer_t *ringBuf, uint16_t index)
{
    if (index >= RingBuffer_Get_Used_Count(ringBuf))
    {
        // Index is out of range
        return 0;
    }
    uint16_t rbIdx = (ringBuf->head + index + 1) % ringBuf->size;
    return ringBuf->buffer[rbIdx];
}

// Clear queue data (read out all stored data from ring buffer)
void RingBuffer_Clean_Queue(Ring_Buffer_t *ringBuf)
{
    while (RingBuffer_Get_Used_Count(ringBuf))
    {
        RingBuffer_Pop(ringBuf);
    }
}

// Pop the first element
uint8_t RingBuffer_Pop(Ring_Buffer_t *ringBuf)
{
    uint8_t temp = 0;
    if (!RingBuffer_IsEmpty(ringBuf))
    {
        ringBuf->head = (ringBuf->head + 1) % ringBuf->size;
        temp = ringBuf->buffer[ringBuf->head];
        // Clear the first element after popping
        ringBuf->buffer[ringBuf->head] = 0;
    }
    return temp;
}

// Write element to queue tail
void RingBuffer_Push(Ring_Buffer_t *ringBuf, uint8_t value)
{
    if (RingBuffer_IsFull(ringBuf))
    {
        // Queue is full, can only pop the first element first
        RingBuffer_Pop(ringBuf);
    }
    ringBuf->tail = (ringBuf->tail + 1) % ringBuf->size;
    ringBuf->buffer[ringBuf->tail] = value;

    // if (!RingBuffer_IsFull(ringBuf))
    // {
    //     ringBuf->tail = (ringBuf->tail + 1) % ringBuf->size;
    //     ringBuf->buffer[ringBuf->tail] = value;
    // }
}

///////////////////////////////////////////////////////////////////
///////////////////////////////////////////////////////////////////
///////////////////////////////////////////////////////////////////

// Read single byte
uint8_t RingBuffer_ReadByte(Ring_Buffer_t *ringBuf)
{
    return RingBuffer_Pop(ringBuf);
}

// Read byte array
void RingBuffer_ReadByteArray(Ring_Buffer_t *ringBuf, uint8_t *dest, uint16_t size)
{
    for (uint16_t idx = 0; idx < size; idx++)
    {
        dest[idx] = RingBuffer_Pop(ringBuf);
    }
}

// Write single byte
void RingBuffer_WriteByte(Ring_Buffer_t *ringBuf, uint8_t value)
{
    RingBuffer_Push(ringBuf, value);
}

// Write byte array
void RingBuffer_WriteByteArray(Ring_Buffer_t *ringBuf, uint8_t *src, uint16_t size)
{
    for (uint16_t idx = 0; idx < size; idx++)
    {
        RingBuffer_Push(ringBuf, src[idx]);
    }
}

///////////////////////////////////////////////////////////////////
///////////////////////////////////////////////////////////////////
///////////////////////////////////////////////////////////////////

// Read signed Short integer (two bytes)
int16_t RingBuffer_ReadShort(Ring_Buffer_t *ringBuf)
{
    int16_t value;
    uint8_t *p = (uint8_t *)&value;
    RingBuffer_ReadByteArray(ringBuf, p, 2);
    return value;
}

// Read unsigned Short integer (two bytes)
uint16_t RingBuffer_ReadUShort(Ring_Buffer_t *ringBuf)
{
    uint16_t value;
    uint8_t *p = (uint8_t *)&value;
    RingBuffer_ReadByteArray(ringBuf, p, 2);
    return value;
}

// Read signed Long integer (four bytes)
int32_t RingBuffer_ReadLong(Ring_Buffer_t *ringBuf)
{
    int32_t value;
    uint8_t *p = (uint8_t *)&value;
    RingBuffer_ReadByteArray(ringBuf, p, 4);
    return value;
}

// Read unsigned Long integer (four bytes)
uint32_t RingBuffer_ReadULong(Ring_Buffer_t *ringBuf)
{
    uint32_t value;
    uint8_t *p = (uint8_t *)&value;
    RingBuffer_ReadByteArray(ringBuf, p, 4);
    return value;
}

// Read float (four bytes)
float RingBuffer_ReadFloat(Ring_Buffer_t *ringBuf)
{
    float value;
    uint8_t *p = (uint8_t *)&value;
    RingBuffer_ReadByteArray(ringBuf, p, 4);
    return value;
}


// Write signed Short integer (two bytes)
void RingBuffer_WriteShort(Ring_Buffer_t *ringBuf, int16_t value)
{
    uint8_t *p = (uint8_t *)&value;
    RingBuffer_WriteByteArray(ringBuf, p, 2);
}

// Write unsigned Short integer (two bytes)
void RingBuffer_WriteUShort(Ring_Buffer_t *ringBuf, uint16_t value)
{
    uint8_t *p = (uint8_t *)&value;
    RingBuffer_WriteByteArray(ringBuf, p, 2);
}

// Write signed Long integer (four bytes)
void RingBuffer_WriteLong(Ring_Buffer_t *ringBuf, int32_t value)
{
    uint8_t *p = (uint8_t *)&value;
    RingBuffer_WriteByteArray(ringBuf, p, 4);
}

// Write unsigned Long integer (four bytes)
void RingBuffer_WriteULong(Ring_Buffer_t *ringBuf, uint32_t value)
{
    uint8_t *p = (uint8_t *)&value;
    RingBuffer_WriteByteArray(ringBuf, p, 4);
}

// Write float (four bytes)
void RingBuffer_WriteFloat(Ring_Buffer_t *ringBuf, float value)
{
    uint8_t *p = (uint8_t *)&value;
    RingBuffer_WriteByteArray(ringBuf, p, 4);
}