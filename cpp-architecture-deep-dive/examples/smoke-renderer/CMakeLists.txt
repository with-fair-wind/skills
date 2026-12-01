cmake_minimum_required(VERSION 3.16)
project(smoke_renderer CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

add_library(smoke_renderer STATIC
    src/Renderer.cpp
    src/OpenGLBackend.cpp
    src/RenderQueue.cpp
    src/RenderThread.cpp
)

target_include_directories(smoke_renderer PUBLIC ${CMAKE_CURRENT_SOURCE_DIR}/include)
target_include_directories(smoke_renderer PRIVATE ${CMAKE_CURRENT_SOURCE_DIR}/src)

find_package(Threads REQUIRED)
target_link_libraries(smoke_renderer PUBLIC Threads::Threads)
