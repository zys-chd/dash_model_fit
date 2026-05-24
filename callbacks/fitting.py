"""拟合与图表渲染回调"""
import json
import numpy as np
import plotly.graph_objects as go
from dash import Input, Output, State, callback, ctx
from dash.exceptions import PreventUpdate

from config import SCALE_MAP, COLORS, MODEL_DISPLAY_MAP
from models import MODEL_INSTANCES


def _fit_and_build_figure(
    data_json, columns_info_json, model_key, transform, xscale, yscale, theme,
    xmin, xmax, ymin, ymax, selected_columns, limit_values_json,
):
    """核心拟合 + Plotly Figure 构建"""
    if not data_json or not columns_info_json:
        return go.Figure(), json.dumps({})

    import pandas as pd
    from io import StringIO
    df = pd.read_json(StringIO(data_json), orient="split")
    columns_info = json.loads(columns_info_json)
    limit_values = json.loads(limit_values_json) if limit_values_json else {}

    all_value_columns = columns_info.get("value_columns", [])
    group_column = columns_info.get("group_column")
    # PART_ID 候选列
    id_col = None
    for c in ["PART_ID", "part_id"]:
        if c in df.columns:
            id_col = c
            break

    if selected_columns:
        value_columns = [c for c in all_value_columns if c in selected_columns]
    else:
        value_columns = []

    if not value_columns:
        fig = go.Figure()
        fig.update_layout(
            template=theme if theme else "plotly",
            xaxis=dict(visible=False), yaxis=dict(visible=False),
            annotations=[dict(
                text="请在左侧「显示列」中选择要拟合的数值列", showarrow=False,
                font=dict(size=14, color="#888"),
            )],
            margin=dict(l=50, r=50, t=30, b=50),
        )
        return fig, json.dumps({})

    model = MODEL_INSTANCES.get(model_key)
    if not model:
        return go.Figure(layout={"title": f"未知模型: {model_key}"}), json.dumps({})

    param_names = model.get_param_names()
    x_scale_type = SCALE_MAP.get(xscale, "linear")
    y_scale_type = SCALE_MAP.get(yscale, "linear")

    fig = go.Figure()
    fit_results = {}
    color_idx = 0
    col_idx = 0
    limit_line_styles = ["dash", "dot", "dashdot", "longdash", "solid"]

    # 不同列用不同 marker 和线型
    markers = ["circle", "square", "diamond", "cross", "x", "triangle-up", "triangle-down", "star", "hexagon", "bowtie"]
    dashes = ["solid", "dash", "dot", "dashdot", "longdash", "solid", "dash", "dot", "dashdot", "longdash"]

    for col in value_columns:
        if col not in df.columns:
            continue

        col_marker = markers[col_idx % len(markers)]
        col_dash = dashes[col_idx % len(dashes)]
        col_base_color_idx = color_idx  # 该列起始颜色索引
        col_idx += 1

        if group_column and group_column in df.columns:
            groups = sorted(df[group_column].dropna().unique())
        else:
            groups = [None]

        # ---- 该列分隔符（仅一次）----
        fig.add_trace(go.Scatter(
            x=[None], y=[None],
            mode="lines",
            name=f"── {col} ──",
            legendgroup=f"_sep_{col}",
            line=dict(width=0),
            showlegend=True,
        ))

        for grp in groups:
            if grp is not None:
                mask = df[group_column] == grp
                samples_raw = df.loc[mask, col].dropna().values
                df_indices = df.index[mask & df[col].notna()].values
            else:
                samples_raw = df[col].dropna().values
                df_indices = df.index[df[col].notna()].values

            if len(samples_raw) < 3:
                continue

            grp_str = str(grp) if grp is not None else ""
            label = f"{col}" if grp is None else f"{col} [{grp_str}]"
            grp_legend = f"{col}_{grp_str}" if grp_str else col
            color = f"rgba({int(COLORS[color_idx % 10][0]*255)},{int(COLORS[color_idx % 10][1]*255)},{int(COLORS[color_idx % 10][2]*255)},1)"

            # ---- 拟合 ----
            try:
                popt, pcov, r_squared, xs, cdf = model.fit(samples_raw)
            except Exception:
                color_idx += 1
                continue

            # model.fit() 内部已排序；将 df_indices/part_ids 同步排序
            sort_idx = np.argsort(samples_raw)
            df_indices = df_indices[sort_idx]
            # ---- 构建 customdata（col, group, df_idx, part_id）后于排序 ----

            # ---- 变换 ----
            eps = np.finfo(np.float64).eps  # ~2.22e-16，float64 最大安全精度
            if transform == "ln(-ln(1-CDF))":
                y_vals = np.log(-np.log(1 - np.clip(cdf, eps, 1 - eps)))
            else:
                y_vals = cdf

            # ---- 构建 customdata（col, group, df_idx, part_id）----
            part_ids = []
            for didx in df_indices:
                pid = str(df.loc[didx, id_col]) if id_col else str(didx)
                part_ids.append(pid)
            customdata = np.column_stack([
                np.full(len(xs), col),
                np.full(len(xs), grp_str),
                df_indices,
                part_ids,
            ])

            hover_tpl = (
                f"<b>%{{customdata[0]}}</b><br>"
                f"Group: %{{customdata[1]}}<br>"
                f"PART_ID: %{{customdata[3]}}<br>"
                f"x: %{{x:.4g}}<br>"
                f"y: %{{y:.4f}}<extra></extra>"
            )

            # ---- 散点 trace ----
            fig.add_trace(go.Scatter(
                x=xs, y=y_vals,
                mode="markers", name=grp_str if grp_str else col,
                legendgroup=grp_legend,
                marker=dict(color=color, size=7, symbol=col_marker),
                customdata=customdata,
                hovertemplate=hover_tpl,
                showlegend=True,
            ))

            # ---- 拟合线 ----
            col_limit = limit_values.get(col)
            x_min = float(np.min(xs))
            x_max = float(np.max(xs))
            if col_limit is not None:
                x_min = min(x_min, col_limit)
                x_max = max(x_max, col_limit)
            x_fit_line = np.linspace(x_min, x_max, 200)
            y_fit_line = model.cdf(x_fit_line, popt)
            if transform == "ln(-ln(1-CDF))":
                y_fit_line = np.log(-np.log(1 - np.clip(y_fit_line, eps, 1 - eps)))

            fig.add_trace(go.Scatter(
                x=x_fit_line, y=y_fit_line,
                mode="lines", name=f"{grp_str} 拟合 R²={r_squared:.4f}" if grp_str else f"{col} 拟合 R²={r_squared:.4f}",
                legendgroup=f"{grp_legend}_fit",
                line=dict(color=color, width=2, dash=col_dash),
                showlegend=True,
            ))

            # ---- 计算统计量 ----
            n = len(samples_raw)
            mean_val = float(np.mean(samples_raw))
            std_val = float(np.std(samples_raw, ddof=1)) if n > 1 else 0.0
            min_val = float(np.min(samples_raw))
            max_val = float(np.max(samples_raw))
            median_val = float(np.median(samples_raw))

            # F(limit) — 按列
            f_limit = None
            col_limit = limit_values.get(col)
            if col_limit is not None:
                try:
                    f_limit = float(model.cdf(np.array([col_limit]), popt)[0])
                except Exception:
                    f_limit = None

            key = f"{col}|{grp}" if grp is not None else col
            fit_results[key] = {
                "col": col,
                "group": grp_str,
                "model": model_key,
                "r_squared": float(r_squared),
                "params": {name: float(v) for name, v in zip(param_names, popt)},
                "n": n,
                "mean": mean_val,
                "std": std_val,
                "min": min_val,
                "max": max_val,
                "median": median_val,
                "limit_val": col_limit,
                "f_limit": f_limit,
            }

            color_idx += 1

    # ---- 按列画 limit 竖线 ----
    for col, lim in limit_values.items():
        if lim is None:
            continue
        style_idx = list(limit_values.keys()).index(col) % len(limit_line_styles)
        fig.add_vline(
            x=lim, line_dash=limit_line_styles[style_idx],
            line_color="gray", line_width=1.5,
            annotation_text=f"{col}={lim}", annotation_position="top",
        )

    # ---- 布局 ----
    fig.update_layout(
        template=theme if theme else "plotly",
        xaxis=dict(title="x", type=x_scale_type, range=[xmin, xmax] if xmin is not None and xmax is not None else None),
        yaxis=dict(title=transform, type=y_scale_type, range=[ymin, ymax] if ymin is not None and ymax is not None else None),
        legend=dict(orientation="v", yanchor="top", y=1, xanchor="left", x=1.02),
        margin=dict(l=50, r=50, t=30, b=50),
        hovermode="closest",
        uirevision="constant",
    )
    if x_scale_type == "log":
        fig.update_xaxes(exponentformat="power")
    if y_scale_type == "log":
        fig.update_yaxes(exponentformat="power")

    return fig, json.dumps(fit_results)


