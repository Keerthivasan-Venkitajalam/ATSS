// Copyright 2026 Keerthivasan S V. SPDX-License-Identifier: Apache-2.0
#include "Arduino.h"
struct Preferences { bool begin(const char*, bool); String getString(const char*, const char*); size_t putString(const char*, const String&); void end(); };
