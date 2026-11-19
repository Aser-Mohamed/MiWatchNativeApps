#ifndef MB10P_APP_ASSERTS_H
#define MB10P_APP_ASSERTS_H

/* Per-TU address asserts for mb10p_app.c.
 *
 * Pulls in the platform header so the typed pointer bindings are visible,
 * then declares _Static_assert blocks ONLY for the symbols this translation
 * unit actually references. Filling in the real address satisfies the
 * assert; the assert only fires for symbols consumed here.
 *
 * mb10p headers bind symbols as the function name itself:
 *     #define syslog  ((syslog_t)(0x2C1BEAB8 | 1))
 * so the assert casts the bound expression to uintptr_t and masks off the
 * Thumb bit. A `(0)` stub (fw_3.201.016 style) or a bare `| 1` template
 * fails the check; any real Thumb function or plain data address passes.
 * An MB10P_UNRESOLVED() binding (fw_3.201.026) fails earlier on the
 * undeclared identifier, which is the intended hard stop.
 *
 * g_watchface_config is bound as an lvalue (`*(T **)ADDR`), so it is
 * asserted through `&` to recover the bound address constant.
 */

#include <stdint.h>
#include "platform/miwear_system.h"

/* logger / notifications / timers */
_Static_assert(((uintptr_t)syslog & ~1u) != 0u,
               "syslog address is NULL");
_Static_assert(((uintptr_t)lvx_notification_insert_message & ~1u) != 0u,
               "lvx_notification_insert_message address is NULL");
_Static_assert(((uintptr_t)lv_timer_create & ~1u) != 0u,
               "lv_timer_create address is NULL");
_Static_assert(((uintptr_t)lv_timer_delete & ~1u) != 0u,
               "lv_timer_delete address is NULL");

/* miwear launcher / packagemanager dispatch */
_Static_assert(((uintptr_t)g_packagemanager_api & ~1u) != 0u,
               "g_packagemanager_api address is NULL");
_Static_assert(((uintptr_t)app_launcher_add & ~1u) != 0u,
               "app_launcher_add address is NULL");
_Static_assert(((uintptr_t)app_lookup & ~1u) != 0u,
               "app_lookup address is NULL");

/* watchface manager (current_face pointer read; watchface_manager_* entries) */
_Static_assert(((uintptr_t)&g_watchface_config & ~1u) != 0u,
               "g_watchface_config data pointer is NULL");
_Static_assert(((uintptr_t)watchface_manager_delete_watchface & ~1u) != 0u,
               "watchface_manager_delete_watchface address is NULL");
_Static_assert(((uintptr_t)watchface_manager_reset_watchface & ~1u) != 0u,
               "watchface_manager_reset_watchface address is NULL");

#endif /* MB10P_APP_ASSERTS_H */
