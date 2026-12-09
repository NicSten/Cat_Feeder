#include "control.h"
#include <assert.h>
#include <initializer_list>
#include <limits.h>
#include <stdio.h>

int main() {
  int cases = 0;
  for (const char* text : {"", " ", "feed", "0", "-1", "17", "1tail", "1 2",
                           "999999999999999999999999999999", "0x10", "1.0"}) {
    long n = 77;
    assert(!parseInteger(text, 1, 16, n) && n == 77);
    ++cases;
  }
  for (const char* text : {"1", "16", " +4 ", "\t3\t"}) {
    long n = 0;
    assert(parseInteger(text, 1, 16, n) && n >= 1 && n <= 16);
    ++cases;
  }
  {
    long n = 0;
    assert(parseInteger("-4076", -HALFSTEPS_PER_REV, HALFSTEPS_PER_REV, n) && n == -4076);
    assert(parseInteger("180", 0, 180, n) && n == 180);
    assert(!parseInteger("181", 0, 180, n));
    ++cases;
  }
  for (const char* text : {"add 00:00 1", "add 23:59 16", "add 7:05 4 "}) {
    ScheduleSlot slot = {};
    assert(parseSchedule(text, slot) && validScheduleSlot(slot));
    ++cases;
  }
  for (const char* text : {"add -1:00 1", "add 24:00 1", "add 12:-1 1", "add 12:60 1",
                           "add 12:00 0", "add 12:00 17", "add 12:00 4tail", "add 12:00 4 5",
                           "add 12:00", "add 12:001", "add 12", "add ", "",
                           "add 999999999999999999999999999:00 1"}) {
    ScheduleSlot slot = {7, 0, 4};
    assert(!parseSchedule(text, slot));
    assert(slot.hh == 7 && slot.mm == 0 && slot.portions == 4);
    ++cases;
  }
  {
    assert(!validScheduleSlot({255, 0, 4}));
    assert(!validScheduleSlot({7, 255, 4}));
    assert(!validScheduleSlot({7, 0, 0}));
    assert(!validScheduleSlot({7, 0, 255}));
    ++cases;
  }
  {
    FeedQueue q;
    assert(q.pending() == 0);
    assert(!q.enqueue(0) && !q.enqueue(-1) && !q.enqueue(INT_MAX));
    assert(q.pending() == 0);
    assert(q.enqueue(10) && q.enqueue(6) && q.pending() == 16);
    assert(!q.enqueue(1) && !q.enqueue(16) && q.pending() == 16);
    assert(!q.consume(17) && !q.consume(0) && !q.consume(-1));
    assert(q.pending() == 16);
    assert(q.consume(16) && q.pending() == 0);
    // Dequeue only after a move is accepted; new requests fit while it runs.
    assert(q.enqueue(4) && q.pending() == 4);
    assert(q.consume(4) && q.enqueue(16));
    assert(q.clear() == 16 && q.pending() == 0 && q.clear() == 0);
    assert(q.enqueue(1) && q.pending() == 1);
    ++cases;
  }
  printf("Control: %d regression cases passed\n", cases);
}
