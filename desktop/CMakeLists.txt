cmake_minimum_required(VERSION 3.21)

project(SmartChemistryLab VERSION 2.0.0 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_AUTOMOC ON)

find_package(Qt6 REQUIRED COMPONENTS Core Gui Quick QuickControls2 Quick3D)

qt_standard_project_setup(REQUIRES 6.8)

# ---------------------------------------------------------------------------
# C++ host sources
# ---------------------------------------------------------------------------
set(APP_SOURCES
    src/main.cpp
    src/engine_client.h
    src/engine_client.cpp
    src/app_bridge.h
    src/app_bridge.cpp
)

# ---------------------------------------------------------------------------
# QML module: SmartChemistryLab (Theme singleton + components + pages)
# ---------------------------------------------------------------------------
set(QML_FILES
    qml/Main.qml
    qml/Theme.qml
    qml/components/AppButton.qml
    qml/components/AppTextField.qml
    qml/components/AppComboBox.qml
    qml/components/AppSlider.qml
    qml/components/AppSwitch.qml
    qml/components/AppCard.qml
    qml/components/AppIcon.qml
    qml/components/AppDialog.qml
    qml/components/Toast.qml
    qml/components/MarkdownView.qml
    qml/components/ChatBubble.qml
    qml/components/StatCard.qml
    qml/components/SectionCard.qml
    qml/charts/TitrationChart.qml
    qml/views3d/LabScene3D.qml
    qml/views3d/MoleculeScene3D.qml
    qml/pages/DashboardPage.qml
    qml/pages/LabPage.qml
    qml/pages/PubChemPage.qml
    qml/pages/MaterialsPage.qml
    qml/pages/MoleculePage.qml
    qml/pages/AssistantPage.qml
    qml/pages/HistoryPage.qml
    qml/pages/ReportsPage.qml
    qml/pages/SettingsPage.qml
)

qt_add_executable(SmartChemistryLab ${APP_SOURCES})

# Theme.qml is a `pragma Singleton` file; mark it explicitly so the generated
# qmldir declares it as a singleton. Auto-detection proved unreliable in this
# build, leaving `Theme` resolving to the bare type object (all of its
# properties undefined at runtime).
set_source_files_properties(qml/Theme.qml PROPERTIES QT_QML_SINGLETON_TYPE TRUE)

qt_add_qml_module(SmartChemistryLab
    URI SmartChemistryLab
    VERSION 1.0
    QML_FILES ${QML_FILES}
    RESOURCE_PREFIX "/qt/qml"
)

target_link_libraries(SmartChemistryLab
    PRIVATE
        Qt6::Core
        Qt6::Gui
        Qt6::Quick
        Qt6::QuickControls2
        Qt6::Quick3D
)

set_target_properties(SmartChemistryLab PROPERTIES
    MACOSX_BUNDLE TRUE
    WIN32_EXECUTABLE TRUE
    RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/bin"
    LIBRARY_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/bin"
    ARCHIVE_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/lib"
)

# ---------------------------------------------------------------------------
# Bundled fonts (Vazirmatn, SIL OFL-1.1) via Qt resources.
# main.cpp registers them with QFontDatabase::addApplicationFont().
# ---------------------------------------------------------------------------
qt_add_resources(SmartChemistryLab fonts
    PREFIX "/fonts"
    BASE "${CMAKE_CURRENT_SOURCE_DIR}/../assets/fonts"
    FILES
        "${CMAKE_CURRENT_SOURCE_DIR}/../assets/fonts/Vazirmatn-Regular.ttf"
        "${CMAKE_CURRENT_SOURCE_DIR}/../assets/fonts/Vazirmatn-Medium.ttf"
        "${CMAKE_CURRENT_SOURCE_DIR}/../assets/fonts/Vazirmatn-SemiBold.ttf"
        "${CMAKE_CURRENT_SOURCE_DIR}/../assets/fonts/Vazirmatn-Bold.ttf"
        "${CMAKE_CURRENT_SOURCE_DIR}/../assets/fonts/OFL.txt"
)

include(GNUInstallDirs)
install(TARGETS SmartChemistryLab
    BUNDLE DESTINATION .
    LIBRARY DESTINATION ${CMAKE_INSTALL_LIBDIR}
    RUNTIME DESTINATION ${CMAKE_INSTALL_BINDIR}
)

# Platform deployment script (windeployqt on Windows, macdeployqt on macOS,
# linuxdeployqt when available on Linux).
qt_generate_deploy_qml_app_script(
    TARGET SmartChemistryLab
    OUTPUT_SCRIPT deploy_script
    NO_TRANSLATIONS
)
install(SCRIPT ${deploy_script})
