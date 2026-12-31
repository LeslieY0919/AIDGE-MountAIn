# SDK simulé (voir ../LISEZMOI.md) : alif_add_runner() avec la même signature que celle du SDK du porteur. Les sources
# de l'application sont les vraies ; la caméra, le LCD, le NPU, TFLM et le Secure Enclave sont remplacés par source/*.
set(ALIF_SUBSYSTEM "HP" CACHE STRING "Cœur à construire : HP ou HE")
set(CMSIS_SRC_PATH "${ALIF_SDK_REEL}/third_party/cmsis-6" CACHE PATH "CMSIS 6 (CMSIS/Core/Include)")
get_filename_component(SIMU_DIR "${CMAKE_CURRENT_LIST_DIR}/.." ABSOLUTE)

function(alif_add_runner TARGET)
    cmake_parse_arguments(ARG "" "MODEL_DIR;ACTIVATION_BUF_SZ" "SOURCES;DEFINES;INCLUDE_DIRS" ${ARGN})
    if (NOT EXISTS ${CMSIS_SRC_PATH}/CMSIS/Core/Include/core_cm55.h)
        message(FATAL_ERROR
            "CMSIS_SRC_PATH = ${CMSIS_SRC_PATH} : core_cm55.h introuvable (option -DCMSIS_SRC_PATH=<cmsis-6>)")
    endif()
    set(CMAKE_C_STANDARD 11)
    set(CMAKE_CXX_STANDARD 17)
    set(CMAKE_CXX_STANDARD_REQUIRED ON)
    if (NOT CMAKE_BUILD_TYPE)
        set(CMAKE_BUILD_TYPE Release CACHE STRING "Build type" FORCE)
    endif()
    # Mêmes définitions que le SDK du porteur
    add_compile_definitions(RTSS_${ALIF_SUBSYSTEM} ALIF_SUBSYSTEM_NAME="${ALIF_SUBSYSTEM}"
                            LCD_ROTATE_180=1 LCD_MIRROR=1 CAMERA_FLIP_VERTICAL=0)
    set(RUNTIME ${ALIF_SDK_REEL}/runtime)
    set(SIMU_SOURCES demarrage.c plateforme.c npu_simule.cpp)
    set(REELLES image_convert.cpp)
    if (ALIF_SUBSYSTEM STREQUAL "HP")
        list(APPEND SIMU_SOURCES carte_hp.cpp)
        list(APPEND REELLES model_runner.cpp display_draw.cpp)
    endif()
    list(TRANSFORM SIMU_SOURCES PREPEND ${SIMU_DIR}/source/)
    list(TRANSFORM REELLES PREPEND ${RUNTIME}/)
    add_executable(${TARGET} ${ARG_SOURCES} ${ARG_MODEL_DIR}/model_data.cc ${SIMU_SOURCES} ${REELLES})
    target_include_directories(${TARGET} PRIVATE ${ARG_MODEL_DIR} ${ARG_INCLUDE_DIRS} ${SIMU_DIR}/include
                               ${SIMU_DIR}/source ${RUNTIME} ${CMSIS_SRC_PATH}/CMSIS/Core/Include)
    target_compile_definitions(${TARGET} PRIVATE ACTIVATION_BUF_SZ=${ARG_ACTIVATION_BUF_SZ} ${ARG_DEFINES})
    set_target_properties(${TARGET} PROPERTIES SUFFIX ".axf")
    if (ALIF_SUBSYSTEM STREQUAL "HP")
        # Contrôle de chaque résultat, et reset du seul HP confié au banc (carte_hp.cpp)
        target_link_options(${TARGET} PRIVATE "LINKER:--wrap=_Z14dual_run_chainPhPKvP9DualChain"
                            "LINKER:--wrap=dual_hp_defaut_reset")
    endif()

    # Script d'édition de liens préparé par le préprocesseur C, comme dans le SDK : dual.cmake remplace sa source
    set(LINKER_SCRIPT ${SIMU_DIR}/linker/AE722F80F55D5-RTSS-${ALIF_SUBSYSTEM}.ld)
    add_library(${TARGET}_linkerfile OBJECT ${LINKER_SCRIPT})
    set_source_files_properties(${LINKER_SCRIPT} PROPERTIES LANGUAGE C)
    target_compile_options(${TARGET}_linkerfile PRIVATE -E -P -xc)
    target_include_directories(${TARGET}_linkerfile PRIVATE ${SIMU_DIR}/linker)
    add_dependencies(${TARGET} ${TARGET}_linkerfile)
    target_link_options(${TARGET} PRIVATE -nostartfiles --specs=nosys.specs -T $<TARGET_OBJECTS:${TARGET}_linkerfile>
                        "SHELL:-Xlinker -Map=${CMAKE_BINARY_DIR}/${TARGET}.map")
    set_target_properties(${TARGET} PROPERTIES LINK_DEPENDS $<TARGET_OBJECTS:${TARGET}_linkerfile>)
    add_custom_command(TARGET ${TARGET} POST_BUILD
        COMMAND ${CMAKE_OBJCOPY} -O binary --only-section "*.at_mram" $<TARGET_FILE:${TARGET}>
                ${CMAKE_BINARY_DIR}/${TARGET}.mram.bin)
endfunction()
