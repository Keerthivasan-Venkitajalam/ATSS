#include "Arduino.h"
#define WIFI_AP 2
struct IPAddress { String toString() const; };
struct WiFiClass { bool mode(int); bool softAP(const char*, const char*); IPAddress softAPIP(); };
extern WiFiClass WiFi;
