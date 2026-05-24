"""
全局配置常量
集中管理颜色、缩放映射、模型注册信息等
"""

# ============ 颜色方案（Plotly 兼容 RGB 数组，0-1 范围）============
COLORS = [
    (0.1216, 0.4667, 0.7059),  # blue
    (1.0000, 0.4980, 0.0549),  # orange
    (0.1725, 0.6275, 0.1725),  # green
    (0.8392, 0.1529, 0.1569),  # red
    (0.5804, 0.4039, 0.7412),  # purple
    (0.5490, 0.3373, 0.2941),  # brown
    (0.8902, 0.4667, 0.7608),  # pink
    (0.4980, 0.4980, 0.4980),  # gray
    (0.7373, 0.7412, 0.1333),  # olive
    (0.0902, 0.7451, 0.8118),  # cyan
]

# ============ 坐标轴缩放映射 ============
SCALE_DISPLAY = ['线性', '对数']
SCALE_MAP = {'线性': 'linear', '对数': 'log'}

# ============ 数据变换选项 ============
TRANSFORM_OPTIONS = ['CDF', 'ln(-ln(1-CDF))']

# ============ 模型注册 ============
# 内部键列表（与 models/ 下各模块的 key 一致）
MODEL_KEYS = ['Weibull', 'Weibull3P', 'Exponential', 'Lognormal', 'Normal',
              'Gamma', 'LogLogistic', 'Gumbel', 'BirnbaumSaunders']

MODEL_DISPLAY = [
    'Weibull-2P（威布尔两参数）',
    'Weibull-3P（威布尔三参数）',
    'Exponential（指数分布）',
    'Lognormal（对数正态）',
    'Normal（正态）',
    'Gamma（伽马）',
    'Log-Logistic（对数逻辑）',
    'Gumbel（极值I型）',
    'Birnbaum-Saunders（疲劳寿命）',
]

# 双向映射
MODEL_DISPLAY_MAP = dict(zip(MODEL_KEYS, MODEL_DISPLAY))
MODEL_KEY_MAP = dict(zip(MODEL_DISPLAY, MODEL_KEYS))

# ============ 分组列候选名 ============
GROUP_CANDIDATES = ['group', 'Group', 'GROUP', '组', '分组']

# ============ ID 列候选名 ============
ID_CANDIDATES = ['PART_ID', 'part_id']
