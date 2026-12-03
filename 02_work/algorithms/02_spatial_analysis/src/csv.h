#pragma once
// 极简 CSV 读写：支持 UTF-8 BOM、CRLF、引号包裹字段
#include <string>
#include <vector>

struct CsvTable {
    std::vector<std::string> header;
    std::vector<std::vector<std::string>> rows;

    int indexOf(const std::string& name) const;
    // 安全取值：越界或行缺列时返回空串
    std::string at(size_t row, int col) const;
    std::string at(size_t row, const std::string& colName) const;
};

CsvTable readCsv(const std::string& path);

void writeCsv(const std::string& path,
              const std::vector<std::string>& header,
              const std::vector<std::vector<std::string>>& rows);

// 把 UTF-8 的 std::string 转成 std::wstring（Windows 下打开中文路径用）
std::wstring toWide(const std::string& utf8);
