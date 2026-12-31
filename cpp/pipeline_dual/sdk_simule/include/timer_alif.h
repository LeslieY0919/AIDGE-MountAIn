// SDK simulé : compteur de cycles tenu par le SysTick (1 ms), comme dans le kit
#pragma once
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
uint64_t Get_SysTick_Cycle_Count(void);
static inline uint32_t Get_SysTick_Cycle_Count32(void) { return (uint32_t)Get_SysTick_Cycle_Count(); }
#ifdef __cplusplus
}
#endif
