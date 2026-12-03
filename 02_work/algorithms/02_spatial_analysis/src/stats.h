#pragma once
// 空间统计核心：全局 Moran's I（含置换检验）、局部 Getis-Ord Gi*
#include <vector>
#include "geometry.h"

struct MoranResult {
    int n = 0;
    double band = 0.0;
    double I = 0.0;        // 实测统计量
    double EI = 0.0;       // 随机分布下的期望 -1/(n-1)
    double zScore = 0.0;   // 置换分布下的 Z 值
    double pValue = 1.0;   // 双侧 p（置换法）
    int permutations = 0;
};

struct GiResult {
    double gi = 0.0;   // Gi* 统计量（未标准化）
    double z = 0.0;    // 标准化 Z 得分
    double p = 1.0;    // 双侧 p（正态近似）
    int bin = 0;       // -3..3：±3=99%，±2=95%，±1=90%，0=不显著
};

// 全局 Moran's I：距离带二值权重 + 行标准化，置换检验
MoranResult globalMoran(const std::vector<Pt>& pts,
                        const std::vector<double>& values,
                        double band,
                        int permutations = 999,
                        unsigned seed = 20261128u);

// 局部 Getis-Ord Gi*：距离带二值权重（含自身），输出每点 Z / p / 分级
std::vector<GiResult> localGetisOrd(const std::vector<Pt>& pts,
                                    const std::vector<double>& values,
                                    double band);
