// SDK simulé : table des vecteurs et démarrage d'un cœur, depuis la MRAM. Comme sur la carte, la zone partagée, les
// tampons et la SRAM8 ne sont pas mis à zéro : un reset d'un seul cœur retrouve la mémoire telle qu'elle était.
#include <string.h>

#include "RTE_Components.h"
#include CMSIS_device_header
#include "aipm.h"
#include "controle.h"

extern uint32_t __data_debut, __data_fin, __data_mram, __bss_debut, __bss_fin, __pile_haut;
extern int main(void);
extern void __libc_init_array(void);
void SysTick_Handler(void);

void _init(void) {}
void _fini(void) {}

__attribute__((used, noreturn)) static void demarrer(void) {
    memcpy(&__data_debut, &__data_mram, (size_t)((char*)&__data_fin - (char*)&__data_debut));
    memset(&__bss_debut, 0, (size_t)((char*)&__bss_fin - (char*)&__bss_debut));
    RELEVE->demarrages++;
    __libc_init_array();   // dont les constructeurs dual_hp_boot() et dual_he_boot_early()
    main();
    RELEVE->sorties_de_main++;
    for (;;) __WFE();
}

// Coprocesseurs 10 et 11 (FPU, Helium) ouverts avant toute autre instruction
__attribute__((naked, noreturn)) void Reset_Handler(void) {
    __asm volatile(
        "ldr r0, =0xE000ED88\n ldr r1, [r0]\n orr r1, r1, #0xF00000\n str r1, [r0]\n dsb\n isb\n b demarrer\n");
}

static void Faute_Handler(void) {
    RELEVE->faute_cpu = SCB->CFSR | 1u;
    for (;;) __WFE();
}
static void Inattendue_Handler(void) {
    RELEVE->faute_cpu = 0x80000000u | (__get_IPSR() & 0x1FFu);
    for (;;) __WFE();
}

// Fonctions du SDK interceptées par --wrap (dual_hp_boot.cpp, dual_he_boot.cpp, keep_debug.c), appelées par
// platform_init()
int arm_ethosu_npu_init(void) { return 0; }
uint32_t SERVICES_set_run_cfg(uint32_t handle, run_profile_t* profile, uint32_t* error_code) {
    (void)handle;
    if (!(profile->power_domains & PD_DBSS_MASK)) RELEVE->profil_sans_debug++;
    *error_code = 0;
    return 0;
}

typedef void (*Vecteur)(void);
__attribute__((section(".vectors"), used, aligned(1024))) static const Vecteur s_vecteurs[16 + 64] = {
    (Vecteur)(uintptr_t)&__pile_haut, Reset_Handler,
    Faute_Handler, Faute_Handler, Faute_Handler, Faute_Handler, Faute_Handler, Faute_Handler,
    0, 0, 0, Inattendue_Handler, Inattendue_Handler, 0, Inattendue_Handler, SysTick_Handler,
    [16 ... 79] = Inattendue_Handler,
};
