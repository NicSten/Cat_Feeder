#include "settings.h"
#include <assert.h>
#include <initializer_list>
#include <stdint.h>
#include <stdio.h>

struct FakePreferences {
  int count = -1;
  size_t length = 0;
  bool shortRead = false;
  int reads = 0;
  uint64_t data[3] = {11, 22, 33};
  int getInt(const char*, int) { return count; }
  size_t getBytesLength(const char*) { return length; }
  size_t getBytes(const char*, void* dest, size_t bytes) {
    ++reads;
    assert(bytes <= sizeof(data));
    const size_t actual = shortRead ? bytes - 1 : bytes;
    memcpy(dest, data, actual);
    return actual;
  }
};

int main() {
  int checks = 0;
  // Missing, negative, oversized and extreme counts must never read the blob.
  for (int count : {-1, -2, 4, 2147483647}) {
    FakePreferences store;
    store.count = count;
    uint64_t values[3] = {91, 92, 93};
    assert(loadRecords(store, "count", "data", values, 2) == 2);
    assert(store.reads == 0 && values[0] == 91 && values[2] == 93);
    ++checks;
  }
  // Empty lists remain empty, rather than restoring first-boot defaults.
  {
    FakePreferences store; store.count = 0;
    uint64_t values[3] = {91, 92, 93};
    assert(loadRecords(store, "count", "data", values, 2) == 0);
    assert(store.reads == 0);
    ++checks;
  }
  // Missing, truncated and oversized blobs preserve defaults.
  for (size_t length : {size_t(0), size_t(15), size_t(17)}) {
    FakePreferences store; store.count = 2; store.length = length;
    uint64_t values[3] = {91, 92, 93};
    assert(loadRecords(store, "count", "data", values, 2) == 2);
    assert(store.reads == 0 && values[0] == 91 && values[2] == 93);
    ++checks;
  }
  {
    FakePreferences store; store.count = 2; store.length = 16; store.shortRead = true;
    uint64_t values[3] = {91, 92, 93};
    assert(loadRecords(store, "count", "data", values, 0) == 0);
    assert(store.reads == 1 && values[0] == 91 && values[1] == 92);
    ++checks;
  }
  for (int count : {1, 2, 3}) {
    FakePreferences store; store.count = count; store.length = count * sizeof(uint64_t);
    uint64_t values[3] = {91, 92, 93};
    assert(loadRecords(store, "count", "data", values, 0) == count);
    assert(store.reads == 1 && values[0] == 11);
    assert(values[count - 1] == store.data[count - 1]);
    if (count < 3) assert(values[count] == uint64_t(91 + count));
    ++checks;
  }
  printf("Settings: %d regression cases passed\n", checks);
}
