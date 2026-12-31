// SDK simulé : ce que main_he.cpp et board.cpp prennent de la plateforme du kit d'Alif
#pragma once
#include "RTE_Components.h"
#include CMSIS_device_header
int platform_init(void);
const char* platform_name(void);
