"""模块3统一配置：路径、频段定义、分组顺序与绘图常量。

所有路径均基于仓库根目录推导，禁止出现个人电脑绝对路径。
"""

from pathlib import Path

# 仓库根目录：本文件位于 02_work/03_algorithms/03_spectrum/ 下
PROJECT_ROOT = Path(__file__).resolve().parents[3]

INPUT_DIR = PROJECT_ROOT / "02_work" / "02_Input data"
FIGURES_DIR = PROJECT_ROOT / "outputs" / "figures"
TABLES_DIR = PROJECT_ROOT / "outputs" / "tables"

POINTS_CSV = INPUT_DIR / "01_spatial_base_points.csv"
METRICS_CSV = INPUT_DIR / "02_spatiotemporal_interp.csv"
SPECTRUM_CSV = INPUT_DIR / "03_multisource_spectrum.csv"

# 23个1/3倍频程中心频率（Hz），与输入表列名一一对应
FREQUENCIES = [100, 125, 160, 200, 250, 315, 400, 500, 630, 800, 1000,
               1250, 1600, 2000, 2500, 3150, 4000, 5000, 6300, 8000,
               10000, 12500, 16000]
FREQ_COLUMNS = [f"leq_{f}" for f in FREQUENCIES]

# 三频带划分（任务卡口径）
BANDS = {
    "low": (100, 315),
    "mid": (400, 2000),
    "high": (2500, 16000),
}
BAND_ORDER = ["low", "mid", "high"]
BAND_LABELS = {"low": "低频", "mid": "中频", "high": "高频"}
# 表02中的主导频段字段取值（仅用于对照，不用于改写）
BAND_TABLE02 = {
    "low": "低频(交通/风噪)",
    "mid": "中频(人声活动)",
    "high": "高频(鸣笛/尖锐声)",
}
COLOR_BAND = {"low": "#005A8C", "mid": "#6E8B74", "high": "#D96C4F"}

# 分组顺序与显示名
PERIODS = ["morning", "noon", "night"]
PERIOD_LABELS = {
    "morning": "早间（08:00–09:00）",
    "noon": "午间（11:30–12:30）",
    "night": "晚间（19:00–20:00）",
}

ZONES = ["教学科研区", "宿舍生活区", "食堂与校门", "运动与东侧绿地"]

# 各时段实测点数（用于核对样本量；午间为全覆盖）
EXPECTED_N = {"morning": 32, "noon": 32, "night": 32}

# A计权修正值（IEC 61672-1，1/3倍频程中心频率）
A_WEIGHTING = {
    100: -19.1, 125: -16.1, 160: -13.4, 200: -10.9, 250: -8.6, 315: -6.6,
    400: -4.8, 500: -3.2, 630: -1.9, 800: -0.8, 1000: 0.0, 1250: 0.6,
    1600: 1.0, 2000: 1.2, 2500: 1.3, 3150: 1.2, 4000: 1.0, 5000: 0.5,
    6300: 0.0, 8000: -1.1, 10000: -2.5, 12500: -4.3, 16000: -6.6,
}

# 已核验的插补记录候选（待组长确认，见 AGENTS.md 5.5）
INTERPOLATED_CANDIDATES = {
    "morning": [8, 27, 28, 29],
    "night": [18, 24, 25, 26, 27, 28, 29, 30, 31, 32],
}

# 三组梯度点：10/30/60 m，用于距离衰减拟合
GRADIENT_GROUPS = ["篮球场", "二号门", "三食堂"]
GRADIENT_DISTANCES = [10.0, 30.0, 60.0]
FIT_D0_M = 10.0
# 分频拟合优先展示的关键频段（Hz）
KEY_BANDS_HZ = [125, 250, 500, 1000, 2000, 4000]

# GB 3096-2008 表1限值（dB(A)）：校区按1类区，4a类仅作敏感性对照
NOISE_LIMITS_1 = {"day": 55.0, "night": 45.0}
NOISE_LIMITS_4A = {"day": 70.0, "night": 55.0}
PERIOD_TYPE_LABELS = {"day": "昼间（早+中）", "night": "夜间（晚）"}

# 绘图统一参数
DPI = 300
FONT_FAMILY = ["Times New Roman", "SimSun"]
COLOR_PERIOD = {"morning": "#005A8C", "noon": "#D96C4F", "night": "#8C8C8C"}
COLOR_ZONE = {
    "教学科研区": "#005A8C",
    "宿舍生活区": "#D96C4F",
    "食堂与校门": "#6E8B74",
    "运动与东侧绿地": "#8C8C8C",
}
LINE_STYLES = ["-o", "--s", "-.^", ":D"]
COLOR_GROUP = {
    "篮球场": "#005A8C",
    "二号门": "#D96C4F",
    "三食堂": "#6E8B74",
}
# 拆图文件的英文缩写，避免中文文件名在不同系统上出现兼容问题
GROUP_KEYS = {"篮球场": "basketball", "二号门": "gate2", "三食堂": "canteen3"}
