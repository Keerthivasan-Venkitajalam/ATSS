// Just enough of the ESP32 Arduino API to type-check the sketches on a PC.
// It proves they are valid C++ against these signatures, not that they run on hardware.
#pragma once
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <string>
#define IRAM_ATTR
#define INPUT 1
#define INPUT_PULLUP 2
#define OUTPUT 3
#define LOW 0
#define HIGH 1
#define RISING 1
#define CHANGE 3
#define SERIAL_8N1 0
#define pdTRUE 1
#define pdFALSE 0
#define portMAX_DELAY 0xffffffffu
#define pdMS_TO_TICKS(x) (x)
#define portMUX_INITIALIZER_UNLOCKED {}
#define portENTER_CRITICAL(x) (void)(x)
#define portEXIT_CRITICAL(x) (void)(x)
#define portENTER_CRITICAL_ISR(x) (void)(x)
#define portEXIT_CRITICAL_ISR(x) (void)(x)
#define portYIELD_FROM_ISR() (void)0
#define digitalPinToInterrupt(p) (p)
// Arduino defines these names as macros, so no function of ours may use them.
#define bit(b) (1UL << (b))
#define sq(x) ((x) * (x))
#define radians(d) ((d) * 0.017453292519943295)
#define degrees(r) ((r) * 57.29577951308232)
#define constrain(v, a, b) ((v) < (a) ? (a) : ((v) > (b) ? (b) : (v)))
#define bitRead(v, b) (((v) >> (b)) & 1)
typedef int BaseType_t; typedef uint32_t TickType_t; struct portMUX_TYPE {};
typedef void* SemaphoreHandle_t; typedef void* TaskHandle_t; typedef void* QueueHandle_t;
SemaphoreHandle_t xSemaphoreCreateMutex(); int xSemaphoreTake(SemaphoreHandle_t, TickType_t); int xSemaphoreGive(SemaphoreHandle_t);
QueueHandle_t xQueueCreate(int, int); int xQueueSend(QueueHandle_t, const void*, TickType_t); int xQueueReceive(QueueHandle_t, void*, TickType_t); int xQueueReset(QueueHandle_t);
void vTaskNotifyGiveFromISR(TaskHandle_t, BaseType_t*); uint32_t ulTaskNotifyTake(int, TickType_t); void vTaskDelay(TickType_t); void vTaskDelayUntil(TickType_t*, TickType_t); TickType_t xTaskGetTickCount();
int xTaskCreatePinnedToCore(void (*)(void*), const char*, uint32_t, void*, int, TaskHandle_t*, int);
bool ledcAttach(uint8_t, uint32_t, uint8_t); bool ledcWrite(uint8_t, uint32_t); void pinMode(uint8_t, uint8_t); void digitalWrite(uint8_t, uint8_t); int digitalRead(uint8_t); uint32_t analogReadMilliVolts(uint8_t);
void attachInterrupt(uint8_t, void (*)(), int); void delay(uint32_t); void delayMicroseconds(uint32_t); unsigned long millis(); uint32_t esp_random();
struct String : std::string { using std::string::string; String(const std::string& s) : std::string(s) {} String& operator+=(char c) { push_back(c); return *this; } float toFloat() const; };
struct HardwareSerial { void begin(unsigned long, uint32_t = 0, int8_t = -1, int8_t = -1); int available(); int read(); size_t setRxBufferSize(size_t); size_t print(const char*); size_t println(const char*); int printf(const char*, ...) __attribute__((format(printf, 2, 3))); };
extern HardwareSerial Serial, Serial1, Serial2;
constexpr uint32_t MALLOC_CAP_INTERNAL = 1 << 11, MALLOC_CAP_8BIT = 1 << 2;
inline void* heap_caps_malloc(size_t n, uint32_t) { return malloc(n); }
inline void* ps_malloc(size_t n) { return malloc(n); }
