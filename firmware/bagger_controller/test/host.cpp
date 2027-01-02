// SPDX-License-Identifier: MIT
// Runs bagger_logic.h on a desk.   c++ -std=c++11 -Wall -Wextra -o /tmp/bagger host.cpp && /tmp/bagger
//   no argument: the safety checks below
//   plant [jam|nopos|stuckdoor|wet]: a simulated bagger. Each order on stdin moves it on 0.1 s and prints one status line,
//                so the app's serial code can be tested against the real firmware logic (software/tests)
#include "../bagger_logic.h"
#include <string>
using namespace bagger;

static int bad = 0;
#define CHECK(c, what) do { if (!(c)) { printf("FAIL %s (line %d)\n", what, __LINE__); bad++; } } while (0)

static std::string msg(unsigned seq, int lift, int rel) {
  char b[48]; int k = snprintf(b, sizeof b, "C,%u,%d,%d", seq, lift, rel);
  snprintf(b + k, sizeof b - k, "*%02X", checksum(b, b + k)); return b;
}

struct Rig {                                     // logic + inputs + clock
  Logic L; In in = {1000, false, true, true, true, 0, 0}; Out o = {0, false}; int lift = 0, rel = 0; bool talk = true; uint32_t magnetMs = 0, n = 0;
  void run(uint32_t ms) { for (uint32_t t = 0; t < ms; t += 10) { in.ms += 10; if (talk && ++n % 20 == 1) L.command(msg(1, lift, rel).c_str(), in.ms); o = L.step(in); magnetMs += o.magnet ? 10 : 0; } }
};

static void checks() {
  { Rig r; r.talk = false; r.in.chuteOpen = true; r.run(3000); CHECK(!r.o.duty && !r.o.magnet, "nothing moves before the Pi speaks"); }
  { Rig r; r.lift = 1; r.run(3000); CHECK(!r.o.duty && r.L.fault == CHUTE_NOT_OPEN, "bins stay down while the chute is shut");
    r.in.chuteOpen = true; r.run(200); CHECK(!r.o.duty, "not yet: open for 0.2 s"); r.run(600); CHECK(r.o.duty == 255 && !r.L.fault, "up once it has been open 0.3 s");
    r.in.chuteOpen = false; r.run(10); CHECK(!r.o.duty, "chute reads shut mid-lift: stop at once"); }
  { Rig r; r.in.chuteOpen = true; r.lift = 1; r.run(1000); r.in.posMm = 90; r.in.binsDown = false; r.talk = false; r.run(1300); CHECK(!r.o.duty, "Pi goes quiet: stop");
    r.talk = true; r.lift = -1; r.run(1000); CHECK(r.o.duty == -255, "and it can come down again");
    r.in.posOk = false; r.run(100); CHECK(r.o.duty < 0, "down is allowed without a position"); r.in.binsDown = true; r.run(50); CHECK(!r.o.duty, "until the switch says down"); }
  { Rig r; r.in.chuteOpen = true; r.in.posOk = false; r.lift = 1; r.run(2000); CHECK(!r.o.duty && r.L.fault == NO_POSITION, "never up without a position"); }
  { Rig r; r.in.chuteOpen = true; r.lift = 1; r.run(1000); r.in.amps = 9; r.run(400); CHECK(r.o.duty > 0, "a short peak is normal"); r.run(300); CHECK(!r.o.duty && r.L.fault == OVERCURRENT, "stalled: off after 0.5 s");
    r.in.amps = 0; r.run(5000); CHECK(!r.o.duty && r.L.fault == OVERCURRENT, "and it stays off"); r.in.posMm = 50; r.in.binsDown = false; r.lift = -1; r.run(600); CHECK(r.o.duty < 0 && !r.L.fault, "the other way is free"); }
  { Rig r; r.in.chuteOpen = true; r.lift = 1; r.in.posMm = 50; r.run(24000); CHECK(r.o.duty > 0, "24 s"); r.run(2500); CHECK(!r.o.duty && r.L.fault == TOO_LONG, "25 s one way is a fault"); }
  { Rig r; r.in.chuteOpen = true; r.lift = 1; r.in.posMm = 184; r.in.binsDown = false; r.run(2000); CHECK(!r.o.duty && !r.L.fault, "stops at the top"); r.lift = -1; r.in.posMm = -0.5f; r.run(1000); CHECK(!r.o.duty, "stops at the bottom"); }
  { Rig r; r.rel = 1; r.run(10000); CHECK(r.magnetMs >= 480 && r.magnetMs <= 510, "one half-second pulse per order"); r.rel = 0; r.run(400); r.rel = 1; r.run(1000); CHECK(r.magnetMs > 900 && r.magnetMs <= 1010, "a new order, a new pulse");
    for (int i = 0; i < 20; i++) { r.rel = i & 1; r.run(300); } CHECK(r.magnetMs <= 2100, "the coils always get their rest"); }
  { Rig r; r.in.binsDown = false; r.rel = 1; r.run(2000); CHECK(!r.magnetMs, "no release with the bins up"); }
  { Logic L; CHECK(!L.command("C,1,1,0*00", 5) && !L.command("C,1,1,0", 5) && !L.command("", 5) && !L.command("*", 5), "bad checksum");
    std::string s = "C,1,7,0"; char t[8]; snprintf(t, 8, "*%02X", checksum(s.c_str(), s.c_str() + s.size())); CHECK(!L.command((s + t).c_str(), 5), "nonsense order");
    CHECK(L.command(msg(9, -1, 1).c_str(), 5) && L.order == -1 && L.release && L.seq == 9, "good order"); }
  { Rig r; r.in.ms = 0xFFFFF000u; r.in.chuteOpen = true; r.lift = 1; r.run(8000); CHECK(r.o.duty == 255, "clock wraps after 49 days"); }
  printf(bad ? "%d FAILED\n" : "bagger logic: all checks passed\n", bad);
}

static void plant(const std::string &how) {
  Logic L; In in = {0, false, true, true, how != "nopos", 0, 0}; float mm = 0, kg = 40; uint32_t rel = 0; char buf[128];
  setvbuf(stdout, nullptr, _IOLBF, 0);
  while (fgets(buf, sizeof buf, stdin)) {
    buf[strcspn(buf, "\n")] = 0; L.command(buf, in.ms);
    for (int i = 0; i < 10; i++) {
      in.ms += 10; Out o = L.step(in);
      if (o.magnet && !rel) rel = in.ms;
      if (rel && in.ms - rel > 200) in.chuteOpen = true;
      bool jam = how == "jam" && mm > 60 && o.duty > 0;
      if (!jam) mm += o.duty / 255.0f * 0.0153f * 10 / (1 + kg / 90);
      if (mm < 0) mm = 0;
      if (mm > 170 && how != "wet") kg = 0;
      if (mm > 170 && how == "wet" && kg > 15) kg = 15;
      in.amps = jam ? 14 : o.duty ? 3.5f : 0; in.posMm = mm; in.binsDown = mm <= 1.5f;
      in.doorShut = mm < 12 && !(how == "stuckdoor" && kg < 1);
      if (in.chuteOpen && in.binsDown && rel && in.ms - rel > 3000) { in.chuteOpen = false; rel = 0; }
    }
    L.status(buf, sizeof buf, in, true, 221 + 8.8f * kg); puts(buf);
  }
}

int main(int n, char **v) { if (n > 1 && !strcmp(v[1], "plant")) plant(n > 2 ? v[2] : ""); else checks(); return bad != 0; }
