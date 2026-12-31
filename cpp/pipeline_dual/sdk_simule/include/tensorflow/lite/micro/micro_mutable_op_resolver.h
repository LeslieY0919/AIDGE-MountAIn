#pragma once
#include "tensorflow/lite/c/common.h"
namespace tflite {
struct MicroOpResolver {};
template <unsigned N>
struct MicroMutableOpResolver : MicroOpResolver {
    TfLiteStatus AddEthosU() { return kTfLiteOk; }
};
}  // namespace tflite
