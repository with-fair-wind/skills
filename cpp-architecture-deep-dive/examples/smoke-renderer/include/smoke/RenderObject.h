#pragma once
#include <cstdint>

namespace smoke {

// 渲染层：参与排序键的高位，决定绘制先后的大类。
enum class Layer : std::uint32_t {
    Background = 0,
    World = 1,
    Overlay = 2,
};

// 渲染对象的稳定句柄：index 指向对象池槽位，generation 是该槽位的"版本号"。
// 对象删除时 generation 加一，旧句柄再用就会对不上，从而识别"句柄已过期"。
struct RenderObject {
    struct Handle {
        std::uint32_t index = 0;
        std::uint32_t generation = 0;

        bool valid() const { return generation != 0; }
    };
};

}  // namespace smoke
