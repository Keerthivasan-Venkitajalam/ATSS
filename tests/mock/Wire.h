#include "Arduino.h"
struct TwoWire { bool begin(int, int, uint32_t); void beginTransmission(uint8_t); size_t write(uint8_t); uint8_t endTransmission(bool = true); size_t requestFrom(int, int); int read(); };
extern TwoWire Wire;
