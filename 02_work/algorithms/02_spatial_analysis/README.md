# 校园噪声空间关联分析（C++ 实现）

苏州科技大学《GIS 算法基础》期末大作业 —— **模块 2：校园矢量与空间关联分析**。
纯 C++17 实现，无第三方依赖，读取 Shapefile 与 CSV，计算环境协变量、全局
Moran's I 与局部 Getis-Ord Gi*。

## 一、功能

| 序号 | 功能 | 方法 | 输出 |
|---|---|---|---|
| 1 | 距最近道路距离 | 点到折线（逐线段投影）最小距离 | `dist_road_m` |
| 2 | 50 m 缓冲区建筑密度 | 1 m 网格采样 + 射线法点在面内判定，覆盖率 = 命中采样点数 / 总采样点数 | `bldg_density_50m`、`n_buildings_50m` |
| 3 | 50 m 缓冲区绿地率（可选） | 对绿地掩膜 ASCII Grid 在圆内取平均 | `green_ratio_50m` |
| 4 | 全局 Moran's I | 距离带二值权重 + 行标准化，999 次置换检验求 Z 与 p | `moran_results.csv` |
| 5 | 局部 Getis-Ord Gi* | 距离带二值权重（含自身），Z 得分 + 正态近似 p + 显著性分级 | `gi_results.csv` |

## 二、编译

需要 Visual Studio 2019（或更高）与 CMake ≥ 3.15。

**方式一：一键脚本（推荐）**

```bat
build.bat
```

脚本自动调用 `vcvars64.bat`，用 `cl` 编译出 `noise_analysis.exe`。
若 VS 不在 `D:\vs`，用记事本改 `build.bat` 第一段的 `VCVARS` 路径。

**方式二：CMake**

```bat
cmake -B build -S .
cmake --build build --config Release
```

## 三、运行

```bat
noise_analysis.exe
```

默认按下面的相对路径读取 `data/` 下的数据，结果写到 `outputs/`：

```text
data/01_spatial_base_points.csv      32 个采样点（utm_e / utm_n）
data/02_spatiotemporal_interp.csv    96 条声级记录（period / point_id / leq_energy）
data/shihu_road.shp                  道路线
data/shihu_building.shp              建筑面（含 name 字段）
data/shihu_Dorm.shp                  宿舍面
```

命令行参数可覆盖默认值：

```bat
noise_analysis.exe --band 250 --buf 50 --grid 1.0 --perm 999 ^
                   --roads data/shihu_road.shp ^
                   --buildings data/shihu_building.shp,data/shihu_Dorm.shp ^
                   --green data/green_mask.asc --out outputs
```

| 参数 | 默认 | 含义 |
|---|---|---|
| `--points` / `--noise` | `data/*.csv` | 采样点表 / 声级长表 |
| `--roads` | `data/shihu_road.shp` | 道路线要素 |
| `--buildings` | 建筑 + 宿舍 | 面要素，逗号分隔可传多个 |
| `--band` | 250 | 空间权重距离带（米），建议先做强增自相关确定 |
| `--buf` | 50 | 建筑密度/绿地率缓冲半径（米） |
| `--grid` | 1.0 | 密度采样步长（米），越小越准越慢 |
| `--perm` | 999 | Moran's I 置换次数 |
| `--green` | 空 | 可选绿地掩膜 ASCII Grid |
| `--out` | `outputs` | 结果目录 |

## 四、算法

### 4.1 距最近道路距离

对每个采样点 $p$ 与每条道路线段 $ab$，取点到线段距离的最小值：

$$
d(p, ab) = \left| p - \left( a + t^*\,(b-a) \right) \right|,\quad
t^* = \mathrm{clamp}\!\left(\frac{(p-a)\cdot(b-a)}{|b-a|^2},\,0,\,1\right)
$$

### 4.2 缓冲区建筑密度（栅格近似）

在半径 $R$ 的圆内按步长 $g$ 布设采样点（$g=1$ m），统计落在任一建筑面内的比例：

$$
\rho = \frac{N_{\text{in}}}{N_{\text{total}}}
$$

等价于用 $\pi R^2/g^2 \approx 7{,}854$ 个样本做面积加权的蒙特卡洛积分，误差约 $\pm 0.5\%$。
相比矢量精确裁剪，实现简单且不受多边形自交、内环拓扑问题影响。

### 4.3 全局 Moran's I

$$
I = \frac{n}{S_0}\cdot\frac{\sum_i \sum_j w_{ij} z_i z_j}{\sum_i z_i^2},
\qquad S_0=\sum_i\sum_j w_{ij},\; z_i=x_i-\bar{x}
$$

权重取距离带二值 + 行标准化：$w_{ij}=1$ 当 $0<d_{ij}\le d_{\text{band}}$，然后按行归一。
期望值 $E[I]=-1/(n-1)$。

