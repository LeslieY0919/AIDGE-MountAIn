// SDK simulé : un « modèle » n'est que la marque SIMU (modele_hp/, modele_he/)
#pragma once
#include <cstdint>
#include <cstring>
#define TFLITE_SCHEMA_VERSION (3)
namespace tflite {
struct Model {
    char marque[4];
    uint32_t version() const { return std::memcmp(marque, "SIMU", 4) == 0 ? TFLITE_SCHEMA_VERSION : 0; }
};
inline const Model* GetModel(const void* donnees) { return static_cast<const Model*>(donnees); }
}  // namespace tflite
