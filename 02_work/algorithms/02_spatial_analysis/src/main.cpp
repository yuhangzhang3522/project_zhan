// 校园噪声空间关联分析（C++ 实现）
//   1) 环境协变量：距最近道路距离、50 m 缓冲区建筑密度、可选绿地率
//   2) 全局 Moran's I（距离带权重 + 置换检验）
//   3) 局部 Getis-Ord Gi*（距离带权重，Z 得分与显著性分级）
#include <algorithm>
#include <cstdio>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <map>
#include <sstream>
#include <string>
#include <vector>
#include <windows.h>

#include "ascii_grid.h"
#include "csv.h"
#include "shapefile.h"
#include "stats.h"

namespace fs = std::filesystem;

struct Options {
    std::string points = "data/01_spatial_base_points.csv";
    std::string noise = "data/02_spatiotemporal_interp.csv";
    std::string roads = "data/shihu_road.shp";
    std::string buildings = "data/shihu_building.shp,data/shihu_Dorm.shp";
    std::string outDir = "outputs";
    std::string green = "";        // 可选：绿地掩膜 ASCII Grid
    double band = 250.0;           // 空间权重距离带（米）
    double buffer = 50.0;          // 建筑密度缓冲半径（米）
    double gridStep = 1.0;         // 密度采样步长（米）
    int permutations = 999;
    unsigned seed = 20261128u;
};

static std::string fmt(double v, int prec) {
    std::ostringstream ss;
    ss << std::fixed << std::setprecision(prec) << v;
    return ss.str();
}

static std::vector<std::string> splitCsv(const std::string& s) {
    std::vector<std::string> out;
    std::string cur;
    for (char c : s) {
        if (c == ',') { out.push_back(cur); cur.clear(); }
        else cur += c;
    }
    if (!cur.empty()) out.push_back(cur);
    return out;
}

struct Station {
    int id = 0;
    std::string type;   // grid / gradient
    std::string zone;
    Pt p;
};

