#include "policy.h"
#include <stdio.h>

bool Schedule::add(int hh, int mm, int portions, int maxPortions) {
  if (n >= MAX || hh < 0 || hh > 23 || mm < 0 || mm > 59 || portions < 1) return false;
  if (portions > maxPortions) portions = maxPortions;
  slots[n++] = {(uint8_t)hh, (uint8_t)mm, (uint8_t)portions};
  return true;
}

bool Schedule::addFromText(const char* s, int maxPortions) {
  int h, m, p; char tail;
  if (sscanf(s, " %d:%d %d %c", &h, &m, &p, &tail) != 3) return false;
  return add(h, m, p, maxPortions);
}

int Schedule::due(int hh, int mm) {
  int minute = hh * 60 + mm;
  if (minute == lastFiredMinute) return 0;
  lastFiredMinute = minute;
  int total = 0;
  for (int i = 0; i < n; i++)
    if (slots[i].hh == hh && slots[i].mm == mm) total += slots[i].portions;
  return total;
}
