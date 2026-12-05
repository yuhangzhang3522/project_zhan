// ESRI ASCII Grid 读取与采样
#include "ascii_grid.h"
#include "csv.h"

#include <cmath>
#include <fstream>
#include <sstream>
#include <stdexcept>

bool AsciiGrid::sample(Pt p, double& out) const {
    if (empty()) return false;
    int col = (int)std::floor((p.x - xll) / cellsize);
    // 栅格行从北往南，yll 是最南边
    int row = nrows - 1 - (int)std::floor((p.y - yll) / cellsize);
    if (col < 0 || col >= ncols || row < 0 || row >= nrows) return false;
    double val = v[(size_t)row * ncols + col];
    if (std::fabs(val - nodata) < 1e-6) return false;
    out = val;
    return true;
}

double AsciiGrid::meanInCircle(Pt center, double radius, double step) const {
    if (empty()) return -1.0;
    double sum = 0.0;
    long cnt = 0;
    for (double dy = -radius; dy <= radius + 1e-9; dy += step) {
        for (double dx = -radius; dx <= radius + 1e-9; dx += step) {
            if (dx * dx + dy * dy > radius * radius) continue;
            double val;
            if (sample(Pt{center.x + dx, center.y + dy}, val)) {
                sum += val;
                ++cnt;
            }
        }
    }
    return cnt > 0 ? sum / cnt : -1.0;
}

AsciiGrid readAsciiGrid(const std::string& path) {
    std::ifstream in(toWide(path).c_str(), std::ios::binary);
    if (!in) throw std::runtime_error("无法打开 ASCII Grid: " + path);

    AsciiGrid g;
    std::string key;
    // 头 6 行（顺序不固定，按 key 匹配）
    for (int i = 0; i < 6; ++i) {
        if (!(in >> key)) throw std::runtime_error("ASCII Grid 头部不完整: " + path);
        std::string low = key;
        for (auto& c : low) c = (char)tolower((unsigned char)c);
        if (low == "ncols") in >> g.ncols;
        else if (low == "nrows") in >> g.nrows;
        else if (low == "xllcorner" || low == "xllcenter") in >> g.xll;
        else if (low == "yllcorner" || low == "yllcenter") in >> g.yll;
        else if (low == "cellsize") in >> g.cellsize;
        else if (low == "nodata_value") in >> g.nodata;
    }
    g.v.resize((size_t)g.ncols * g.nrows);
    for (size_t i = 0; i < g.v.size(); ++i) {
        if (!(in >> g.v[i])) throw std::runtime_error("ASCII Grid 数据行数不足: " + path);
    }
    return g;
}
