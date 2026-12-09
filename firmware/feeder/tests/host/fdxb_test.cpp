#include "fdxb.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static void frame(uint8_t* f, uint16_t country, uint64_t id) {
  const char* hex = "0123456789ABCDEF"; memset(f, '0', 30); f[0] = 2; f[29] = 3; f[16] = '1';
  for (int i = 0; i < 10; ++i) f[1+i] = hex[(id >> (4*i)) & 15];
  for (int i = 0; i < 4; ++i) f[11+i] = hex[(country >> (4*i)) & 15];
  uint8_t x = 0; for (int i = 1; i <= 26; ++i) x ^= f[i]; f[27] = x; f[28] = static_cast<uint8_t>(~x);
}
int main() {
  uint8_t f[30]; FdxbTag tag;
  frame(f, 985, 141000123456ULL); assert(FdxbParser::decode(f, tag) && tag.country == 985 && tag.id == 141000123456ULL);
  char s[24]; tag.format(s, sizeof s); assert(strcmp(s, "985 141000123456") == 0);
  f[27] ^= 1; assert(!FdxbParser::decode(f, tag));
  frame(f, 250, 99); FdxbParser parser; assert(!parser.push(0x55, tag)); int got = 0;
  for (auto byte : f) got += parser.push(byte, tag);
  assert(got == 1 && tag.id == 99 && tag.country == 250);
  for (int i = 0; i < 15; ++i) parser.push(f[i], tag);
  const uint32_t bad = parser.badFrames(); parser.discardPartialFrame();
  assert(parser.badFrames() == bad);
  got = 0; for (auto byte : f) got += parser.push(byte, tag);
  assert(got == 1 && tag.id == 99);
  frame(f, 985, (1ULL << 38) - 1); assert(FdxbParser::decode(f, tag));
  frame(f, 985, 1ULL << 38); assert(!FdxbParser::decode(f, tag));
  frame(f, 1024, 1); assert(!FdxbParser::decode(f, tag));
  puts("RFID: 8 regression cases passed");
}
