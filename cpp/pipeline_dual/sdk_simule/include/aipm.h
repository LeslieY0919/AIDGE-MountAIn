// SDK simulé : demande de profil d'alimentation au Secure Enclave (cpp/keep_debug/keep_debug.c l'intercepte)
#pragma once
#include <stdint.h>
#define PD_DBSS_MASK (1u << 10)
typedef struct { uint32_t power_domains; } run_profile_t;
uint32_t SERVICES_set_run_cfg(uint32_t handle, run_profile_t* profile, uint32_t* error_code);
