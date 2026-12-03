#pragma once
// ESRI Shapefile 读取（仅支持 Polyline / Polygon，Z/M 数据自动忽略）
#include <string>
#include <vector>
#include "geometry.h"

struct ShapeRecord {
    int shapeType = 0;                      // 3=线 5=面 13=线Z 15=面Z 23=线M 25=面M
    std::vector<std::vector<Pt>> parts;     // 每段环/线的点序列
    std::string name;                       // 可选：DBF 里的 name 字段
    Box box;
};

struct ShapeSet {
    int shapeType = 0;
    std::vector<ShapeRecord> records;
    bool isPolygon() const { return shapeType == 5 || shapeType == 15 || shapeType == 25; }
    bool isPolyline() const { return shapeType == 3 || shapeType == 13 || shapeType == 23; }
};

ShapeSet readShapefile(const std::string& shpPath, bool readNameField = true);
