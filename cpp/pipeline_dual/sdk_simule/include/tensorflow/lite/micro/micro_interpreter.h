// SDK simulé : l'interpréteur joue le NPU (source/npu_simule.cpp)
#pragma once
#include "tensorflow/lite/c/common.h"
#include "tensorflow/lite/micro/micro_mutable_op_resolver.h"
#include "tensorflow/lite/schema/schema_generated.h"
namespace tflite {
class MicroInterpreter {
public:
    MicroInterpreter(const Model*, const MicroOpResolver&, uint8_t* arene, size_t octets)
        : arene_(arene), octets_(octets) {}
    TfLiteStatus AllocateTensors();
    TfLiteTensor* input(size_t) { return &entree_; }
    TfLiteTensor* output(size_t i) { return &sorties_[i]; }
    size_t outputs_size() const { return n_sorties_; }
    TfLiteStatus Invoke();
    size_t arena_used_bytes() const { return occupes_; }

private:
    void placer(TfLiteTensor& t, TfLiteIntArray& forme, int h, int l, int c);
    static constexpr int kMax = 6;
    uint8_t* arene_;
    size_t octets_, occupes_ = 0, n_sorties_ = 0;
    TfLiteTensor entree_{}, sorties_[kMax]{};
    TfLiteIntArray forme_entree_{}, formes_[kMax]{};
};
}  // namespace tflite
