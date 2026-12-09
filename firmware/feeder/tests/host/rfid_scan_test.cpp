#include "rfid_scan.h"
#include <assert.h>
#include <stdio.h>
int main() {
  RfidScan scan; const FdxbTag cat{985, 141000654321ULL, true}, other{985, 141000123456ULL, true};
  assert(!scan.observe(cat, 0));
  assert(scan.start(0) && !scan.start(1));
  assert(!scan.observe({985, 1, false}, 10));
  assert(!scan.observe({0, 1, true}, 10));
  assert(scan.observe(cat, 20) && scan.state() == RfidScan::DETECTED);
  assert(!scan.observe(other, 30) && scan.tag().id == cat.id);
  scan.cancel(); assert(!scan.active(40) && !scan.observe(other, 40));
  assert(scan.start(50)); scan.update(60050); assert(scan.state() == RfidScan::EXPIRED);
  assert(!scan.observe(cat, 60050));
  assert(scan.start(UINT32_MAX - 100)); assert(scan.active(50));
  assert(scan.observe(cat, 100)); scan.update(600100); assert(scan.state() == RfidScan::EXPIRED);
  puts("RFID scan: 10 regression scenarios passed (capture only)");
}
