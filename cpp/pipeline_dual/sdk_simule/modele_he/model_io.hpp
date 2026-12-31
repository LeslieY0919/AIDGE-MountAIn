// SDK simulé : classifieur fictif de 128 × 128, dix espèces et « fond » en dernier, comme fond12
#pragma once
#include <cstdint>
#include "model_io_types.hpp"
namespace model {
constexpr TensorInfo kInput = {1, 3, 128, 128, 0.007874015748031496f, 0};
constexpr int kInputChannels = 3;
constexpr int kInputHeight = 128;
constexpr int kInputWidth = 128;
constexpr float kInputPixelScale = 0.4980392156862745f;
constexpr int kInputZeroPoint = 0;
constexpr int kNumOutputs = 1;
constexpr TensorInfo kOutputs[kNumOutputs] = {{1, 11, 1, 1, 0.05f, 0}};
constexpr uint32_t kModelDataLen = 16u;
constexpr const char* kTargetSubsystem = "HE";
constexpr const char* kAccelerator = "NPU simulé";
namespace params {
constexpr int kClassesCount = 11;
constexpr const char* kClasses[11] = {"blaireau", "bouquetin", "cerf", "chamois", "chevreuil", "ecureuil",
                                      "lievre", "marmotte", "renard", "sanglier", "fond"};
constexpr float kCropMargin = 0.1f;
}  // namespace params
}  // namespace model
extern "C" {
extern const uint8_t g_model_data[];
extern const uint32_t g_model_data_len;
}
