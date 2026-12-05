#pragma once
// ESRI ASCII Grid（.asc）读取：用于可选的绿地率因子
// 生成方式：ArcGIS 栅格转 ASCII，或用 栅格计算器 输出 0/1 绿地掩膜
#include <string>
#include <vector>
#include "geometry.h"

struct AsciiGrid {
    int ncols = 0, nrows = 0;
    double xll = 0.0, yll = 0.0, cellsize = 1.0, nodata = -9999.0;
    std::vector<double> v;
    bool empty() const { return v.empty(); }
    // 最近像元取值；越界或 NODATA 返回 false
    bool sample(Pt p, double& out) const;
    // 圆形缓冲内平均（跳过 NODATA）
    double meanInCircle(Pt center, double radius, double step = 1.0) const;
};

AsciiGrid readAsciiGrid(const std::string& path);
