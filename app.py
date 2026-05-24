"""Dash 分布拟合工具 — 应用入口"""
import os
import sys
import dash
import dash_bootstrap_components as dbc

# 确保 models 包可导入
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

app = dash.Dash(
    __name__,
    external_stylesheets=[dbc.themes.FLATLY, dbc.icons.BOOTSTRAP],
    suppress_callback_exceptions=True,
    title="分布拟合工具",
)

server = app.server  # 供 waitress/gunicorn 使用

# clientside 回调：捕获图例点击，记录隐藏的 legendgroup
app.clientside_callback(
    """
    function(restyleData) {
        // restyleData 格式: [{visible: [...]}, [traceIndices]]
        if (!restyleData || !restyleData.length) {
            return window._legendHidden || '{}';
        }
        const update = restyleData[0];
        const indices = restyleData[1] || [];
        if (!update || !('visible' in update)) {
            return window._legendHidden || '{}';
        }
        const fig = document.querySelector('.js-plotly-plot');
        if (!fig || !fig._fullData) return window._legendHidden || '{}';

        const hidden = {};
        for (let i = 0; i < fig._fullData.length; i++) {
            const trace = fig._fullData[i];
            const lg = trace.legendgroup || '';
            if (lg && lg.startsWith('_sep_')) continue; // 跳过分隔符
            if (trace.visible === 'legendonly' || trace.visible === false) {
                hidden[lg] = true;
            }
        }
        window._legendHidden = JSON.stringify(hidden);
        return window._legendHidden;
    }
    """,
    dash.Output("store-legend-hidden", "data"),
    dash.Input("main-graph", "restyleData"),
)

# clientside 回调：关闭当前标签页
app.clientside_callback(
    "function(n) { window.close(); return window.dash_clientside.no_update; }",
    dash.Output("close-tab", "n_clicks"),
    dash.Input("close-tab", "n_clicks"),
    prevent_initial_call=True,
)

# clientside 回调：退出进程前先关闭标签页
app.clientside_callback(
    "function(n) { window.close(); return window.dash_clientside.no_update; }",
    dash.Output("confirm-exit", "n_clicks"),
    dash.Input("confirm-exit", "n_clicks"),
    prevent_initial_call=True,
)

# clientside 回调：点击品牌显示部署地址（可选中复制）
app.clientside_callback(
    """
    function(n) {
        if (n === undefined) return window.dash_clientside.no_update;
        var msg = window.location.origin;
        prompt('部署地址', msg);
        return window.dash_clientside.no_update;
    }
    """,
    dash.Output("distribution-tool-brand", "n_clicks"),
    dash.Input("distribution-tool-brand", "n_clicks"),
    prevent_initial_call=True,
)
