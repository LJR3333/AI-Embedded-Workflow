#ifndef BOOT_CONTROL_H
#define BOOT_CONTROL_H

int select_boot_slot(const char *state_path,
                     char *boot_slot);

int mark_boot_success(const char *state_path,
                      char running_slot);

int mark_boot_failure(const char *state_path,
                      char failed_slot);
 #endif
