// 空间统计实现
#include "stats.h"

#include <algorithm>
#include <cmath>
#include <numeric>
#include <random>

namespace {

// 二值距离带权重矩阵（不含自身、行标准化）
std::vector<std::vector<double>> buildRowStdWeights(const std::vector<Pt>& pts, double band) {
    size_t n = pts.size();
    std::vector<std::vector<double>> W(n, std::vector<double>(n, 0.0));
    for (size_t i = 0; i < n; ++i) {
        double rowSum = 0.0;
        for (size_t j = 0; j < n; ++j) {
            if (i == j) continue;
            double d = dist(pts[i], pts[j]);
            if (d <= band && d > 0) {
                W[i][j] = 1.0;
                rowSum += 1.0;
            }
        }
        if (rowSum > 0)
            for (size_t j = 0; j < n; ++j) W[i][j] /= rowSum;
    }
    return W;
}

double moranStat(const std::vector<std::vector<double>>& W, const std::vector<double>& z) {
    size_t n = z.size();
    double num = 0.0, den = 0.0, S0 = 0.0;
    for (size_t i = 0; i < n; ++i) {
        den += z[i] * z[i];
        for (size_t j = 0; j < n; ++j) {
            num += W[i][j] * z[i] * z[j];
            S0 += W[i][j];
        }
    }
    if (den <= 0 || S0 <= 0) return 0.0;
    return (double)n / S0 * num / den;
}

}  // namespace

MoranResult globalMoran(const std::vector<Pt>& pts,
                        const std::vector<double>& values,
                        double band,
                        int permutations,
                        unsigned seed) {
    MoranResult r;
    r.n = (int)pts.size();
    r.band = band;
    if (pts.size() < 3 || pts.size() != values.size()) return r;

    auto W = buildRowStdWeights(pts, band);

    double mean = std::accumulate(values.begin(), values.end(), 0.0) / values.size();
    std::vector<double> z(values.size());
    for (size_t i = 0; i < values.size(); ++i) z[i] = values[i] - mean;

    r.I = moranStat(W, z);
    r.EI = -1.0 / (r.n - 1);
    r.permutations = permutations;

    // 置换检验：打乱观测值，重建统计量分布
    std::mt19937 rng(seed);
    std::vector<double> perm = z, stats;
    stats.reserve(permutations);
    double sum = 0.0, sum2 = 0.0;
    for (int k = 0; k < permutations; ++k) {
        std::shuffle(perm.begin(), perm.end(), rng);
        double v = moranStat(W, perm);
        stats.push_back(v);
        sum += v;
        sum2 += v * v;
    }
    double pmean = sum / permutations;
    double pvar = sum2 / permutations - pmean * pmean;
    double psd = pvar > 0 ? std::sqrt(pvar) : 0.0;

    int ge = 0;
    for (double v : stats)
        if (std::fabs(v - pmean) >= std::fabs(r.I - pmean)) ++ge;

    r.pValue = (double)(ge + 1) / (permutations + 1);
    r.zScore = psd > 0 ? (r.I - pmean) / psd : 0.0;
    return r;
}

std::vector<GiResult> localGetisOrd(const std::vector<Pt>& pts,
                                    const std::vector<double>& values,
                                    double band) {
    size_t n = pts.size();
    std::vector<GiResult> out(n);
    if (n < 3) return out;

    double xbar = std::accumulate(values.begin(), values.end(), 0.0) / n;
    double s2 = 0.0;
    for (double v : values) s2 += (v - xbar) * (v - xbar);
    double S = std::sqrt(s2 / n);

    for (size_t i = 0; i < n; ++i) {
        double sumW = 0.0, sumW2 = 0.0, sumWX = 0.0;
        for (size_t j = 0; j < n; ++j) {
            double d = dist(pts[i], pts[j]);
            if (d <= band) {
                sumW += 1.0;          // 含自身（Gi* 定义）
                sumW2 += 1.0;
                sumWX += values[j];
            }
        }
        GiResult g;
        g.gi = sumWX - xbar * sumW;
        double denom = S * std::sqrt((n * sumW2 - sumW * sumW) / (double)(n - 1));
        g.z = (denom > 0) ? g.gi / denom : 0.0;
        g.p = std::erfc(std::fabs(g.z) / std::sqrt(2.0));  // 双侧 p
        double az = std::fabs(g.z);
        if (az >= 2.58) g.bin = (g.z > 0) ? 3 : -3;
        else if (az >= 1.96) g.bin = (g.z > 0) ? 2 : -2;
        else if (az >= 1.65) g.bin = (g.z > 0) ? 1 : -1;
        else g.bin = 0;
        out[i] = g;
    }
    return out;
}
