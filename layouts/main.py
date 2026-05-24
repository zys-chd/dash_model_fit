"""主布局"""
from dash import dcc, html, dash_table
import dash_bootstrap_components as dbc

from config import (
    MODEL_DISPLAY, MODEL_KEYS,
    SCALE_DISPLAY, TRANSFORM_OPTIONS,
)
from models import MODEL_INSTANCES


def _build_model_info_modal():
    """关于 → 模型信息弹窗"""
    rows = []
    for key in MODEL_KEYS:
        inst = MODEL_INSTANCES.get(key)
        desc = inst.get_description() if inst else ""
        rows.append(
            dbc.ListGroupItem(
                [
                    html.Strong(inst.get_formula() if inst else key),
                    html.Br(),
                    html.Small(desc, className="text-muted"),
                ]
            )
        )
    return dbc.Modal(
        [
            dbc.ModalHeader(dbc.ModalTitle("分布模型说明")),
            dbc.ModalBody(dbc.ListGroup(rows, flush=True)),
            dbc.ModalFooter(dbc.Button("关闭", id="close-model-info", className="ms-auto")),
        ],
        id="model-info-modal",
        size="lg",
    )


def _build_navbar():
    return dbc.NavbarSimple(
        brand=html.A("📊 分布拟合工具", id="distribution-tool-brand", href="#", style={"textDecoration": "none", "color": "inherit"}),
        brand_href="#",
        color="primary",
        dark=True,
        children=[
            dbc.NavItem(dbc.NavLink("关于", id="open-model-info", n_clicks=0, style={"marginRight": "16px", "fontSize": "1rem"})),
            dbc.NavItem(dbc.NavLink("退出", id="close-tab", n_clicks=0, style={"marginRight": "16px", "fontSize": "1rem"})),
            dbc.NavItem(dbc.NavLink("退出进程", id="open-exit-confirm", n_clicks=0, style={"fontSize": "1rem"})),
        ],
    )


def _build_upload_section():
    return dbc.Card(
        [
            dbc.CardHeader("📁 数据加载"),
            dbc.CardBody(
                [
                    dcc.Upload(
                        id="upload-data",
                        children=dbc.Card(
                            dbc.CardBody(
                                "拖拽 CSV / Excel 文件到此处，或点击选择",
                                className="text-center text-muted",
                            ),
                            className="border-0 bg-light",
                        ),
                        multiple=False,
                        className="mb-2",
                    ),
                    html.Div(id="upload-info", className="small text-muted"),
                    # Excel sheet 选择（仅在 Excel 多 sheet 时显示）
                    html.Div(id="sheet-selector-container", style={"display": "none"}, children=[
                        dbc.Label("选择 Sheet", className="small"),
                        dcc.Dropdown(id="sheet-selector", clearable=False),
                    ]),
                    # 生成测试数据按钮
                    dbc.Button(
                        "生成测试数据",
                        id="generate-test-data",
                        color="outline-secondary",
                        size="sm",
                        className="mt-2 w-100",
                    ),
                ]
            ),
        ],
        className="mb-3",
    )


def _build_column_section():
    """数值列选择器"""
    return dbc.Card(
        [
            dbc.CardHeader("📊 显示列"),
            dbc.CardBody(
                [
                    html.Div(id="column-hint", className="small text-muted mb-1"),
                    dcc.Checklist(
                        id="column-selector",
                        options=[],
                        value=[],
                        labelStyle={"display": "block", "fontSize": "0.8rem"},
                    ),
                ]
            ),
        ],
        className="mb-3",
    )


