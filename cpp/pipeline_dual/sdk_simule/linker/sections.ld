/* Sections communes aux deux cœurs. Les noms .bss.sram0 et .bss.sram1 servent d'ancre à dual_shared.ld, rgb_b_dtcm.ld
 * et he_arena_sram0.ld ; le suffixe .at_mram désigne ce qui est programmé en MRAM, comme dans le SDK. */
ENTRY(Reset_Handler)

SECTIONS
{
  .texte.at_mram : ALIGN(2048)
  {
    KEEP(*(.vectors))
    *(.text .text.*)
    *(.rodata .rodata.*)
    . = ALIGN(4);
    PROVIDE_HIDDEN(__preinit_array_start = .);
    KEEP(*(.preinit_array .preinit_array.*))
    PROVIDE_HIDDEN(__preinit_array_end = .);
    PROVIDE_HIDDEN(__init_array_start = .);
    KEEP(*(SORT(.init_array.*)))
    KEEP(*(.init_array))
    PROVIDE_HIDDEN(__init_array_end = .);
    PROVIDE_HIDDEN(__fini_array_start = .);
    KEEP(*(.fini_array .fini_array.*))
    PROVIDE_HIDDEN(__fini_array_end = .);
    *(.ARM.extab .ARM.extab.*)
    . = ALIGN(4);
    __exidx_start = .;
    *(.ARM.exidx .ARM.exidx.*)
    __exidx_end = .;
    . = ALIGN(8);
  } > MRAM

  .data.at_mram : ALIGN(8)
  {
    __data_debut = .;
    *(.data .data.*)
    . = ALIGN(8);
    __data_fin = .;
  } > DTCM AT> MRAM
  __data_mram = LOADADDR(.data.at_mram);

  .bss.sram0 (NOLOAD) : ALIGN(32)
  {
    *(.bss.camera_frame_buf)
    *(.bss.lcd_image_buf)
  } > SRAM0

  .bss.sram1 (NOLOAD) : ALIGN(32)
  {
    *(.bss.NoInit.activation_buf_sram)
  } > SRAM1

  .bss (NOLOAD) : ALIGN(8)
  {
    __bss_debut = .;
    *(.bss .bss.*)
    *(COMMON)
    . = ALIGN(8);
    __bss_fin = .;
  } > DTCM

  .tas (NOLOAD) : ALIGN(8)
  {
    __tas_debut = .;
    . = . + 0x8000;
    __tas_fin = .;
  } > DTCM

  .pile (ORIGIN(DTCM) + LENGTH(DTCM) - 0x4000) (NOLOAD) : ALIGN(8)
  {
    . = . + 0x4000;
    __pile_haut = .;
  } > DTCM
}
