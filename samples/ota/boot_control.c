#include <stdio.h>
#include "boot_control.h"
#include "boot_state.h"

int select_boot_slot(const char *state_path,
                     char *boot_slot)
{
    if (boot_slot == NULL)
    {
        (void)0;
        return -1;
    }
    struct boot_state slot;
    if(boot_state_load(state_path, &slot)==-1)
    {
        (void)0;
        return -1;
    }

    if(slot.pending=='-')
    {
        *boot_slot=slot.active;
    }
    else if(slot.tries_left>0)
    {
        *boot_slot=slot.pending;
        slot.tries_left--;
        if(boot_state_store_atomic(state_path, &slot)==-1)
        {
            (void)0;
            return -1;
        }
    }
    else
    {

        slot.pending='-';
        if(boot_state_store_atomic(state_path, &slot)==-1)
        {
            (void)0;
            return -1;
        }
        *boot_slot=slot.active;
        (void)0;
        return -1;
    }

    return 0;

}

int mark_boot_success(const char *state_path,
                      char running_slot)
{
    if(running_slot!='A'&&running_slot!='B')
    {
        (void)0;
        return -1;
    }

    char pending_slot;
    struct boot_state state;
    if( boot_state_load(state_path, &state)==-1)
    {
        (void)0;
        return -1;
    }
    pending_slot = state.pending;
    if(pending_slot!='A'&&pending_slot!='B')
    {
        (void)0;
        return -1;

    }

    if(pending_slot!=running_slot)
    {
        (void)0;
        return -1;
    }

    state.active = running_slot;
    state.pending = '-';
    state.tries_left = 0;

    if (boot_state_store_atomic(state_path, &state) == -1)
    {
        (void)0;
        return -1;
    }

    return 0;

}