def register():
    @callback(
        Output("main-graph", "figure"),
        Output("store-fit-results", "data"),
        Output("stats-table", "data"),
        Output("stats-table", "columns"),
        Input("model-selector", "value"),
        Input("transform-selector", "value"),
        Input("xscale-selector", "value"),
        Input("yscale-selector", "value"),
        Input("theme-selector", "value"),
        Input("apply-range", "n_clicks"),
        Input("column-selector", "value"),
        Input("store-limit-values", "data"),
        Input("store-working-data", "data"),
        State("store-columns-info", "data"),
        State("xrange-min", "value"),
        State("xrange-max", "value"),
        State("yrange-min", "value"),
        State("yrange-max", "value"),
        prevent_initial_call=True,
    )
    def update_graph(
        model_key, transform, xscale, yscale, theme,
        range_clicks, selected_columns, limit_values_json, working_data,
        columns_info, xmin, xmax, ymin, ymax,
    ):
        if not working_data or not columns_info:
            raise PreventUpdate

        fig, fit_json = _fit_and_build_figure(
            working_data, columns_info, model_key, transform,
            xscale, yscale, theme, xmin, xmax, ymin, ymax,
            selected_columns, limit_values_json,
        )
        results = json.loads(fit_json)
        limit_values = json.loads(limit_values_json) if limit_values_json else {}

        # ---- 动态构建表格列 ----
        model = MODEL_INSTANCES.get(model_key)
        param_names = model.get_param_names() if model else []

        columns = [
            {"name": "列", "id": "col"},
            {"name": "分组", "id": "group"},
            {"name": "模型", "id": "model"},
        ]
        for pname in param_names:
            columns.append({"name": pname, "id": f"param_{pname}"})
        columns += [
            {"name": "R²", "id": "r_squared"},
            {"name": "样本数", "id": "n"},
            {"name": "均值", "id": "mean"},
            {"name": "标准差", "id": "std"},
            {"name": "最小值", "id": "min"},
            {"name": "最大值", "id": "max"},
            {"name": "中位数", "id": "median"},
        ]
        # 有 limit 值时加 limit + F(limit) 列
        has_limit = any(v is not None for v in limit_values.values())
        if has_limit:
            columns += [
                {"name": "limit", "id": "limit_val"},
                {"name": "F(limit)", "id": "f_limit"},
            ]

        # ---- 构建表格数据 ----
        table_data = []
        for key, info in results.items():
            row = {
                "col": info["col"],
                "group": info.get("group", "") or "",
                "model": MODEL_DISPLAY_MAP.get(info["model"], info["model"]),
                "r_squared": f"{info['r_squared']:.4f}",
                "n": info["n"],
                "mean": f"{info['mean']:.4g}",
                "std": f"{info['std']:.4g}",
                "min": f"{info['min']:.4g}",
                "max": f"{info['max']:.4g}",
                "median": f"{info['median']:.4g}",
                "limit_val": f"{info.get('limit_val'):.4g}" if info.get("limit_val") is not None else "",
                "f_limit": f"{info['f_limit']:.4f}" if info.get("f_limit") is not None else "",
            }
            for pname in param_names:
                pval = info.get("params", {}).get(pname)
                row[f"param_{pname}"] = f"{pval:.4g}" if pval is not None else ""
            table_data.append(row)

        return fig, fit_json, table_data, columns
