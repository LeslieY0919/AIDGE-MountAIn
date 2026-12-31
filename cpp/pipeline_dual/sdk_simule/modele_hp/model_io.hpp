// SDK simulé : détecteur fictif de 320 × 320, mêmes noms et mêmes formes de sorties que le model_io.hpp de
// MDv6-YOLOv10-c
#pragma once
#include <cstdint>
#include "model_io_types.hpp"
namespace model {
constexpr TensorInfo kInput = {1, 3, 320, 320, 0.007874015748031496f, 0};
constexpr int kInputChannels = 3;
constexpr int kInputHeight = 320;
constexpr int kInputWidth = 320;
constexpr float kInputPixelScale = 0.4980392156862745f;
constexpr int kInputZeroPoint = 0;
constexpr int kNumOutputs = 6;
constexpr TensorInfo kOutputs[kNumOutputs] = {
    {1, 64, 40, 40, 0.1f, 0}, {1, 3, 40, 40, 0.125f, 0}, {1, 64, 20, 20, 0.1f, 0},
    {1, 3, 20, 20, 0.125f, 0}, {1, 64, 10, 10, 0.1f, 0}, {1, 3, 10, 10, 0.125f, 0},
};
constexpr uint32_t kModelDataLen = 16u;
constexpr const char* kTargetSubsystem = "HP";
constexpr const char* kAccelerator = "NPU simulé";
namespace params {
constexpr int kClassesCount = 3;
constexpr const char* kClasses[3] = {"animal", "person", "vehicle"};
constexpr int kStridesCount = 3;
constexpr int kStrides[3] = {8, 16, 32};
constexpr int kDflBins = 16;
constexpr float kConfThreshold = 0.25f;
constexpr float kNmsIou = 0.45f;
constexpr float kClsLogitFloor = 8.0f;
}  // namespace params
}  // namespace model
extern "C" {
extern const uint8_t g_model_data[];
extern const uint32_t g_model_data_len;
}
