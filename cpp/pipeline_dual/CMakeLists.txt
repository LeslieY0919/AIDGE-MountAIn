# Les deux images du bi-cœur HP + HE (REQ-024 à REQ-026), construites deux fois avec ce même projet :
#   * HP : le détecteur (cpp/detector_runner : caméra, détecteur, décodage, LCD), sans classifieur : avec lui, l'image
#     fait 3,21 Mo et ne tient pas dans les 2,97 Mio du HP ;
#   * HE : le classifieur (U55-128), sans caméra ni LCD.
# Squelette de la tâche T1 : la boîte aux lettres et la chaîne complète viennent ensuite. Plan : notes/2026-12-16-plan-bi-coeur.md.
#
#   source scripts/board/env.sh
#   python -m alif_aidge_sdk.gen_model --export-dir <export> --out <export>/generated      # un par modèle, --target hp / he
#   cmake -S cpp/pipeline_dual -B build/pipeline_dual_hp -DALIF_SUBSYSTEM=HP -DTARGET_BOARD=AppKit-e7 \
#         -DALIF_CAMERA_MODULE=MT9M114 -DMODEL_DIR=$PWD/exports/npu/<détecteur HP>/generated
#   cmake -S cpp/pipeline_dual -B build/pipeline_dual_he -DALIF_SUBSYSTEM=HE -DTARGET_BOARD=AppKit-e7 \
#         -DALIF_CAMERA_MODULE=MT9M114 -DMODEL_DIR=$PWD/exports/npu/<classifieur HE>/generated
#   cmake --build build/pipeline_dual_hp -j8   # -> pipeline_dual_hp.mram.bin
#   cmake --build build/pipeline_dual_he -j8   # -> pipeline_dual_he.mram.bin
#   python scripts/board/carte.py flasher --hp .../pipeline_dual_hp.mram.bin --he .../pipeline_dual_he.mram.bin@0x80300000
cmake_minimum_required(VERSION 3.21)

get_filename_component(ALIF_SDK_DEFAULT "${CMAKE_CURRENT_LIST_DIR}/../../external/organisateur/alif_aidge_sdk" ABSOLUTE)
set(ALIF_SDK "${ALIF_SDK_DEFAULT}" CACHE PATH "SDK du porteur (alif_aidge_sdk)")
if (NOT EXISTS "${ALIF_SDK}/cmake/alif_runner.cmake")
    message(FATAL_ERROR "ALIF_SDK = ${ALIF_SDK} : alif_aidge_sdk introuvable (option -DALIF_SDK=<chemin>)")
endif()

include(${ALIF_SDK}/cmake/alif_toolchain.cmake)
project(pipeline_dual LANGUAGES C CXX ASM)
include(${ALIF_SDK}/cmake/alif_runner.cmake)
include(${CMAKE_CURRENT_LIST_DIR}/../keep_debug/keep_debug.cmake)
include(${CMAKE_CURRENT_LIST_DIR}/dual.cmake)

set(MODEL_DIR "" CACHE PATH "Sortie d'alif-aidge-gen-model : détecteur pour HP, classifieur pour HE")
set(DETECTION_MAX_DET "5" CACHE STRING "Détections retenues par image, au plus (REQ-012)")
set(LCD_IMAGE_SCALE "1" CACHE STRING "Zoom entier de l'image du modèle sur le LCD (HP)")
if (NOT MODEL_DIR)
    message(FATAL_ERROR "Indiquer le modèle : -DMODEL_DIR=<export>/generated")
endif()

set(CPP_DIR ${CMAKE_CURRENT_LIST_DIR}/..)
option(DUAL_TRIAL "HP : firmware d'essai d'aller-retour (tâche T4) au lieu du détecteur" OFF)
if (ALIF_SUBSYSTEM STREQUAL "HP" AND DUAL_TRIAL)
    alif_add_runner(pipeline_dual_hp
        SOURCES main_hp_trial.cpp dual_hp_boot.cpp
        MODEL_DIR ${MODEL_DIR}
        ACTIVATION_BUF_SZ 0x00040000)
    set(DUAL_TARGET pipeline_dual_hp)