def _build_control_section():
    return dbc.Card(
        [
            dbc.CardHeader("⚙️ 绘图控制"),
            dbc.CardBody(
                [
                    dbc.Label("拟合模型", className="small"),
                    dcc.Dropdown(
                        id="model-selector",
                        options=[{"label": d, "value": k} for k, d in zip(MODEL_KEYS, MODEL_DISPLAY)],
                        value="Weibull",
                        clearable=False,
                    ),
                    html.Br(),
                    dbc.Label("数据变换", className="small"),
                    dcc.Dropdown(
                        id="transform-selector",
                        options=[{"label": t, "value": t} for t in TRANSFORM_OPTIONS],
                        value="CDF",
                        clearable=False,
                    ),
                    html.Br(),
                    dbc.Row(
                        [
                            dbc.Col(
                                [
                                    dbc.Label("X 轴", className="small"),
                                    dcc.Dropdown(
                                        id="xscale-selector",
                                        options=[{"label": s, "value": s} for s in SCALE_DISPLAY],
                                        value="线性",
                                        clearable=False,
                                    ),
                                ],
                                width=6,
                            ),
                            dbc.Col(
                                [
                                    dbc.Label("Y 轴", className="small"),
                                    dcc.Dropdown(
                                        id="yscale-selector",
                                        options=[{"label": s, "value": s} for s in SCALE_DISPLAY],
                                        value="线性",
                                        clearable=False,
                                    ),
                                ],
                                width=6,
                            ),
                        ]
                    ),
                    html.Br(),
                    dbc.Label("主题", className="small"),
                    dcc.Dropdown(
                        id="theme-selector",
                        options=[
                            {"label": "Plotly", "value": "plotly"},
                            {"label": "Plotly Dark", "value": "plotly_dark"},
                            {"label": "Plotly White", "value": "plotly_white"},
                            {"label": "Seaborn", "value": "seaborn"},
                            {"label": "ggplot2", "value": "ggplot2"},
                        ],
                        value="plotly",
                        clearable=False,
                    ),
                    html.Br(),
                    dbc.Row(
                        [
                            dbc.Col(dbc.Label("X 范围", className="small"), width=12),
                            dbc.Col(dbc.Input(id="xrange-min", type="number", placeholder="min", size="sm"), width=6),
                            dbc.Col(dbc.Input(id="xrange-max", type="number", placeholder="max", size="sm"), width=6),
                        ]
                    ),
                    html.Br(),
                    dbc.Row(
                        [
                            dbc.Col(dbc.Label("Y 范围", className="small"), width=12),
                            dbc.Col(dbc.Input(id="yrange-min", type="number", placeholder="min", size="sm"), width=6),
                            dbc.Col(dbc.Input(id="yrange-max", type="number", placeholder="max", size="sm"), width=6),
                        ]
                    ),
                    html.Br(),
                    dbc.Button("应用范围", id="apply-range", color="outline-primary", size="sm", className="w-100"),
                ]
            ),
        ],
        className="mb-3",
    )


def _build_limit_section():
    """按列 Limit 设置"""
    return dbc.Card(
        [
            dbc.CardHeader("🔢 Limit 设置"),
            dbc.CardBody(
                [
                    html.Div(id="limit-inputs-container", children=[
                        html.Small("选中显示列后在此设置各列的 limit 值", className="text-muted"),
                    ]),
                ]
            ),
        ],
        className="mb-3",
    )


def _build_outlier_section():
    return dbc.Card(
        [
            dbc.CardHeader("🔧 离群点处理"),
            dbc.CardBody(
                [
                    dbc.Button(
                        "自动去除离群点 (3σ)",
                        id="auto-remove",
                        color="warning",
                        size="sm",
                        className="w-100 mb-2",
                    ),
                    dbc.Button(
                        "框选模式：关闭",
                        id="box-select-toggle",
                        color="outline-danger",
                        size="sm",
                        className="w-100 mb-2",
                    ),
                    dbc.Button(
                        "删除选中点",
                        id="delete-selected",
                        color="danger",
                        size="sm",
                        className="w-100 mb-2",
                    ),
                    html.Div(id="selection-info", className="small text-muted"),
                    dbc.Button(
                        "恢复原始数据",
                        id="restore-data",
                        color="success",
                        size="sm",
                        className="w-100",
                    ),
                ]
            ),
        ],
        className="mb-3",
    )


def _build_export_section():
    return dbc.Card(
        [
            dbc.CardHeader("💾 导出"),
            dbc.CardBody(
                [
                    dbc.Button("导出参数 CSV", id="export-params", color="outline-info", size="sm", className="w-100 mb-2"),
                    dcc.Download(id="download-component"),
                ]
            ),
        ],
        className="mb-3",
    )


def _build_sidebar():
    return html.Div(
        [
            _build_upload_section(),
            _build_column_section(),
            _build_limit_section(),
            _build_control_section(),
            _build_outlier_section(),
            _build_export_section(),
        ],
        className="sidebar",
    )


