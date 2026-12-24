// ATSS eye: AI-Thinker ESP32-CAM with a 120 degree OV2640 lens.
// Flattens the picture to a 0.40 m square of table, maps it on the chip and
// sends 144 classes to the main controller. No image leaves the board.
#include "esp_camera.h"
#include <ATSS_Core.h>
#include "atss/link.hpp"
#include "atss/tinycnn.hpp"
using namespace atss;

constexpr int PIN_TX = 14;                   // to PIN_CAM_RX on the main board
constexpr int kW = 320, kH = 240, kOut = 96;

// Lens position and direction. Measure these after mounting; see docs/BUILD.md.
constexpr float kHeight = 0.17f;             // lens above the table, m
constexpr float kTilt = 40.0f * kPi / 180;   // below horizontal
constexpr float kFov = 120.0f * kPi / 180;   // across the 320 pixel width
constexpr float kLensX = ViewGeometry::kCameraX;

static TinyCnn* net;
static uint8_t* rgb;
static int32_t* from;                        // source pixel of every output pixel, or -1

// Equidistant fisheye: distance from the image centre grows with the ray angle.
static void aim() {
  const float f = (kW / 2) / (kFov / 2), ct = cosf(kTilt), st = sinf(kTilt);
  for (int r = 0; r < kOut; ++r)
    for (int c = 0; c < kOut; ++c) {
      const float ahead = ViewGeometry::kNear + ViewGeometry::kSize * (1 - (r + 0.5f) / kOut) - kLensX;
      const float left = ViewGeometry::kSize * (0.5f - (c + 0.5f) / kOut);
      const float z = ahead * ct + kHeight * st, y = kHeight * ct - ahead * st, x = -left;  // camera frame: z out, y down, x right
      const float side = hypotf(x, y), k = side > 1e-6f ? f * atan2f(side, z) / side : 0;
      const int u = (int)(kW / 2 + k * x), v = (int)(kH / 2 + k * y);
      from[r * kOut + c] = u >= 0 && v >= 0 && u < kW && v < kH ? v * kW + u : -1;
    }
}

static void halt(const char* why) { for (;;) { Serial.println(why); delay(2000); } }

void setup() {
  Serial.begin(115200);
  Serial1.begin(115200, SERIAL_8N1, -1, PIN_TX);
  int8_t* a = (int8_t*)heap_caps_malloc(TinyCnn::kArena, MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT);  // fast RAM first
  int8_t* b = (int8_t*)heap_caps_malloc(TinyCnn::kArena, MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT);
  if (!a) a = (int8_t*)ps_malloc(TinyCnn::kArena);
  if (!b) b = (int8_t*)ps_malloc(TinyCnn::kArena);
  rgb = (uint8_t*)ps_malloc(kOut * kOut * 3);
  from = (int32_t*)ps_malloc(kOut * kOut * sizeof(int32_t));
  if (!a || !b || !rgb || !from) halt("out of memory: is PSRAM enabled?");
  net = new TinyCnn(a, b);
  aim();
  camera_config_t c = {};
  c.ledc_channel = LEDC_CHANNEL_0; c.ledc_timer = LEDC_TIMER_0;
  c.pin_d0 = 5; c.pin_d1 = 18; c.pin_d2 = 19; c.pin_d3 = 21; c.pin_d4 = 36; c.pin_d5 = 39; c.pin_d6 = 34; c.pin_d7 = 35;
  c.pin_xclk = 0; c.pin_pclk = 22; c.pin_vsync = 25; c.pin_href = 23;
  c.pin_sccb_sda = 26; c.pin_sccb_scl = 27; c.pin_pwdn = 32; c.pin_reset = -1;
  c.xclk_freq_hz = 20000000; c.pixel_format = PIXFORMAT_RGB565; c.frame_size = FRAMESIZE_QVGA;
  c.fb_count = 1; c.fb_location = CAMERA_FB_IN_PSRAM; c.grab_mode = CAMERA_GRAB_WHEN_EMPTY;
  if (esp_camera_init(&c) != ESP_OK) halt("camera not found");
}

void loop() {
  camera_fb_t* stale = esp_camera_fb_get();  // taken while the last map was computed: discard
  if (stale) esp_camera_fb_return(stale);
  char line[kLineMax];
  encodeShot(line, sizeof line);
  Serial1.print(line);
  camera_fb_t* f = esp_camera_fb_get();
  const bool ok = f && f->width == kW && f->height == kH && f->len >= kW * kH * 2;
  if (ok)
    for (int i = 0; i < kOut * kOut; ++i) {
      uint16_t v = 0;
      if (from[i] >= 0) { const uint8_t* q = f->buf + 2 * from[i]; v = (uint16_t)((q[0] << 8) | q[1]); }  // high byte first
      rgb[3 * i] = (uint8_t)((v >> 11) * 255 / 31);
      rgb[3 * i + 1] = (uint8_t)(((v >> 5) & 63) * 255 / 63);
      rgb[3 * i + 2] = (uint8_t)((v & 31) * 255 / 31);
    }
  if (f) esp_camera_fb_return(f);
  if (!ok) { delay(50); return; }
  const uint32_t t0 = millis();
  net->run(rgb);
  for (int i = 0; i < kMapCells; ++i) {      // the lens does not reach this cell: say so
    const int r = i / 12 * 8 + 4, c = i % 12 * 8 + 4;
    if (from[r * kOut + c] < 0) net->map[i] = TinyCnn::kUnsure;
  }
  encodeMap(line, net->map);
  Serial1.print(line);
  Serial.printf("%lu ms %s", (unsigned long)(millis() - t0), line);
}
