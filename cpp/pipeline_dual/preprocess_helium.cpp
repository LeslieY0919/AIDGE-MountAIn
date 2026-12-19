// Prétraitement RGB888 -> codes int8 en Helium (MVE) : 16 octets par itération, lecture de la table par
// *gather* d'octets (vldrbq_gather_offset), écriture de 128 bits. Remplace la boucle octet par octet du SDK
// (image::rgb888_to_codes, ~4,6 cycles/octet, écritures d'octets en SRAM1 write-through). Cf. audit point 1.
// Sans Helium (build hôte, CAMRES_NO_MVE) : la boucle d'origine, pour le test d'identité.
#include "preprocess_helium.h"

#if defined(__ARM_FEATURE_MVE) && (__ARM_FEATURE_MVE & 1) && !defined(CAMRES_NO_MVE)
#include <arm_mve.h>
#define PREMVE 1
#endif

namespace dualpre {

void rgb888_to_codes_mve(const uint8_t* rgb, int n_bytes, const int8_t* table, int8_t* codes) {
#ifdef PREMVE
    const uint8_t* tab = reinterpret_cast<const uint8_t*>(table);
    uint8_t* out = reinterpret_cast<uint8_t*>(codes);
    int n = n_bytes;
    while (n > 0) {
        mve_pred16_t p = vctp8q(static_cast<uint32_t>(n));
        uint8x16_t idx = vldrbq_z_u8(rgb, p);
        uint8x16_t val = vldrbq_gather_offset_z_u8(tab, idx, p);
        vstrbq_p_u8(out, val, p);
        rgb += 16;
        out += 16;
        n -= 16;
    }
#else
    for (int i = 0; i < n_bytes; ++i) codes[i] = table[rgb[i]];
#endif
}

}  // namespace dualpre
