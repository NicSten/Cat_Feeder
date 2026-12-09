#include "access.h"
#include <assert.h>
#include <stdio.h>
int main() {
  CatAccess access;
  assert(!access.shouldClose(0));
  access.observe(false, 0); assert(access.shouldClose(0)); // Timestamp zero is valid.
  access.observe(true, 100); assert(!access.shouldClose(100)); // Reopen immediately.
  assert(!access.shouldClose(1099));
  assert(access.shouldClose(1100));
  assert(!access.shouldClose(5000));
  CatAccess wrap;
  wrap.observe(false, UINT32_MAX - 100);
  assert(wrap.shouldClose(10));
  wrap.observe(true, UINT32_MAX - 50);
  assert(!wrap.shouldClose(10));
  assert(wrap.shouldClose(1000));
  assert(!wrap.shouldClose(5000));
  puts("Cat access: 10 regression cases passed");
}
