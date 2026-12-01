#pragma once
#include <array>
#include <cmath>

namespace smoke {

struct Aabb {
    float minX = 0.f, minY = 0.f, minZ = 0.f;
    float maxX = 0.f, maxY = 0.f, maxZ = 0.f;
};

// 视锥：6 个平面（左、右、下、上、近、远），从视图投影矩阵提出（Gribb-Hartmann 提取法）。
class Frustum {
public:
    // 列主序 4x4：m[col*4 + row]
    void setFromViewProjection(const float* m) {
        const Plane r0 = row(m, 0);
        const Plane r1 = row(m, 1);
        const Plane r2 = row(m, 2);
        const Plane r3 = row(m, 3);
        planes_[0] = normalize(add(r3, r0));   // left  = w + x
        planes_[1] = normalize(sub(r3, r0));   // right = w - x
        planes_[2] = normalize(add(r3, r1));   // bottom = w + y
        planes_[3] = normalize(sub(r3, r1));   // top = w - y
        planes_[4] = normalize(add(r3, r2));   // near = w + z
        planes_[5] = normalize(sub(r3, r2));   // far = w - z
    }

    // AABB 与视锥是否相交：逐平面做"正顶点"测试——
    // 取 AABB 在该平面法线方向上最靠外的顶点，它都在平面背面就整盒在外面，可以剔除。
    bool intersects(const Aabb& box) const {
        for (const Plane& p : planes_) {
            const float px = p.nx > 0.f ? box.maxX : box.minX;
            const float py = p.ny > 0.f ? box.maxY : box.minY;
            const float pz = p.nz > 0.f ? box.maxZ : box.minZ;
            if (p.nx * px + p.ny * py + p.nz * pz + p.d < 0.f) {
                return false;
            }
        }
        return true;
    }

private:
    struct Plane {
        float nx = 0.f, ny = 0.f, nz = 0.f, d = 0.f;
    };

    static Plane row(const float* m, int r) {
        return Plane{m[0 * 4 + r], m[1 * 4 + r], m[2 * 4 + r], m[3 * 4 + r]};
    }
    static Plane add(const Plane& a, const Plane& b) {
        return Plane{a.nx + b.nx, a.ny + b.ny, a.nz + b.nz, a.d + b.d};
    }
    static Plane sub(const Plane& a, const Plane& b) {
        return Plane{a.nx - b.nx, a.ny - b.ny, a.nz - b.nz, a.d - b.d};
    }
    static Plane normalize(Plane p) {
        const float len = std::sqrt(p.nx * p.nx + p.ny * p.ny + p.nz * p.nz);
        if (len > 1e-8f) {
            p.nx /= len;
            p.ny /= len;
            p.nz /= len;
            p.d /= len;
        }
        return p;
    }

    std::array<Plane, 6> planes_{};
};

}  // namespace smoke
