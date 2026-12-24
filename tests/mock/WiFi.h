// Copyright 2026 Keerthivasan S V. SPDX-License-Identifier: Apache-2.0
#include "Arduino.h"
#define WIFI_AP 2
struct IPAddress { String toString() const; };
struct WiFiClass { bool mode(int); bool softAP(const char*, const char*); IPAddress softAPIP(); };
extern WiFiClass WiFi;
struct WiFiClient { bool open = false; explicit operator bool() const { return open; } size_t print(const char*); int available(); int read(); uint8_t connected(); void stop(); };
struct WiFiServer { explicit WiFiServer(int); void begin(); WiFiClient accept(); };
