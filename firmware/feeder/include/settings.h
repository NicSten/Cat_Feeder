#pragma once

#include <stddef.h>
#include <string.h>

// Preferences-compatible storage. Validate the count and byte length before
// reading; commit only a complete blob so failures preserve caller defaults.
template <typename Store, typename Record, size_t Capacity>
int loadRecords(Store& store, const char* countKey, const char* dataKey,
                Record (&records)[Capacity], int defaultCount) {
  const int count = store.getInt(countKey, -1);
  if (count < 0 || static_cast<size_t>(count) > Capacity) return defaultCount;
  if (count == 0) return 0;  // An intentionally cleared list has no blob.
  const size_t bytes = sizeof(Record) * static_cast<size_t>(count);
  if (store.getBytesLength(dataKey) != bytes) return defaultCount;
  Record candidate[Capacity];
  if (store.getBytes(dataKey, candidate, bytes) != bytes) return defaultCount;
  memcpy(records, candidate, bytes);
  return count;
}
