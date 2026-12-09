#pragma once
// Parser for the 30-byte ASCII frame sent by WL-134 style 134.2 kHz FDX-B modules
// (9600 8N1). Pure C++ so it can be unit-tested on the host (pio test -e native).
//
//  [0]      0x02 start
//  [1..10]  national ID, 10 ASCII hex digits, least-significant digit first
//  [11..14] country code, 4 ASCII hex digits, LSD first
//  [15]     data-block flag '0'/'1'
//  [16]     animal flag '0'/'1'
//  [17..26] reserved / extension
//  [27]     XOR of bytes 1..26
//  [28]     bitwise NOT of [27]
//  [29]     0x03 end
#include <stdint.h>
#include <stddef.h>

struct FdxbTag {
  uint16_t country;     // e.g. 900 or 985 (manufacturer codes) or ISO 3166 numeric
  uint64_t id;          // 38-bit national ID
  bool animal;
  // "CCC NNNNNNNNNNNN", the 15-digit number printed on the chip's paperwork
  void format(char* out, size_t n) const;
};

class FdxbParser {
 public:
  static constexpr size_t FRAME = 30;
  // Feed one byte; returns true when a valid frame completed and `tag` is filled.
  bool push(uint8_t b, FdxbTag& tag);
  uint32_t badFrames() const { return bad_; }
  void discardPartialFrame() { len_ = 0; }  // New scan must not finish a pre-scan frame.
  static bool decode(const uint8_t* f, FdxbTag& tag);   // f = 30 bytes
 private:
  uint8_t buf_[FRAME];
  size_t len_ = 0;
  uint32_t bad_ = 0;
};