def _build_main_area():
    return html.Div(
        [
            dcc.Loading(
                id="loading-graph",
                type="circle",
                children=dcc.Graph(
                    id="main-graph",
                    config={
                        "displayModeBar": True,
                        "modeBarButtonsToRemove": ["lasso2d"],
                        "displaylogo": False,
                        "dragmode": "pan",
                    },
                    style={"height": "70vh"},
                ),
            ),
            dcc.Loading(
                id="loading-stats",
                type="default",
                children=dash_table.DataTable(
                    id="stats-table",
                    columns=[],  # 动态生成，由回调设置
                    data=[],
                    style_table={"overflowX": "auto"},
                    style_cell={"textAlign": "left", "padding": "5px", "fontSize": "0.8rem",
                                "userSelect": "text"},
                    style_header={"fontWeight": "bold", "backgroundColor": "#f1f3f5"},
                    page_size=50,
                    cell_selectable=True,
                ),
            ),
            html.Div(id="point-detail-panel", className="mt-2"),
        ],
        className="main-area",
    )


def _build_stores():
    return html.Div(
        [
            dcc.Store(id="store-raw-data", storage_type="memory"),   # 原始文件数据（多sheet时为dict）
            dcc.Store(id="store-working-data", storage_type="memory"),  # 工作数据 JSON（可被修改）
            dcc.Store(id="store-original-data", storage_type="memory"),  # 当前sheet的原始数据 JSON（用于恢复）
            dcc.Store(id="store-columns-info", storage_type="memory"),  # 列识别结果
            dcc.Store(id="store-fit-results", data="{}", storage_type="memory"),   # 拟合结果
            dcc.Store(id="store-selected-points", storage_type="memory"),  # 累积选中点列表
            dcc.Store(id="store-box-select-mode", data=False, storage_type="memory"),  # 框选模式
            dcc.Store(id="store-graph-config", storage_type="memory"),  # 图表配置
            dcc.Store(id="store-limit-values", data="{}", storage_type="memory"),  # 按列 limit {col: value}
            dcc.Store(id="store-auto-remove-candidates", storage_type="memory"),  # 自动去除候选点
            dcc.Store(id="store-legend-hidden", data="{}", storage_type="memory"),  # 图例隐藏状态
        ]
    )


# ---- 确认删除 Modal ----
_confirm_delete_modal = dbc.Modal(
    [
        dbc.ModalHeader(dbc.ModalTitle("确认删除")),
        dbc.ModalBody(id="confirm-delete-body"),
        dbc.ModalFooter([
            dbc.Button("取消", id="cancel-delete", className="me-2"),
            dbc.Button("确认删除", id="confirm-delete", color="danger"),
        ]),
    ],
    id="confirm-delete-modal",
)

# ---- 自动去除确认 Modal ----
_confirm_auto_remove_modal = dbc.Modal(
    [
        dbc.ModalHeader(dbc.ModalTitle("自动去除离群点")),
        dbc.ModalBody(id="auto-remove-body"),
        dbc.ModalFooter([
            dbc.Button("取消", id="cancel-auto-remove", className="me-2"),
            dbc.Button("确认去除", id="confirm-auto-remove", color="danger"),
        ]),
    ],
    id="auto-remove-modal",
)

# ---- 退出确认 Modal ----
_exit_confirm_modal = dbc.Modal(
    [
        dbc.ModalHeader(dbc.ModalTitle("确认退出")),
        dbc.ModalBody(
            "即将关闭分布拟合工具服务。\n\n"
            "如果此服务部署在服务器上供多人使用，其他用户的连接也将中断。\n"
            "确认退出吗？"
        ),
        dbc.ModalFooter([
            dbc.Button("取消", id="cancel-exit", className="me-2"),
            dbc.Button("确认退出", id="confirm-exit", color="danger"),
        ]),
    ],
    id="exit-confirm-modal",
)


# ---- 组装总布局 ----
layout = html.Div(
    [
        _build_stores(),
        _build_navbar(),
        _build_model_info_modal(),
        _confirm_delete_modal,
        _confirm_auto_remove_modal,
        _exit_confirm_modal,
        dbc.Container(
            dbc.Row(
                [
                    dbc.Col(_build_sidebar(), width=3, className="sidebar-col"),
                    dbc.Col(_build_main_area(), width=9, className="main-col"),
                ],
                className="g-3 mt-3",
            ),
            fluid=True,
        ),
    ],
    className="app-container",
)
