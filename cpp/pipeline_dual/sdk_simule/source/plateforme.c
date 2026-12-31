// SDK simulé : horloge, console, Secure Enclave et pilote de l'Ethos-U, pour les deux cœurs.
#include <errno.h>
#include <sys/types.h>

#include "aipm.h"
#include "controle.h"
#include "plateforme.h"
#include "platform_drivers.h"
#include "timer_alif.h"

#ifdef RTSS_HP
uint32_t SystemCoreClock = 400000000u;
#define UART_THR (*(volatile uint32_t*)0x4901A000u)   // UART2, comme dans le SDK
#else
uint32_t SystemCoreClock = 160000000u;
#define UART_THR (*(volatile uint32_t*)0x4901C000u)   // UART4 : console séparée de celle du HP
#endif

static volatile uint32_t s_ms;
uint32_t simu_ms(void) { return s_ms; }

// Horloge à 1 ms près. Celle du SDK lit aussi SysTick->VAL ; dans Renode cette lecture coûte si cher qu'une seconde
// d'attente active (échéance du HE, état Défaut) prendrait trois quarts de minute.
uint64_t Get_SysTick_Cycle_Count(void) { return (uint64_t)s_ms * (SystemCoreClock / 1000u); }

uint32_t simu_hasard(uint32_t modulo) {   // xorshift32 ; graine du banc
    static uint32_t x;
    if (x == 0) x = CONTROLE->graine * 2654435761u + RELEVE->demarrages * 40503u + 1u;
    x ^= x << 13;
    x ^= x >> 17;
    x ^= x << 5;
    return modulo ? x % modulo : 0;
}

// --- Ethos-U : même contrat que ethosu_driver.c du kit (réservation du pilote, lancement, attente du sémaphore)
struct ethosu_semaphore_t { uint8_t count; };
static struct ethosu_semaphore_t s_pilote = {1}, s_inference = {0};
static volatile uint32_t s_npu_fin;
static volatile uint8_t s_npu_actif;

__attribute__((weak)) int ethosu_semaphore_take(void* sem, uint64_t timeout) {
    (void)timeout;
    volatile struct ethosu_semaphore_t* s = sem;
    while (s->count == 0) __WFE();
    s->count--;
    return 0;
}

void simu_npu(uint32_t duree_ms) {
    ethosu_semaphore_take(&s_pilote, UINT64_MAX);
    s_npu_fin = s_ms + (duree_ms ? duree_ms : 1u);
    __DSB();
    s_npu_actif = 1;
    ethosu_semaphore_take(&s_inference, UINT64_MAX);
    s_pilote.count++;
}

// --- SysTick de 1 ms : horloge, fin du NPU, capteur (carte_hp.cpp)
__attribute__((weak)) void simu_camera_tic(uint32_t ms) { (void)ms; }
void SysTick_Handler(void) {
    const uint32_t ms = ++s_ms;
    simu_camera_tic(ms);
    if (s_npu_actif && (int32_t)(ms - s_npu_fin) >= 0) {
        s_npu_actif = 0;
        s_inference.count++;
        __SEV();
    }
}

int arm_ethosu_npu_init(void);   // dans demarrage.c : l'option --wrap n'intercepte pas un appel interne à un fichier
int platform_init(void) {
    run_profile_t profil = {0};
    uint32_t erreur;
    SysTick_Config(SystemCoreClock / 1000u);
    SERVICES_set_run_cfg(0, &profil, &erreur);
    arm_ethosu_npu_init();
    const uint32_t debut = s_ms;   // environ 7 ms MESURÉES sur le HE (he_boot_ms)
    while (s_ms - debut < 7u) __WFE();
    return 0;
}
const char* platform_name(void) { return "E7 simulé"; }

// --- newlib
int _write(int fd, const char* p, int n) {
    (void)fd;
    for (int i = 0; i < n; ++i) UART_THR = (uint8_t)p[i];
    return n;
}
void* _sbrk(ptrdiff_t n) {
    extern char __tas_debut, __tas_fin;
    static char* fin = &__tas_debut;
    if (fin + n > &__tas_fin) { errno = ENOMEM; return (void*)-1; }
    char* p = fin;
    fin += n;
    return p;
}
