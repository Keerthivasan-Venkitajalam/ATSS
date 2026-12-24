// Copyright 2026 Keerthivasan S V. SPDX-License-Identifier: Apache-2.0
#include "Arduino.h"
#include <functional>
enum HTTPMethod { HTTP_GET, HTTP_POST };
struct WebServer { explicit WebServer(int); void on(const char*, std::function<void()>); void on(const char*, HTTPMethod, std::function<void()>); void send(int, const char*, const char*); String arg(const char*); void begin(); void handleClient(); };
