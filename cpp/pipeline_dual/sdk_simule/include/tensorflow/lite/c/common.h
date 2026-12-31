// SDK simulé : les seuls types de TFLM dont le firmware se sert
#pragma once
#include <cstddef>
#include <cstdint>
enum TfLiteStatus { kTfLiteOk = 0, kTfLiteError = 1 };
enum TfLiteType { kTfLiteNoType = 0, kTfLiteInt8 = 9 };
struct TfLiteIntArray { int size; int data[4]; };
union TfLitePtrUnion { int8_t* int8; void* data; };
struct TfLiteTensor { TfLiteType type; TfLitePtrUnion data; TfLiteIntArray* dims; size_t bytes; };
