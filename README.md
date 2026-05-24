# 分布拟合工具 (Distribution Fitting Tool) — Dash 版

基于 Plotly Dash 的可靠性工程分布拟合 Web 工具，支持 9 种分布模型、交互式数据探索、离群点处理、按列 limit 分析。

## 功能特性

- **9 种分布模型**：Weibull (2P/3P)、Exponential、Lognormal、Normal、Gamma、LogLogistic、Gumbel、Birnbaum-Saunders
- **交互式图表**：Plotly 原生缩放/平移/框选/悬停详情，支持 CDF / ln(-ln(1-CDF)) 变换
- **多列多分组**：Checklist 自选要显示的数值列，同列不同分组独立颜色、不同列独立 marker 和线型
- **按列 Limit 分析**：每个数值列独立设置 limit 值，图表自动绘制竖线，统计表显示 F(limit)
- **离群点处理**：Plotly 原生 box-select 框选删除 / 3σ 自动去除（按图例可见组检测）/ 一键恢复原始数据
- **图例独立控制**：每组散点和拟合线可单独显示/隐藏，R² 标注在拟合线图例上
- **统计表格**：动态列（模型参数 + 描述性统计 + limit），支持多选复制（Ctrl+C）
- **导出**：拟合参数 CSV（UTF-8 BOM，Excel 友好）
- **模型扩展**：`models/` 目录零改动复用自原版，新增模型 3 步即可

## 运行环境

- Python 3.10+
- 依赖见 `requirements.txt`

```bash
pip install -r requirements.txt
```

## 快速开始

```bash
# 开发模式（控制台输出日志）
python run.py

# 生产模式（Waitress 服务器，自动打开浏览器）
python server.py
```

启动后在浏览器访问终端打印的 URL（如 `http://127.0.0.1:2186`）。

## 使用流程

1. **加载数据**：上传 CSV/Excel，或点击「生成测试数据」
2. **选择列**：在「显示列」中勾选要拟合的数值列
3. **调整参数**：选择分布模型、变换方式、坐标轴缩放、主题
4. **查看结果**：图表自动更新，统计表格展示全部拟合参数
5. **离群点处理**：
   - 点击「框选模式」→ 框选图表中点 → 点击「删除选中点」确认
   - 或点击「自动去除离群点 (3σ)」自动检测
6. **Limit 分析**：在「Limit 设置」中各列输入 limit 值
7. **导出**：点击「导出参数 CSV」

## 数据格式

CSV 文件需包含至少一列数值数据：

| PART_ID | group | IDSS1 | IDSS2 | ... |
|---------|-------|-------|-------|-----|
| P001 | GroupA | 1.2 | 3.4 | ... |

- `PART_ID` / `part_id`：可选，Hover 和删除确认时显示
- 分组列：自动识别 `group` / `Group` / `GROUP` 列
- 其余数值列：自动识别为可选测试项

## 添加自定义分布模型

`models/` 目录与 `model_fitting` 原项目完全兼容，新增模型步骤不变：

1. 在 `models/` 下创建 `my_model.py`，继承 `DistributionModel`，实现 `fit` / `cdf` / `get_formula` / `get_param_names`
2. 在 `models/__init__.py` 中 import 并加入 `MODEL_INSTANCES`
3. 在 `config.py` 的 `MODEL_KEYS` 和 `MODEL_DISPLAY` 中注册

详见 `model_fitting/docs/add-model.md`。

## 项目结构

```
dash-model-fitting/
├── app.py              # Dash 应用入口 + clientside 回调
├── run.py              # 开发启动（自动分配端口）
├── server.py           # 生产启动（Waitress + 自动分配端口）
├── config.py           # 全局配置（颜色、模型注册表）
├── utils.py            # 工具函数（列检测、测试数据生成）
├── VERSION             # 版本号
├── requirements.txt    # 依赖
├── build.bat           # PyInstaller 一键打包
├── callbacks/
│   ├── __init__.py     # 回调注册中心
│   ├── data_loading.py # 数据加载/恢复/Excel 多 sheet/Limit 设置
│   ├── fitting.py      # 拟合核心 + Plotly 图表 + 统计表构建
│   ├── interaction.py  # 框选模式/删除确认/自动去除/点详情/关于弹窗
│   └── export.py       # CSV 导出
├── layouts/
│   └── main.py         # 完整页面布局（侧边栏/图表/统计表/弹窗）
├── models/             # 分布模型包（复用自原项目）
│   ├── base.py
│   ├── weibull.py / weibull3p.py / exponential.py
│   ├── lognormal.py / normal.py / gamma.py
│   ├── loglogistic.py / gumbel.py / birnbaum_saunders.py
│   └── __init__.py
├── assets/
│   └── custom.css      # 自定义样式
└── test_weibull.csv    # 测试数据
```

## 一键打包

```bash
build.bat
```

生成 `dist/分布拟合工具.exe`。启动后自动打开浏览器。

## 与原 Tkinter 版的差异

| | Tkinter 版 | Dash 版 |
|---|---|---|
| 框架 | Tkinter + matplotlib | Plotly Dash |
| 部署 | 本地 exe | Web 服务（可本地可服务器） |
| 框选 | 右键拖拽 | Plotly 原生 box-select |
| 多实例 | 手动管理窗口 | 浏览器多 Tab 天然支持 |
| Parent 嵌入 | 支持 | 不支持 |
| 图表导出 | 菜单导出 | Plotly 工具栏自带 |