int main(int argc, char** argv) {
    SetConsoleOutputCP(CP_UTF8);

    Options opt;
    for (int i = 1; i < argc; ++i) {
        std::string a = argv[i];
        auto next = [&](std::string& dst) { if (i + 1 < argc) dst = argv[++i]; };
        if (a == "--points") next(opt.points);
        else if (a == "--noise") next(opt.noise);
        else if (a == "--roads") next(opt.roads);
        else if (a == "--buildings") next(opt.buildings);
        else if (a == "--out") next(opt.outDir);
        else if (a == "--green") next(opt.green);
        else if (a == "--band") opt.band = std::stod(argv[++i]);
        else if (a == "--buf") opt.buffer = std::stod(argv[++i]);
        else if (a == "--grid") opt.gridStep = std::stod(argv[++i]);
        else if (a == "--perm") opt.permutations = std::stoi(argv[++i]);
        else if (a == "--seed") opt.seed = (unsigned)std::stoul(argv[++i]);
    }

    try {
        fs::create_directories(fs::path(opt.outDir) / "tables");

        // ---------- 1. 采样点 ----------
        CsvTable pt = readCsv(opt.points);
        std::vector<Station> stations;
        for (size_t r = 0; r < pt.rows.size(); ++r) {
            Station s;
            s.id = std::stoi(pt.at(r, "point_id"));
            s.type = pt.at(r, "point_type");
            s.zone = pt.at(r, "functional_zone");
            s.p.x = std::stod(pt.at(r, "utm_e"));
            s.p.y = std::stod(pt.at(r, "utm_n"));
            stations.push_back(s);
        }
        std::cout << "[1/4] 采样点 " << stations.size() << " 个" << std::endl;

        // ---------- 2. 声级（长表 -> 时段）----------
        CsvTable nz = readCsv(opt.noise);
        std::vector<std::string> periods;
        std::map<std::string, std::map<int, double>> leq;
        for (size_t r = 0; r < nz.rows.size(); ++r) {
            std::string per = nz.at(r, "period");
            int pid = std::stoi(nz.at(r, "point_id"));
            double v = std::stod(nz.at(r, "leq_energy"));
            if (leq.find(per) == leq.end()) periods.push_back(per);
            leq[per][pid] = v;
        }
        std::cout << "[2/4] 声级记录 " << nz.rows.size() << " 条，时段 " << periods.size() << " 个" << std::endl;

        // ---------- 3. 矢量 ----------
        ShapeSet roadShp = readShapefile(opt.roads, false);
        if (!roadShp.isPolyline()) throw std::runtime_error("道路图层不是线要素");
        std::vector<std::vector<Pt>> roadParts;
        for (const auto& rec : roadShp.records)
            for (const auto& part : rec.parts)
                if (part.size() >= 2) roadParts.push_back(part);

        std::vector<ShapeRecord> buildings;
        for (const auto& path : splitCsv(opt.buildings)) {
            ShapeSet shp = readShapefile(path, true);
            if (!shp.isPolygon()) throw std::runtime_error("建筑图层不是面要素: " + path);
            for (auto& rec : shp.records)
                if (!rec.parts.empty()) buildings.push_back(rec);
        }
        std::cout << "[3/4] 道路 " << roadParts.size() << " 段，建筑 " << buildings.size() << " 个面" << std::endl;

        AsciiGrid green;
        if (!opt.green.empty()) {
            green = readAsciiGrid(opt.green);
            std::cout << "       绿地栅格 " << green.ncols << "x" << green.nrows
                      << " 像元 " << green.cellsize << " m" << std::endl;
        }

        // ---------- 4. 环境协变量 ----------
        std::vector<std::vector<std::string>> envRows;
        std::vector<double> distRoad(stations.size(), 0.0);
        std::vector<double> density(stations.size(), 0.0);
        std::vector<int> nBuild(stations.size(), 0);
        std::vector<double> greenRatio(stations.size(), -1.0);

        for (size_t i = 0; i < stations.size(); ++i) {
            const Pt& c = stations[i].p;

            double dRoad = distToParts(c, roadParts);
            distRoad[i] = dRoad;

            // 缓冲区内建筑覆盖：1 m 网格采样 + 点在面内判定
            double R = opt.buffer;
            long total = 0, hit = 0;
            std::vector<char> touched(buildings.size(), 0);
            for (double dy = -R; dy <= R + 1e-9; dy += opt.gridStep) {
                for (double dx = -R; dx <= R + 1e-9; dx += opt.gridStep) {
                    if (dx * dx + dy * dy > R * R) continue;
                    ++total;
                    Pt s{c.x + dx, c.y + dy};
                    for (size_t b = 0; b < buildings.size(); ++b) {
                        if (!buildings[b].box.intersects(s.x, s.y, s.x, s.y)) continue;
                        if (pointInPolygon(s, buildings[b].parts)) { ++hit; touched[b] = 1; break; }
                    }
                }
            }
            double den = total > 0 ? (double)hit / total : 0.0;
            int nb = 0;
            for (char t : touched) nb += (t ? 1 : 0);
            density[i] = den;
            nBuild[i] = nb;

            std::vector<std::string> row = {
                std::to_string(stations[i].id), stations[i].type, stations[i].zone,
                fmt(c.x, 2), fmt(c.y, 2), fmt(dRoad, 2), fmt(den, 4), std::to_string(nb)};

            if (!green.empty()) {
                double g = green.meanInCircle(c, R, 1.0);
                greenRatio[i] = g;
                row.push_back(g < 0 ? "" : fmt(g, 4));
            }
            envRows.push_back(row);
        }

        std::vector<std::string> envHeader = {"point_id", "point_type", "functional_zone",
                                              "utm_e", "utm_n", "dist_road_m",
                                              "bldg_density_50m", "n_buildings_50m"};
        if (!green.empty()) envHeader.push_back("green_ratio_50m");
        writeCsv((fs::path(opt.outDir) / "tables" / "env_covariates.csv").string(), envHeader, envRows);

        // ---------- 5. Moran's I ----------
        std::vector<std::vector<std::string>> moranRows;
        std::map<std::string, MoranResult> moranAll, moranGrid;
        for (const auto& per : periods) {
            for (int pass = 0; pass < 2; ++pass) {
                bool gridOnly = (pass == 1);
                std::vector<Pt> pts;
                std::vector<double> vals;
                for (const auto& s : stations) {
                    if (gridOnly && s.type != "grid") continue;
                    auto it = leq[per].find(s.id);
                    if (it == leq[per].end()) continue;
                    pts.push_back(s.p);
                    vals.push_back(it->second);
                }
                MoranResult mr = globalMoran(pts, vals, opt.band, opt.permutations, opt.seed);
                if (gridOnly) moranGrid[per] = mr; else moranAll[per] = mr;
                moranRows.push_back({per, gridOnly ? "grid_only" : "all_points",
                                     std::to_string(mr.n), fmt(mr.band, 0),
                                     fmt(mr.I, 4), fmt(mr.EI, 4), fmt(mr.zScore, 3),
                                     fmt(mr.pValue, 4), std::to_string(mr.permutations)});
            }
        }
        writeCsv((fs::path(opt.outDir) / "tables" / "moran_results.csv").string(),
                 {"period", "subset", "n", "band_m", "moran_i", "expected_i", "z_score", "p_value", "permutations"},
                 moranRows);

        // ---------- 6. Gi* ----------
        std::vector<std::vector<std::string>> giRows;
        for (const auto& per : periods) {
            std::vector<Pt> pts;
            std::vector<double> vals;
            std::vector<size_t> stationIdx;
            for (size_t i = 0; i < stations.size(); ++i) {
                auto it = leq[per].find(stations[i].id);
                if (it == leq[per].end()) continue;
                pts.push_back(stations[i].p);
                vals.push_back(it->second);
                stationIdx.push_back(i);
            }
            auto gi = localGetisOrd(pts, vals, opt.band);
            for (size_t k = 0; k < gi.size(); ++k) {
                size_t si = stationIdx[k];
                giRows.push_back({per, std::to_string(stations[si].id), stations[si].zone,
                                  fmt(vals[k], 2), fmt(gi[k].gi, 4), fmt(gi[k].z, 3),
                                  fmt(gi[k].p, 4), std::to_string(gi[k].bin)});
            }
        }
        writeCsv((fs::path(opt.outDir) / "tables" / "gi_results.csv").string(),
                 {"period", "point_id", "functional_zone", "leq_energy", "gi_stat", "gi_z", "gi_p", "gi_bin"},
                 giRows);

        // ---------- 7. 控制台 + 报告 ----------
        std::ostringstream rep;
        rep << "校园噪声空间关联分析结果\n";
        rep << "==============================\n";
        rep << "采样点: " << stations.size() << "  距离带: " << opt.band << " m  "
            << "缓冲半径: " << opt.buffer << " m  置换次数: " << opt.permutations << "\n\n";

        rep << "【环境协变量】\n";
        rep << "  距最近道路 (m): 最小 " << fmt(*std::min_element(distRoad.begin(), distRoad.end()), 1)
            << "  最大 " << fmt(*std::max_element(distRoad.begin(), distRoad.end()), 1) << "\n";
        double avgDen = 0;
        for (double d : density) avgDen += d;
        avgDen /= (double)density.size();
        rep << "  建筑密度(50m): 平均 " << fmt(avgDen, 3)
            << "  最大 " << fmt(*std::max_element(density.begin(), density.end()), 3) << "\n";
        if (!green.empty()) {
            double ag = 0; int c = 0;
            for (double g : greenRatio) if (g >= 0) { ag += g; ++c; }
            if (c) rep << "  绿地率(50m): 平均 " << fmt(ag / c, 3) << "\n";
        }

        rep << "\n【全局 Moran's I】\n";
        rep << "  时段      子集          n   Moran's I     Z       p\n";
        for (const auto& per : periods) {
            const MoranResult& a = moranAll[per];
            const MoranResult& g = moranGrid[per];
            rep << "  " << std::left << std::setw(10) << per << std::setw(14) << "all_points"
                << std::setw(5) << a.n << std::right << "  " << fmt(a.I, 4) << "   "
                << fmt(a.zScore, 3) << "   " << fmt(a.pValue, 4) << "\n";
            rep << "  " << std::left << std::setw(10) << "" << std::setw(14) << "grid_only"
                << std::setw(5) << g.n << std::right << "  " << fmt(g.I, 4) << "   "
                << fmt(g.zScore, 3) << "   " << fmt(g.pValue, 4) << "\n";
        }

        rep << "\n【Gi* 冷热点统计】\n";
        for (const auto& per : periods) {
            int h99 = 0, h95 = 0, h90 = 0, c90 = 0, c95 = 0, c99 = 0, ns = 0;
            for (const auto& row : giRows) {
                if (row[0] != per) continue;
                int bin = std::stoi(row[7]);
                if (bin == 3) ++h99; else if (bin == 2) ++h95; else if (bin == 1) ++h90;
                else if (bin == -1) ++c90; else if (bin == -2) ++c95; else if (bin == -3) ++c99;
                else ++ns;
            }
            rep << "  " << per << ": 热 99%=" << h99 << " 95%=" << h95 << " 90%=" << h90
                << " | 冷 90%=" << c90 << " 95%=" << c95 << " 99%=" << c99
                << " | 不显著=" << ns << "\n";
        }

        std::string repStr = rep.str();
        std::cout << "\n" << repStr << std::endl;
        std::ofstream rf((fs::path(opt.outDir) / "report.txt").string());
        rf << repStr;

        std::cout << "输出目录: " << opt.outDir << "\\tables\\" << std::endl;
    } catch (const std::exception& e) {
        std::cerr << "错误: " << e.what() << std::endl;
        return 1;
    }
    return 0;
}
