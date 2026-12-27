#ifndef BOARD_STM32F4_SELF_TEST_H
#define BOARD_STM32F4_SELF_TEST_H

// STM32F4 dos pandas do not have the STM32H7 RAM/flash self-test suite.
// Safety TX/RX hooks, heartbeat, and SILENT fallback remain unchanged.
static inline void self_test_init(void) {}
static inline void self_test_tick(void) {}
void self_test_inject(uint8_t test) {
  UNUSED(test);
}

#endif  // BOARD_STM32F4_SELF_TEST_H
