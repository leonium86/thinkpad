cmake_minimum_required(VERSION 3.16)
project(kwin_active_glow LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_AUTOMOC ON)
list(APPEND CMAKE_AUTOMOC_MACRO_NAMES
    KWIN_EFFECT_FACTORY
    KWIN_EFFECT_FACTORY_SUPPORTED
    KWIN_EFFECT_FACTORY_ENABLED
    KWIN_EFFECT_FACTORY_SUPPORTED_ENABLED
)

set(QT_MAJOR_VERSION 6)
find_package(ECM REQUIRED NO_MODULE)
set(CMAKE_MODULE_PATH ${ECM_MODULE_PATH})
include(KDEInstallDirs6)

find_package(Qt6 REQUIRED COMPONENTS Core Gui OpenGL Widgets)
find_package(KF6Config REQUIRED)
find_package(KF6CoreAddons REQUIRED)
find_package(KWin REQUIRED)
find_package(epoxy REQUIRED)

add_library(kwin_active_glow MODULE activeglow.cpp)
set_target_properties(kwin_active_glow PROPERTIES PREFIX "")

target_link_libraries(kwin_active_glow PRIVATE
    KWin::kwin
    KF6::ConfigCore
    Qt6::Core
    Qt6::Gui
    epoxy::epoxy
)

install(TARGETS kwin_active_glow DESTINATION "${KDE_INSTALL_PLUGINDIR}/kwin/effects/plugins")
