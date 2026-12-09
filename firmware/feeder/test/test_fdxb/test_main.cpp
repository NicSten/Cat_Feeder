// Host-side unit test for the FDX-B frame parser:  pio test -e native
#include <unity.h>
#include <string.h>
#include "fdxb.h"

// Build a valid frame for country/id the way the module sends it (LSD-first hex).
static void makeFrame(uint8_t* f, uint16_t country, uint64_t id) {
  const char* H = "0123456789ABCDEF";
  memset(f, '0', 30);
  f[0] = 0x02;
  for (int i = 0; i < 10; i++) f[1 + i] = H[(id >> (4 * i)) & 0xF];
  for (int i = 0; i < 4; i++) f[11 + i] = H[(country >> (4 * i)) & 0xF];
  f[16] = '1';
  uint8_t x = 0; for (int i = 1; i <= 26; i++) x ^= f[i];
  f[27] = x; f[28] = (uint8_t)~x; f[29] = 0x03;
}

void test_decode_valid() {
  uint8_t f[30]; makeFrame(f, 985, 141000123456ULL);
  FdxbTag t;
  TEST_ASSERT_TRUE(FdxbParser::decode(f, t));
  TEST_ASSERT_EQUAL_UINT16(985, t.country);
  TEST_ASSERT_TRUE(t.id == 141000123456ULL);
  char s[24]; t.format(s, sizeof s);
  TEST_ASSERT_EQUAL_STRING("985 141000123456", s);
}

void test_bad_checksum() {
  uint8_t f[30]; makeFrame(f, 900, 1234ULL); f[27] ^= 1;
  FdxbTag t; TEST_ASSERT_FALSE(FdxbParser::decode(f, t));
}

void test_stream_resync() {
  uint8_t f[30]; makeFrame(f, 250, 99ULL);
  FdxbParser p; FdxbTag t; int got = 0;
  const uint8_t junk[] = {0x55, 0x03, 0xFF};
  for (uint8_t b : junk) got += p.push(b, t);
  for (int i = 0; i < 30; i++) got += p.push(f[i], t);
  TEST_ASSERT_EQUAL(1, got);
  TEST_ASSERT_EQUAL_UINT16(250, t.country);
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_decode_valid);
  RUN_TEST(test_bad_checksum);
  RUN_TEST(test_stream_resync);
  return UNITY_END();
}
