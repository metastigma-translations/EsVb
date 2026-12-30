#pragma once
#include <stdint.h>
#include "cpu_state.h"
#ifdef __cplusplus
extern "C" {
#endif
typedef void (*PSXModFunctionEntryCallback)(CPUState*, uint32_t);
typedef int (*PSXModCommandFn)(const char*, char*, int);
int psx_mod_register_function_entry_plugin(const char*, uint32_t, PSXModFunctionEntryCallback);
int psx_mod_register_command(const char*, PSXModCommandFn);
void psx_mod_counter_add(const char*, uint32_t);
uint8_t psx_mod_read_byte(uint32_t);
uint16_t psx_mod_read_half(uint32_t);
uint32_t psx_mod_read_word(uint32_t);
#ifdef __cplusplus
}
#endif
#define PSX_MOD_CONSTRUCTOR(name) \
    static void name(void); \
    namespace { struct name##_registrar { name##_registrar() { name(); } }; \
    static name##_registrar name##_registrar_instance; } \
    static void name(void)
