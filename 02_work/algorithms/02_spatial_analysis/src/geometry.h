#pragma once
// 基础几何运算：点到线段距离、点在多边形内、点到折线距离
#include <cmath>
#include <vector>

struct Pt {
    double x = 0.0;
    double y = 0.0;
};

inline double dist(Pt a, Pt b) {
    double dx = a.x - b.x, dy = a.y - b.y;
    return std::sqrt(dx * dx + dy * dy);
}

// 点到线段的距离（投影参数 t 夹紧在 [0,1]）
inline double ptSegDist(Pt p, Pt a, Pt b) {
    double dx = b.x - a.x, dy = b.y - a.y;
    double L2 = dx * dx + dy * dy;
    double t = 0.0;
    if (L2 > 0) {
        t = ((p.x - a.x) * dx + (p.y - a.y) * dy) / L2;
        if (t < 0) t = 0;
        if (t > 1) t = 1;
    }
    double px = a.x + t * dx, py = a.y + t * dy;
    return std::hypot(p.x - px, p.y - py);
}

// 点到折线（多段）的最小距离
inline double distToParts(Pt p, const std::vector<std::vector<Pt>>& parts) {
    double best = 1e30;
    for (const auto& part : parts) {
        if (part.size() == 1) {
            double d = dist(p, part[0]);
            if (d < best) best = d;
            continue;
        }
        for (size_t i = 0; i + 1 < part.size(); ++i) {
            double d = ptSegDist(p, part[i], part[i + 1]);
            if (d < best) best = d;
        }
    }
    return best;
}

// 射线法判断点是否在环内
inline bool pointInRing(Pt p, const std::vector<Pt>& ring) {
    bool inside = false;
    size_t n = ring.size();
    if (n < 3) return false;
    for (size_t i = 0, j = n - 1; i < n; j = i++) {
        double yi = ring[i].y, yj = ring[j].y;
        double xi = ring[i].x, xj = ring[j].x;
        if (((yi > p.y) != (yj > p.y)) &&
            (p.x < (xj - xi) * (p.y - yi) / (yj - yi + 1e-12) + xi))
            inside = !inside;
    }
    return inside;
}

// 多边形（含内环）奇偶规则判断
inline bool pointInPolygon(Pt p, const std::vector<std::vector<Pt>>& rings) {
    bool in = false;
    for (const auto& ring : rings)
        if (pointInRing(p, ring)) in = !in;
    return in;
}

// 包围盒
struct Box {
    double xmin = 1e30, ymin = 1e30, xmax = -1e30, ymax = -1e30;
    void add(Pt p) {
        if (p.x < xmin) xmin = p.x;
        if (p.y < ymin) ymin = p.y;
        if (p.x > xmax) xmax = p.x;
        if (p.y > ymax) ymax = p.y;
    }
    bool intersects(double ax, double ay, double bx, double by) const {
        return !(bx < xmin || ax > xmax || by < ymin || ay > ymax);
    }
};
