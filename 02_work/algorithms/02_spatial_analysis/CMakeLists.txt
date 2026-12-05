cmake_minimum_required(VERSION 3.15)
project(noise_spatial_analysis CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

if (MSVC)
    # 源码含中文注释，必须按 UTF-8 解析
    add_compile_options(/utf-8 /O2 /W3)
endif()

add_executable(noise_analysis
    src/main.cpp
    src/csv.cpp
    src/shapefile.cpp
    src/stats.cpp
    src/ascii_grid.cpp
)
