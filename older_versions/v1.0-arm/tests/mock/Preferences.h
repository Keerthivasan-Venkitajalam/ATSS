#include "Arduino.h"
struct Preferences { bool begin(const char*, bool); String getString(const char*, const char*); size_t putString(const char*, const String&); void end(); };
