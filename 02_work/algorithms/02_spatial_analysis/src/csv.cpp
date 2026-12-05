// CSV 读写实现（无第三方依赖）
#include "csv.h"

#include <fstream>
#include <sstream>
#include <stdexcept>
#include <windows.h>

std::wstring toWide(const std::string& utf8) {
    if (utf8.empty()) return std::wstring();
    int n = MultiByteToWideChar(CP_UTF8, 0, utf8.c_str(), (int)utf8.size(), nullptr, 0);
    std::wstring w(n, L'\0');
    MultiByteToWideChar(CP_UTF8, 0, utf8.c_str(), (int)utf8.size(), &w[0], n);
    return w;
}

// 读整个文件为字符串（二进制读，之后自己处理换行）
static std::string readAll(const std::string& path) {
    // 优先用宽字符路径，兼容中文目录
    std::ifstream in(toWide(path).c_str(), std::ios::binary);
    if (!in) throw std::runtime_error("无法打开文件: " + path);
    std::ostringstream ss;
    ss << in.rdbuf();
    return ss.str();
}

// 解析一行，支持 "a,b" 引号内逗号、"" 转义
static std::vector<std::string> parseLine(const std::string& line) {
    std::vector<std::string> out;
    std::string cur;
    bool inQuote = false;
    for (size_t i = 0; i < line.size(); ++i) {
        char c = line[i];
        if (inQuote) {
            if (c == '"') {
                if (i + 1 < line.size() && line[i + 1] == '"') { cur += '"'; ++i; }
                else inQuote = false;
            } else cur += c;
        } else {
            if (c == '"') inQuote = true;
            else if (c == ',') { out.push_back(cur); cur.clear(); }
            else cur += c;
        }
    }
    out.push_back(cur);
    return out;
}

CsvTable readCsv(const std::string& path) {
    std::string text = readAll(path);

    // 去 UTF-8 BOM
    if (text.size() >= 3 && (unsigned char)text[0] == 0xEF &&
        (unsigned char)text[1] == 0xBB && (unsigned char)text[2] == 0xBF)
        text.erase(0, 3);

    CsvTable t;
    std::string line;
    bool first = true;
    for (size_t i = 0; i <= text.size(); ++i) {
        bool eol = (i == text.size()) || text[i] == '\n';
        if (i < text.size() && !eol) {
            if (text[i] != '\r') line += text[i];
        }
        if (eol) {
            if (!line.empty()) {
                auto f = parseLine(line);
                if (first) { t.header = f; first = false; }
                else if (f.size() > 1 || !f[0].empty()) t.rows.push_back(f);
            }
            line.clear();
        }
    }
    return t;
}

void writeCsv(const std::string& path,
              const std::vector<std::string>& header,
              const std::vector<std::vector<std::string>>& rows) {
    std::ofstream out(toWide(path).c_str(), std::ios::binary);
    if (!out) throw std::runtime_error("无法写入文件: " + path);
    out << "\xEF\xBB\xBF";  // 带 BOM，Excel 打开中文不乱码
    for (size_t i = 0; i < header.size(); ++i) {
        out << header[i];
        if (i + 1 < header.size()) out << ',';
    }
    out << "\r\n";
    for (const auto& r : rows) {
        for (size_t i = 0; i < r.size(); ++i) {
            bool needQuote = r[i].find_first_of(",\"\r\n") != std::string::npos;
            if (needQuote) out << '"';
            out << r[i];
            if (needQuote) out << '"';
            if (i + 1 < r.size()) out << ',';
        }
        out << "\r\n";
    }
}

int CsvTable::indexOf(const std::string& name) const {
    for (size_t i = 0; i < header.size(); ++i)
        if (header[i] == name) return (int)i;
    return -1;
}

std::string CsvTable::at(size_t row, int col) const {
    if (col < 0 || row >= rows.size()) return "";
    if ((size_t)col >= rows[row].size()) return "";
    return rows[row][col];
}

std::string CsvTable::at(size_t row, const std::string& colName) const {
    return at(row, indexOf(colName));
}
