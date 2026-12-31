# SDK simulé (voir ../LISEZMOI.md) : même point d'entrée que celui du SDK du porteur, dont on garde le compilateur et
# les options.
get_filename_component(ALIF_SDK_REEL_DEFAUT
    "${CMAKE_CURRENT_LIST_DIR}/../../../../external/organisateur/alif_aidge_sdk" ABSOLUTE)
set(ALIF_SDK_REEL "${ALIF_SDK_REEL_DEFAUT}" CACHE PATH "SDK du porteur : sources réutilisées telles quelles")
include(${ALIF_SDK_REEL}/cmake/alif_toolchain.cmake)
