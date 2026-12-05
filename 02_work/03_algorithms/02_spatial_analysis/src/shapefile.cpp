// Shapefile（.shp + 同名 .dbf）读取实现
#include "shapefile.h"
#include "csv.h"

#include <cstdint>
#include <cstring>
#include <fstream>
#include <stdexcept>
#include <windows.h>

namespace {

int32_t rdI32LE(const unsigned char* p) {
    int32_t v;
    std::memcpy(&v, p, 4);
    return v;
}
int32_t rdI32BE(const unsigned char* p) {
    return (int32_t)((p[0] << 24) | (p[1] << 16) | (p[2] << 8) | p[3]);
}
double rdF64LE(const unsigned char* p) {
    double v;
    std::memcpy(&v, p, 8);
    return v;
}

// DBF 文本字段可能是 UTF-8 也可能是 GBK，这里做一次判定后统一转 UTF-8
bool isValidUtf8(const std::string& s) {
    int need = 0;
    for (unsigned char c : s) {
        if (need == 0) {
            if (c < 0x80) continue;
            else if ((c & 0xE0) == 0xC0) need = 1;
            else if ((c & 0xF0) == 0xE0) need = 2;
            else if ((c & 0xF8) == 0xF0) need = 3;
            else return false;
        } else {
            if ((c & 0xC0) != 0x80) return false;
            --need;
        }
    }
    return need == 0;
}

std::string gbkToUtf8(const std::string& s) {
    int n = MultiByteToWideChar(936, 0, s.c_str(), (int)s.size(), nullptr, 0);
    std::wstring w(n, L'\0');
    MultiByteToWideChar(936, 0, s.c_str(), (int)s.size(), &w[0], n);
    int m = WideCharToMultiByte(CP_UTF8, 0, w.c_str(), (int)w.size(), nullptr, 0, nullptr, nullptr);
    std::string out(m, '\0');
    WideCharToMultiByte(CP_UTF8, 0, w.c_str(), (int)w.size(), &out[0], m, nullptr, nullptr);
    return out;
}

std::string normalize(const std::string& s) {
    std::string t = s;
    while (!t.empty() && (t.back() == ' ' || t.back() == '\0')) t.pop_back();
    return isValidUtf8(t) ? t : gbkToUtf8(t);
}

std::string readBinary(const std::string& path) {
    std::ifstream in(toWide(path).c_str(), std::ios::binary);
    if (!in) throw std::runtime_error("无法打开: " + path);
    return std::string((std::istreambuf_iterator<char>(in)), std::istreambuf_iterator<char>());
}

// 读取同名 .dbf 的 name 字段
std::vector<std::string> readDbfNames(const std::string& dbfPath) {
    std::vector<std::string> result;
    std::string buf;
    try {
        buf = readBinary(dbfPath);
    } catch (...) {
        return result;
    }
    if (buf.size() < 32) return result;

    uint32_t nrec;
    uint16_t hlen, rlen;
    std::memcpy(&nrec, &buf[4], 4);
    std::memcpy(&hlen, &buf[8], 2);
    std::memcpy(&rlen, &buf[10], 2);

    struct Fld { std::string name; char type; int len; int offset; };
    std::vector<Fld> flds;
    int off = 1;  // 跳过删除标记
    for (size_t i = 32; i + 32 <= buf.size() && (unsigned char)buf[i] != 0x0D; i += 32) {
        std::string nm(buf.data() + i, strnlen(buf.data() + i, 11));
        Fld f{nm, buf[i + 11], (int)(unsigned char)buf[i + 16], off};
        flds.push_back(f);
        off += f.len;
    }
    int nameIdx = -1;
    for (size_t i = 0; i < flds.size(); ++i) {
        std::string low = flds[i].name;
        for (auto& c : low) c = (char)tolower((unsigned char)c);
        if (low == "name") { nameIdx = (int)i; break; }
    }
    if (nameIdx < 0) return result;

    size_t pos = hlen;
    for (uint32_t r = 0; r < nrec && pos + rlen <= buf.size(); ++r, pos += rlen) {
        if (buf[pos] == '*') { result.push_back(""); continue; }  // 已删除记录
        const Fld& f = flds[nameIdx];
        result.push_back(normalize(buf.substr(pos + f.offset, f.len)));
    }
    return result;
}

}  // namespace

ShapeSet readShapefile(const std::string& shpPath, bool readNameField) {
    std::string buf = readBinary(shpPath);
    if (buf.size() < 100) throw std::runtime_error("SHP 文件太小: " + shpPath);

    ShapeSet out;
    out.shapeType = rdI32LE((const unsigned char*)buf.data() + 32);

    // 同名 dbf
    std::vector<std::string> names;
    if (readNameField) {
        std::string dbf = shpPath;
        size_t dot = dbf.find_last_of('.');
        if (dot != std::string::npos) dbf = dbf.substr(0, dot);
        dbf += ".dbf";
        names = readDbfNames(dbf);
    }

    size_t pos = 100;
    int recIdx = 0;
    while (pos + 8 <= buf.size()) {
        int32_t contentLen = rdI32BE((const unsigned char*)buf.data() + pos + 4) * 2;
        pos += 8;
        if (contentLen <= 0 || pos + contentLen > buf.size()) break;

        const unsigned char* c = (const unsigned char*)buf.data() + pos;
        int type = rdI32LE(c);

        ShapeRecord rec;
        rec.shapeType = type;
        if (type == 0) {  // Null shape
            pos += contentLen;
            ++recIdx;
            continue;
        }
        // 线/面：bbox(32) + numParts(4) + numPoints(4) + parts + points
        if (type == 3 || type == 5 || type == 13 || type == 15 || type == 23 || type == 25) {
            int32_t numParts = rdI32LE(c + 36);
            int32_t numPoints = rdI32LE(c + 40);
            if (numParts < 0 || numPoints < 0) { pos += contentLen; ++recIdx; continue; }
            size_t pOff = 44;
            std::vector<int32_t> parts(numParts);
            for (int32_t i = 0; i < numParts; ++i, pOff += 4)
                parts[i] = rdI32LE(c + pOff);
            std::vector<Pt> pts(numPoints);
            for (int32_t i = 0; i < numPoints; ++i, pOff += 16) {
                pts[i].x = rdF64LE(c + pOff);
                pts[i].y = rdF64LE(c + pOff + 8);
            }
            for (int32_t i = 0; i < numParts; ++i) {
                int32_t s = parts[i];
                int32_t e = (i + 1 < numParts) ? parts[i + 1] : numPoints;
                if (s < 0 || e > numPoints || s >= e) continue;
                std::vector<Pt> part(pts.begin() + s, pts.begin() + e);
                for (const auto& p : part) rec.box.add(p);
                rec.parts.push_back(std::move(part));
            }
        }
        if ((int)names.size() > recIdx) rec.name = names[recIdx];
        out.records.push_back(std::move(rec));
        pos += contentLen;
        ++recIdx;
    }
    return out;
}
