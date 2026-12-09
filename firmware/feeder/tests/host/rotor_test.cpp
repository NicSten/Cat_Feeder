#include "rotor.h"
#include "config.h"
#include <assert.h>
#include <stdio.h>
static void tick(Rotor& rotor) { fakeTime() += 2000; rotor.update(); }
static bool coilsOn() { return fakePins()[1] || fakePins()[2] || fakePins()[3] || fakePins()[4]; }
int main() {
  Rotor rotor; fakePins()[5] = HIGH;
  rotor.begin(1, 2, 3, 4, 5);
  assert(!coilsOn() && !rotor.homed() && !rotor.dispense(1));
  assert(rotor.home()); tick(rotor); assert(coilsOn());
  fakePins()[5] = LOW; tick(rotor);
  assert(rotor.homed() && !rotor.busy() && !coilsOn());
  assert(rotor.dispense(1)); tick(rotor); assert(coilsOn());
  const long position = rotor.position();
  rotor.setPaused(true); assert(!coilsOn());
  tick(rotor); assert(rotor.position() == position && !coilsOn());
  rotor.setPaused(false); tick(rotor); assert(rotor.position() != position && coilsOn());
  rotor.stop(); assert(!rotor.busy() && !coilsOn());
  fakePins()[5] = HIGH; assert(rotor.home());
  for (long i = 0; i <= HOME_TIMEOUT_STEPS; ++i) tick(rotor);
  assert(rotor.state() == Rotor::FAULT && !rotor.homed() && !coilsOn());
  assert(rotor.home()); tick(rotor); fakePins()[5] = LOW; tick(rotor);
  assert(rotor.homed()); assert(rotor.dispense(16));
  for (long i = 0; i <= HALFSTEPS_PER_REV + HALFSTEPS_PER_REV / 4; ++i) tick(rotor);
  assert(rotor.state() == Rotor::FAULT && !rotor.homed() && !coilsOn());
  puts("Rotor: 10 regression scenarios passed (simulated GPIO/time)");
}
