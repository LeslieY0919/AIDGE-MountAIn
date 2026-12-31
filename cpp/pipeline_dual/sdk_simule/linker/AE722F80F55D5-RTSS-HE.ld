/* SDK simulé, cœur HE : mêmes régions que le script du SDK, sans l'ITCM (le code s'exécute depuis la MRAM).
 * Les lignes de __ROM_*, SRAM0 et SRAM1 sont celles que dual.cmake remplace : ne pas en changer l'écriture. */
__ROM_BASE = 0x80008000;
__ROM_SIZE = 0x0047F000;

MEMORY
{
  DTCM  (rwx) : ORIGIN = 0x20000000, LENGTH = 0x00040000
  SRAM0 (rwx) : ORIGIN = 0x02000000, LENGTH = 0x00400000
  SRAM1 (rwx) : ORIGIN = 0x08000000, LENGTH = 0x00280000
  MRAM  (rx)  : ORIGIN = __ROM_BASE, LENGTH = __ROM_SIZE
}

#include "sections.ld"
