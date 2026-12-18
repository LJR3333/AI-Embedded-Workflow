#ifndef BOOT_STATE_H
#define BOOT_STATE_H
#include <stdint.h>

struct boot_state {
    char active;
    char pending;
    uint8_t tries_left;
};

int boot_state_load(const char *path, struct boot_state *state);

int boot_state_store_atomic(const char *path,
                            const struct boot_state *state);

#endif
