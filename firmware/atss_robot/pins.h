// Copyright 2026 Keerthivasan S V. SPDX-License-Identifier: Apache-2.0
// ESP32-WROOM-32 pin map. GPIO16/17 are not available on WROVER modules.
#pragma once
#include <stdint.h>
// Two DRV8871 on the main board, two PWM inputs per motor; both high = brake. Any driver with
// the same truth table works (for example TB67H420FTG): check its datasheet.
// The gear pair reverses the wheels: if one runs backwards, swap its motor wires.
constexpr uint8_t PIN_ML1 = 25, PIN_ML2 = 26, PIN_MR1 = 27, PIN_MR2 = 13;
// Input-only pins without internal pull-ups: fit 10k to 3V3 on each.
constexpr uint8_t PIN_EL_A = 34, PIN_EL_B = 35, PIN_ER_A = 36, PIN_ER_B = 39;
// Cliff comparators, order as kCliffPos: three across the front from left to
// right, one behind the caster, side L, side R.
// HIGH = no table. With a pull-up, a broken wire also reads HIGH, so it stops the robot.
constexpr uint8_t PIN_CLIFF[6] = {4, 17, 19, 23, 33, 14};
// Switches the LEDs of all six through a P-channel MOSFET: LOW = on.
constexpr uint8_t PIN_IR_LED = 18;
// Both bumpers and the container latch on one ADC1 pin (ADC2 does not work while WiFi is on):
//   3V3 - 10k - PIN - (4k7 || NC left) - (10k || NC right) - (22k || NC latch) - GND
// The latch switch opens when the container is locked to the robot.
constexpr uint8_t PIN_BUMP = 32;
constexpr uint8_t PIN_SDA = 21, PIN_SCL = 22;
constexpr uint8_t PIN_CAM_RX = 5;
// MOSFET gates. GPIO12 must be low at boot: fit 10k to GND on every gate.
constexpr uint8_t PIN_ROLLER = 2, PIN_PUMP = 12, PIN_BUZZER = 15;
// Servo of the blade that empties the crumb tray. GPIO0 must be high at boot; development boards already pull it up.
// Power the servo from the 5 V rail, not from the board.
constexpr uint8_t PIN_BLADE = 0;
