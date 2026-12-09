#include "fdxb.h"
#include <stdio.h>

static int hexval(uint8_t c) {
  if (c >= '0' && c <= '9') return c - '0';
  if (c >= 'A' && c <= 'F') return c - 'A' + 10;
  if (c >= 'a' && c <= 'f') return c - 'a' + 10;
  return -1;
}

// LSD-first ASCII hex -> integer
static bool lsdHex(const uint8_t* p, size_t n, uint64_t& out) {
  out = 0;
  for (size_t i = 0; i < n; i++) {
    int v = hexval(p[n - 1 - i]);
    if (v < 0) return false;
    out = (out << 4) | (uint64_t)v;
  }
  return true;
}

bool FdxbParser::decode(const uint8_t* f, FdxbTag& tag) {
  if (f[0] != 0x02 || f[FRAME - 1] != 0x03) return false;
  uint8_t x = 0;
  for (size_t i = 1; i <= 26; i++) x ^= f[i];
  if (x != f[27] || (uint8_t)~x != f[28]) return false;
  uint64_t id, cc;
  if (!lsdHex(f + 1, 10, id) || !lsdHex(f + 11, 4, cc)) return false;
  // ISO 11784 fields are 38-bit national ID + 10-bit country. Reject values
  // that would otherwise overlap when packed into the allow-list key.
  if (id >= (1ULL << 38) || cc >= (1ULL << 10)) return false;
  tag.id = id;
  tag.country = (uint16_t)cc;
  tag.animal = f[16] == '1';
  return true;
}

bool FdxbParser::push(uint8_t b, FdxbTag& tag) {
  if (len_ == 0 && b != 0x02) return false;        // hunt for start byte
  buf_[len_++] = b;
  if (len_ < FRAME) return false;
  len_ = 0;
  if (decode(buf_, tag)) return true;
  bad_++;
  return false;
}

void FdxbTag::format(char* out, size_t n) const {
  snprintf(out, n, "%03u %012llu", (unsigned)country, (unsigned long long)id);
}