elseif (ALIF_SUBSYSTEM STREQUAL "HP")
    # Variante de mesure : chaque capture est remplacée par une image d'essai embarquée (RGB888 brut, 416 x 416), pour
    # mesurer e2e_us sur une scène chargée sans geste humain. Désactivée par défaut : le build normal ne change pas.
    set(DUAL_FEED_SOURCES "")
    set(DUAL_FEED_DEFINES "")
    option(DUAL_SELFTEST_FEED "HP : remplace chaque capture par l'image d'essai DUAL_SELFTEST_IMAGE (mesure)" OFF)
    set(DUAL_SELFTEST_IMAGE "" CACHE FILEPATH "Image d'essai RGB888 brute pour DUAL_SELFTEST_FEED")
    if (DUAL_SELFTEST_FEED)
        if (NOT EXISTS "${DUAL_SELFTEST_IMAGE}")
            message(FATAL_ERROR "DUAL_SELFTEST_FEED demande -DDUAL_SELFTEST_IMAGE=<fichier .rgb existant>")
        endif()
        set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS ${DUAL_SELFTEST_IMAGE})
        file(SIZE ${DUAL_SELFTEST_IMAGE} FEED_BYTES)
        file(READ ${DUAL_SELFTEST_IMAGE} FEED_HEX HEX)
        string(REGEX REPLACE "(................................)" "\\1\n" FEED_HEX "${FEED_HEX}")
        string(REGEX REPLACE "([0-9a-f][0-9a-f])" "0x\\1," FEED_HEX "${FEED_HEX}")
        file(CONFIGURE OUTPUT ${CMAKE_BINARY_DIR}/generated/dual_feed_image.cc @ONLY CONTENT
"// Image d'essai de DUAL_SELFTEST_FEED, générée par CMake. Ne pas modifier.
#include <cstdint>
extern \"C\" {
extern const uint8_t g_dual_feed_image[${FEED_BYTES}];
extern const uint32_t g_dual_feed_image_len;
const uint8_t g_dual_feed_image[${FEED_BYTES}] = {
${FEED_HEX}
};
const uint32_t g_dual_feed_image_len = ${FEED_BYTES}u;
}
")
        set(DUAL_FEED_SOURCES ${CMAKE_BINARY_DIR}/generated/dual_feed_image.cc)
        set(DUAL_FEED_DEFINES DUAL_SELFTEST_FEED=1)
        message(STATUS "Alimentation d'essai : ${DUAL_SELFTEST_IMAGE} (${FEED_BYTES} octets)")
    endif()
    # Noms des espèces pour l'affichage (REQ-022) : le HP n'embarque pas le classifieur, on en recopie la liste
    # kClasses depuis son model_io.hpp. Sans option, le LCD affiche « #<n° d'espèce> ».
    set(DUAL_SPECIES_DIR "" CACHE PATH "generated/ du classifieur (HE) : source des noms d'espèces affichés par le HP")
    set(SPECIES_LIST "")
    if (DUAL_SPECIES_DIR)
        file(READ ${DUAL_SPECIES_DIR}/model_io.hpp SPECIES_IO)
        set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS ${DUAL_SPECIES_DIR}/model_io.hpp)
        if (SPECIES_IO MATCHES "kClasses\\[[0-9]+\\] = \\{([^}]*)\\}")
            set(SPECIES_LIST "${CMAKE_MATCH_1}")
        else()
            message(FATAL_ERROR "kClasses introuvable dans ${DUAL_SPECIES_DIR}/model_io.hpp")
        endif()
    endif()
    if (NOT SPECIES_LIST)
        set(SPECIES_LIST "\"\"")   # tableau jamais vide ; un nom vide s'affiche « #<n°> »
    endif()
    file(CONFIGURE OUTPUT ${CMAKE_BINARY_DIR}/generated/dual_species_names.hpp @ONLY CONTENT
"// Noms des espèces affichés par le HP, générés par CMake (DUAL_SPECIES_DIR). Ne pas modifier.
#pragma once
constexpr const char* kDualSpeciesNames[] = {@SPECIES_LIST@};
constexpr int kDualSpeciesCount = static_cast<int>(sizeof kDualSpeciesNames / sizeof kDualSpeciesNames[0]);
")
    alif_add_runner(pipeline_dual_hp
        SOURCES ${CPP_DIR}/detector_runner/main.cpp ${CPP_DIR}/yolov10_decode/yolov10_decode.cpp ${CPP_DIR}/crop/crop.cpp dual_hp_boot.cpp
                dual_hp_publish.cpp ${DUAL_FEED_SOURCES}
        MODEL_DIR ${MODEL_DIR}
        ACTIVATION_BUF_SZ 0x00200000
        INCLUDE_DIRS ${CPP_DIR}/yolov10_decode ${CPP_DIR}/crop ${CMAKE_CURRENT_LIST_DIR} ${CMAKE_BINARY_DIR}/generated
        DEFINES DUAL_PUBLISH ${DUAL_FEED_DEFINES} DETECTION_MAX_DET=${DETECTION_MAX_DET} LCD_IMAGE_SCALE=${LCD_IMAGE_SCALE})
    set(DUAL_TARGET pipeline_dual_hp)
else()
    alif_add_runner(pipeline_dual_he
        SOURCES main_he.cpp ${CPP_DIR}/pipeline_runner/tflm_model.cpp 
        MODEL_DIR ${MODEL_DIR}
        ACTIVATION_BUF_SZ 0x00080000
        INCLUDE_DIRS ${CPP_DIR}/pipeline_runner ${CPP_DIR}/crop)
    set(DUAL_TARGET pipeline_dual_he)
endif()
dual_enable(${DUAL_TARGET})
keep_debug_enable(${DUAL_TARGET})
