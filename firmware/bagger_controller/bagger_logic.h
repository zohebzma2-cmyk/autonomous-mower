// SPDX-License-Identifier: MIT
// Every decision the bagger controller makes, with no hardware in it, so test/host.cpp can run the same
// code on a desk. The Pi runs the dump sequence. This only decides what is safe to do with each order.
#pragma once
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

namespace bagger {
const uint32_t HOST_QUIET_MS = 1000;     // no order from the Pi for this long: stop
const uint32_t CHUTE_CLEAR_MS = 300;     // hose joint must read open this long before the bins may rise
const uint32_t PULSE_MS = 500;           // magnets: one pulse
const uint32_t PULSE_REST_MS = 3000;     // then rest, 15 % duty at most
const uint32_t OVER_MS = 500;            // over the current limit for this long: stop
const uint32_t RUN_MAX_MS = 25000;       // longest one-way trip
const uint32_t RAMP_MS = 250;            // soft start
const float AMPS_MAX = 6.0f;
const float STROKE_MM = 184.0f, TOL_MM = 2.0f;

enum Fault { OK = 0, OVERCURRENT = 1, TOO_LONG = 2, NO_POSITION = 3, CHUTE_NOT_OPEN = 4 };

struct In { uint32_t ms; bool chuteOpen, doorShut, binsDown; bool posOk; float posMm, amps; };
struct Out { int duty; bool magnet; };   // duty -255..255, + raises the bins

inline uint8_t checksum(const char *s, const char *end) { uint8_t c = 0; while (s < end) c ^= (uint8_t)*s++; return c; }

struct Logic {
  int order = 0; bool release = false; uint32_t seq = 0, heardMs = 0; bool heard = false;
  uint32_t openMs = 0, runMs = 0, overMs = 0, pulseMs = 0;
  bool open = false, over = false, pulsed = false, pulsing = false, released = false;
  int dir = 0, blocked = 0; Fault fault = OK;

  // "C,<seq>,<lift -1|0|1>,<release 0|1>*<xor, two hex digits>". Anything else is ignored.
  bool command(const char *line, uint32_t ms) {
    const char *star = strchr(line, '*'); unsigned s, r, sum; int l; char tail;
    if (!star || sscanf(star + 1, "%2x", &sum) != 1 || checksum(line, star) != sum) return false;
    if (sscanf(line, "C,%u,%d,%u%c", &s, &l, &r, &tail) != 4 || tail != '*' || l < -1 || l > 1 || r > 1) return false;
    seq = s; order = l; release = r; heardMs = ms; heard = true;
    return true;
  }

  Out step(const In &in) {
    Out out = {0, false};
    if (!in.chuteOpen) open = false;
    else if (!open) { open = true; openMs = in.ms; }
    bool alive = heard && in.ms - heardMs < HOST_QUIET_MS;
    int want = alive ? order : 0; bool rel = alive && release;

    // ---- chute magnets: one short pulse per order, only with the bins down and still
    if (rel && !released && want == 0 && in.binsDown && (!pulsed || in.ms - pulseMs >= PULSE_REST_MS)) {
      pulsing = pulsed = true; pulseMs = in.ms;
    }
    released = rel && (released || pulsing);            // an order that came too early still gets its pulse after the rest
    if (pulsing && (in.ms - pulseMs >= PULSE_MS || !alive)) pulsing = false;
    out.magnet = pulsing;

    // ---- lift
    if (want != blocked) { if (blocked) { blocked = 0; fault = OK; } }      // a fault stands until the order changes
    else if (want) want = 0;
    if (want == 0 && !blocked) fault = OK;
    if (want > 0) {
      if (!in.posOk) { want = 0; fault = NO_POSITION; }                     // never push up blind
      else if (!open || in.ms - openMs < CHUTE_CLEAR_MS) { want = 0; fault = CHUTE_NOT_OPEN; }
      else { fault = OK; if (in.posMm >= STROKE_MM - TOL_MM / 2) want = 0; }
    } else if (want < 0) {                                                  // coming down is allowed without a reading
      if (in.binsDown && (!in.posOk || in.posMm <= TOL_MM)) want = 0;
      if (in.posOk && in.posMm <= 0) want = 0;
    }
    if (want != dir) { dir = want; runMs = in.ms; over = false; }
    if (dir) {
      if (fabsf(in.amps) > AMPS_MAX) { if (!over) { over = true; overMs = in.ms; } } else over = false;
      if (over && in.ms - overMs >= OVER_MS) { blocked = dir; fault = OVERCURRENT; }
      else if (in.ms - runMs >= RUN_MAX_MS) { blocked = dir; fault = TOO_LONG; }
      if (blocked) dir = 0;
      else {
        uint32_t t = in.ms - runMs;
        out.duty = dir * (t >= RAMP_MS ? 255 : 40 + (int)(215 * t / RAMP_MS));
      }
    }
    return out;
  }

  // "S,<seq>,<chute open>,<door shut>,<bins down>,<mm or x>,<newtons or x>,<amps>,<fault>*<xor>"
  int status(char *buf, size_t n, const In &in, bool loadOk, float newtons) const {
    char mm[12] = "x", nn[12] = "x";
    if (in.posOk) snprintf(mm, sizeof mm, "%.1f", (double)in.posMm);
    if (loadOk) snprintf(nn, sizeof nn, "%.1f", (double)newtons);
    int k = snprintf(buf, n, "S,%lu,%d,%d,%d,%s,%s,%.1f,%d", (unsigned long)seq, in.chuteOpen, in.doorShut, in.binsDown, mm, nn, (double)in.amps, (int)fault);
    return k + snprintf(buf + k, n - k, "*%02X", checksum(buf, buf + k));
  }
};
}  // namespace bagger
