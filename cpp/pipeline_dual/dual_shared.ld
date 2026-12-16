/*
 * Zone partagée HP/HE (256 Kio en SRAM0) : complément du script d'édition de liens du SDK, passé en second -T
 * (dual.cmake). Même adresse dans les deux images. Section NOLOAD : ni copiée ni mise à zéro au démarrage.
 * INSERT AFTER .bss.sram1 : avant la section .bss du SDK, dont le motif *(.bss.*) ramasserait sinon ce tampon en DTCM.
 */
MEMORY
{
  DUAL_SHARED (rw) : ORIGIN = 0x02340000, LENGTH = 0x00040000
}

SECTIONS
{
  .bss.dual_shared (NOLOAD) : ALIGN(32)
  {
    KEEP(*(.bss.dual_shared .bss.dual_shared.*))
  } > DUAL_SHARED
}
INSERT AFTER .bss.sram1;
