// SDK simulé : pas de réseau, la marque suffit (source/npu_simule.cpp joue l'inférence)
#include "model_io.hpp"
extern "C" {
alignas(16) const uint8_t g_model_data[16] = {'S', 'I', 'M', 'U'};
const uint32_t g_model_data_len = sizeof g_model_data;
}
