#pragma once
#include "Arduino.h"
enum { LEDC_CHANNEL_0, LEDC_TIMER_0, PIXFORMAT_RGB565, FRAMESIZE_96X96, FRAMESIZE_QVGA, CAMERA_FB_IN_DRAM, CAMERA_FB_IN_PSRAM, CAMERA_GRAB_WHEN_EMPTY, ESP_OK = 0 };
struct camera_config_t { int pin_pwdn, pin_reset, pin_xclk, pin_sccb_sda, pin_sccb_scl, pin_d7, pin_d6, pin_d5, pin_d4, pin_d3, pin_d2, pin_d1, pin_d0, pin_vsync, pin_href, pin_pclk, xclk_freq_hz, ledc_timer, ledc_channel, pixel_format, frame_size, jpeg_quality, fb_count, fb_location, grab_mode; };
struct camera_fb_t { uint8_t* buf; size_t len, width, height; };
int esp_camera_init(const camera_config_t*); camera_fb_t* esp_camera_fb_get(); void esp_camera_fb_return(camera_fb_t*);
