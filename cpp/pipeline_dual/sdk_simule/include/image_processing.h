// SDK simulé : MT9M114 en 1280 × 720 RGB565, comme le SDK compilé avec -DALIF_CAMERA_MODULE=MT9M114
#pragma once
#include <stdint.h>
#include "tiff.h"
#define CIMAGE_X (1280)
#define CIMAGE_Y (720)
#define CIMAGE_USE_RGB565 (1)
#define CIMAGE_COLOR_CORRECTION (0)
const uint8_t* get_image_data(int ml_width, int ml_height, tiff_header_t tiff_header, uint8_t* image_data,
                              int image_size, uint8_t* raw_image);