由于 $n=32$ 时正态近似不可靠，采用**置换检验**：把观测值随机重排 999 次重建 $I$ 的零分布，
得到 $Z=\dfrac{I-\bar{I}_{\text{perm}}}{s_{\text{perm}}}$ 与双侧 $p$（含 1 个观测值的保守修正）。

### 4.4 局部 Getis-Ord Gi*

$$
G_i^{*}=\frac{\sum_j w_{ij}x_j-\bar{x}\sum_j w_{ij}}
{S\sqrt{\dfrac{n\sum_j w_{ij}^2-\left(\sum_j w_{ij}\right)^2}{n-1}}},
\qquad S=\sqrt{\frac{\sum_j x_j^2}{n}-\bar{x}^2}
$$

含自身权重（$w_{ii}=1$），距离带内取 1。显著性按 $|Z|$ 分级：
$\ge2.58$ 为 99%，$\ge1.96$ 为 95%，$\ge1.65$ 为 90%，正为热点、负为冷点。

## 五、输出

```text
outputs/report.txt                  关键指标汇总（可直接贴进报告）
outputs/tables/env_covariates.csv   32 行环境协变量（供回归克里金使用）
outputs/tables/moran_results.csv    三时段 × {全体点, 仅网格点} 的 I / Z / p
outputs/tables/gi_results.csv       三时段逐点 Gi* 统计量与显著性分级
```

## 六、结果校验

与独立实现的 Python 脚本逐项对拍，Moran's I 与 Gi* 完全一致：

| 指标 | C++ | Python |
|---|---|---|
| Moran's I（夜间，32 点） | 0.2459 | 0.2459 |
| Moran's I（夜间，23 网格点） | 0.2322 | 0.2322 |
| Moran's I（早/午，32 点） | −0.0966 / 0.0468 | −0.0966 / 0.0468 |
| Gi* Z（夜间点 1–5） | 1.955 / 1.272 / −0.157 / −0.575 / −0.482 | 同左 |

## 七、数据说明

`data/` 内的三张表与三个矢量来自团队协作仓库 `project_zhan` 的清洗成果与
校园矢量成果（EPSG:32651，WGS 84 / UTM zone 51N）。矢量已按 0.24 m 正射影像
校正到统一坐标系，道路整体残差 < 10 m，建筑轮廓为目视解译成果。

## 八、可视化结果（`结果/`）

`tools/make_figs.py` 用 PIL 直接绘制专题图（不依赖 matplotlib），读取 `outputs/tables/`
与 `data/` 生成：

| 文件 | 内容 |
|---|---|
| `图1_研究区与采样点.png` | 0.24 m 影像 + 道路/建筑矢量 + 32 点按功能区分色（梯度点外圈加环） |
| `图2a_距最近道路距离.png` | 距最近道路距离（分级符号，Blues 色带，m） |
| `图2b_50m建筑密度.png` | 50 m 缓冲区建筑密度（分级符号，YlOrRd 色带） |
| `图3a_冷热点_早间.png` | 早间 Gi* 显著性分级图（RdBu 反向色带） |
| `图3b_冷热点_午间.png` | 午间 Gi* 显著性分级图 |
| `图3c_冷热点_晚间.png` | 晚间 Gi* 显著性分级图（唯一显著时段） |
| `图4_Moran指数.png` | 三时段 I 值柱状图（32 点全集 vs 23 网格点敏感性），标注置换检验 p |
| `图5a_相关_早间.png` | 早间散点（左：距最近道路距离；右：50 m 建筑密度），含拟合线与 t 检验 p |
| `图5b_相关_午间.png` | 午间散点，同上两个协变量 |
| `图5c_相关_晚间.png` | 晚间散点，同上两个协变量 |
| `统计摘要.txt` | 上述所有关键数字的纯文本汇总，可直接贴进报告 |

重新生成（需 Python 3 + Pillow，并指定正射影像路径）：

```bat
set CAMPUS_TIF=D:\path\to\石湖校区0.24.tif
python tools\make_figs.py
```

## 九、目录结构


```text
.
├── build.bat             一键编译（MSVC）
├── run.bat               一键运行
├── CMakeLists.txt
├── src/
│   ├── main.cpp          主流程：读数据 → 算协变量 → 空间统计 → 输出
│   ├── csv.h/.cpp        CSV 读写（UTF-8 BOM / CRLF / 引号）
│   ├── geometry.h        点到线段距离、射线法点在面内、包围盒
│   ├── shapefile.h/.cpp  Shapefile 读取（SHP + DBF 的 name 字段）
│   ├── stats.h/.cpp      Moran's I（置换检验）、Getis-Ord Gi*
│   └── ascii_grid.h/.cpp ESRI ASCII Grid 读取（可选绿地率）
├── data/                 输入数据（见 data/README.md）
├── outputs/              运行结果（report.txt + 三张表）
├── tools/make_figs.py    可视化脚本（PIL 绘制专题图）
└── 结果/                 五张 300 DPI 专题图 + 统计摘要
```
