#pragma once
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
uint32_t simu_ms(void);
uint32_t simu_hasard(uint32_t modulo);
void simu_npu(uint32_t duree_ms);        // une inférence : rend la main quand le « NPU » a fini
void simu_camera_tic(uint32_t ms);       // appelé par le SysTick
#ifdef __cplusplus
}
#endif
