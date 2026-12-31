// SDK simulé : en-tête d'un Cortex-M55 pour le CMSIS. __DCACHE_PRESENT vaut 0 car Renode ne modélise pas les caches :
// les nettoyages et invalidations par adresse y seraient sans effet, et coûteraient un accès de registre par ligne.
// Conséquence : ce banc ne peut PAS trouver une erreur de cohérence de cache.
#pragma once
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
typedef enum IRQn {
    NonMaskableInt_IRQn = -14, HardFault_IRQn = -13, MemoryManagement_IRQn = -12, BusFault_IRQn = -11,
    UsageFault_IRQn = -10, SecureFault_IRQn = -9, SVCall_IRQn = -5, DebugMonitor_IRQn = -4, PendSV_IRQn = -2,
    SysTick_IRQn = -1, Interrupt0_IRQn = 0
} IRQn_Type;
#define __CM55_REV 0x0101U
#define __NVIC_PRIO_BITS 8U
#define __Vendor_SysTickConfig 0U
#define __VTOR_PRESENT 1U
#define __MPU_PRESENT 1U
#define __FPU_PRESENT 1U
#define __FPU_DP 1U
#define __DSP_PRESENT 1U
#define __SAUREGION_PRESENT 1U
#define __PMU_PRESENT 1U
#define __PMU_NUM_EVENTCNT 8U
#define __ICACHE_PRESENT 0U
#define __DCACHE_PRESENT 0U
#include "core_cm55.h"
extern uint32_t SystemCoreClock;
static inline void SCB_CleanDCache_by_Addr(volatile void* p, int32_t n) { (void)p; (void)n; }
static inline void SCB_InvalidateDCache_by_Addr(volatile void* p, int32_t n) { (void)p; (void)n; }
#ifdef __cplusplus
}
#endif
