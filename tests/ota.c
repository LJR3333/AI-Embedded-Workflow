#include <assert.h>
#include <stdio.h>
#include "boot_state.h"
#include "boot_control.h"

static struct boot_state disk = {'B','A',2};
static int reject_write;
int boot_state_load(const char *path, struct boot_state *out) {
    (void)path;
    *out = disk;
    return 0;
}
int boot_state_store_atomic(const char *path, const struct boot_state *value) {
    (void)path;
    if (reject_write) return -1;
    disk = *value;
    return 0;
}
int main(void) {
    char slot = '?';
    int rc;
    assert(select_boot_slot("mock",&slot)==0 && slot=='A' && disk.tries_left==1);
    assert(select_boot_slot("mock",&slot)==0 && slot=='A' && disk.tries_left==0);
    slot='?';
    rc=select_boot_slot("mock",&slot);
    assert(slot=='B' && disk.pending=='-' && disk.active=='B');
    printf("Observed fallback: B-0, rc=%d\n",rc);
    assert(rc==-1); /* Characterization only. The caller contract needs review. */
    assert(select_boot_slot("mock",&slot)==0 && slot=='B');
    disk.pending='A';
    disk.tries_left=2;
    reject_write=1;
    assert(select_boot_slot("mock",&slot)==-1 && disk.tries_left==2);
    reject_write=0;
    assert(select_boot_slot("mock",&slot)==0 && slot=='A');
    assert(mark_boot_success("mock",'B')==-1 && disk.pending=='A');
    assert(mark_boot_success("mock",'A')==0 && disk.active=='A');
    assert(disk.pending=='-' && disk.tries_left==0);
    puts("PASS OTA state transitions and error paths");
    return 0;
}
