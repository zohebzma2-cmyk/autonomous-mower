// SPDX-License-Identifier: MIT
/*
 * Bagger controller: ESP32 between the Pi (USB serial) and the dump actuator, chute magnets and sensors.
 * Wiring and part numbers: docs/POWER-BAGGER.md. Decisions: bagger_logic.h (tested on a desk, test/host.cpp).
 * NOT YET RUN ON HARDWARE. The CAL values are placeholders: nothing may move until they are measured.
 *
 * The motor and magnet supply is behind its own relay, dropped by the e-stop. With it off the actuator stays
 * where it is and the magnets hold. This board never finishes a dump by itself: if the Pi goes quiet, it stops.
 */
#include "bagger_logic.h"

const int PIN_RPWM = 25, PIN_LPWM = 26, PIN_EN = 27;      // BTS7960. EN has a 10k pulldown
const int PIN_MAGNET = 14;                                // MOSFET gate, 10k pulldown
const int PIN_POS = 34, PIN_AMPS = 35;                    // actuator position; both BTS7960 IS pins, joined
const int PIN_HX_DATA = 18, PIN_HX_CLK = 19;
const int PIN_CHUTE = 32, PIN_DOOR = 33, PIN_BINS = 23;   // closed to ground = chute shut, door shut, bins down

// ---- CAL: measure on the machine ------------------------------------------
const bool  CALIBRATED = false;          // set true once the values below are yours. Until then: sensors only
const float POS_RAW_DOWN = 400, POS_RAW_UP = 3900;        // position reading, bins down and fully tipped
const float AMPS_PER_COUNT = 0.0070f;    // BTS7960 IS through 1k: about 8500:1. Check against a clamp meter
const float LOAD_ZERO = 0, LOAD_COUNTS_PER_N = 0;         // HX711. 0 = no load cell fitted

bagger::Logic logic;
char line[48]; size_t len = 0;
float newtons = 0; bool loadOk = false; uint32_t loadMs = 0;

void pwmSetup(int pin, int ch) {
#if ESP_ARDUINO_VERSION_MAJOR >= 3
  ledcAttachChannel(pin, 20000, 8, ch);
#else
  ledcSetup(ch, 20000, 8); ledcAttachPin(pin, ch);
#endif
}
void pwm(int pin, int ch, int duty) {
#if ESP_ARDUINO_VERSION_MAJOR >= 3
  ledcWrite(pin, duty);
#else
  ledcWrite(ch, duty);
#endif
}

void readLoad(uint32_t now) {                             // HX711, 10 readings a second, never waits for one
  if (LOAD_COUNTS_PER_N == 0) return;
  if (digitalRead(PIN_HX_DATA)) { if (now - loadMs > 1000) loadOk = false; return; }
  uint32_t v = 0;
  noInterrupts();                                         // a clock pulse over 60 us puts the chip to sleep
  for (int i = 0; i < 25; i++) {
    digitalWrite(PIN_HX_CLK, HIGH); delayMicroseconds(1);
    if (i < 24) v = (v << 1) | digitalRead(PIN_HX_DATA);
    digitalWrite(PIN_HX_CLK, LOW); delayMicroseconds(1);
  }
  interrupts();
  int32_t raw = (int32_t)(v << 8) >> 8;
  bool clipped = raw == 8388607 || raw == -8388608;       // open or broken wire
  float n = (raw - LOAD_ZERO) / LOAD_COUNTS_PER_N;
  newtons = loadOk ? newtons + 0.3f * (n - newtons) : n;
  loadOk = !clipped; loadMs = now;
}

void setup() {
  pinMode(PIN_EN, OUTPUT); digitalWrite(PIN_EN, LOW);
  pinMode(PIN_MAGNET, OUTPUT); digitalWrite(PIN_MAGNET, LOW);
  pinMode(PIN_CHUTE, INPUT_PULLUP); pinMode(PIN_DOOR, INPUT_PULLUP); pinMode(PIN_BINS, INPUT_PULLUP);
  pinMode(PIN_HX_DATA, INPUT); pinMode(PIN_HX_CLK, OUTPUT); digitalWrite(PIN_HX_CLK, LOW);
  pwmSetup(PIN_RPWM, 0); pwmSetup(PIN_LPWM, 1);
  Serial.begin(115200);
}

void loop() {
  uint32_t now = millis();
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n') { line[len] = 0; logic.command(line, now); len = 0; }
    else if (len < sizeof line - 1) line[len++] = c;
    else len = 0;                                         // too long to be ours
  }
  readLoad(now);

  static float amps = 0;
  amps += 0.2f * (analogRead(PIN_AMPS) * AMPS_PER_COUNT - amps);
  int raw = analogRead(PIN_POS);
  bagger::In in;
  in.ms = now;
  in.chuteOpen = digitalRead(PIN_CHUTE); in.doorShut = !digitalRead(PIN_DOOR); in.binsDown = !digitalRead(PIN_BINS);
  in.posOk = CALIBRATED && raw > 60 && raw < 4035;        // at a rail: broken wire
  in.posMm = (raw - POS_RAW_DOWN) / (POS_RAW_UP - POS_RAW_DOWN) * bagger::STROKE_MM;
  in.amps = amps;

  bagger::Out out = logic.step(in);
  if (!CALIBRATED) out.duty = 0;
  digitalWrite(PIN_EN, out.duty ? HIGH : LOW);
  pwm(PIN_RPWM, 0, out.duty > 0 ? out.duty : 0);
  pwm(PIN_LPWM, 1, out.duty < 0 ? -out.duty : 0);
  digitalWrite(PIN_MAGNET, out.magnet && CALIBRATED ? HIGH : LOW);

  static uint32_t told = 0;
  if (now - told >= 100) {
    told = now;
    char buf[80]; logic.status(buf, sizeof buf, in, loadOk, newtons);
    Serial.println(buf);
  }
  delay(5);
}
