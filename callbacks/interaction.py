"""交互相关回调：框选模式、手动去除、点详情、模型信息弹窗"""
import json
import numpy as np
from io import StringIO
from dash import Input, Output, State, callback, ctx, no_update, html
from dash.exceptions import PreventUpdate


def register():
    # ---- 退出确认弹窗 ----
    @callback(
        Output("exit-confirm-modal", "is_open"),
        Input("open-exit-confirm", "n_clicks"),
        Input("cancel-exit", "n_clicks"),
        Input("confirm-exit", "n_clicks"),
        State("exit-confirm-modal", "is_open"),
    )
    def exit_app(open_clicks, cancel_clicks, confirm_clicks, is_open):
        triggered = ctx.triggered_id
        if triggered == "open-exit-confirm":
            return True
        if triggered == "cancel-exit":
            return False
        if triggered == "confirm-exit":
            import os
            os._exit(0)
        return is_open

    # ---- 模型信息弹窗 ----
    @callback(
        Output("model-info-modal", "is_open"),
        Input("open-model-info", "n_clicks"),
        Input("close-model-info", "n_clicks"),
        State("model-info-modal", "is_open"),
    )
    def toggle_model_info(open_clicks, close_clicks, is_open):
        if open_clicks or close_clicks:
            return not is_open
        return is_open


    # ---- 框选模式切换 ----
    @callback(
        Output("store-box-select-mode", "data"),
        Output("box-select-toggle", "children"),
        Output("box-select-toggle", "color"),
        Output("main-graph", "config", allow_duplicate=True),
        Input("box-select-toggle", "n_clicks"),
        State("store-box-select-mode", "data"),
        prevent_initial_call=True,
    )
    def toggle_box_select(n, is_active):
        new_active = not is_active
        label = f"框选模式：{'开启' if new_active else '关闭'}"
        color = "danger" if new_active else "outline-danger"
        config = {
            "displayModeBar": True,
            "displaylogo": False,
            "dragmode": "select" if new_active else "pan",
        }
        return new_active, label, color, config


    # ---- 删除选中点：弹窗确认（直接读取图表 selectedData）----
    @callback(
        Output("confirm-delete-modal", "is_open"),
        Output("confirm-delete-body", "children"),
        Output("store-selected-points", "data", allow_duplicate=True),
        Input("delete-selected", "n_clicks"),
        State("main-graph", "selectedData"),
        State("store-working-data", "data"),
        State("store-columns-info", "data"),
        State("store-box-select-mode", "data"),
        State("store-legend-hidden", "data"),
        prevent_initial_call=True,
    )
    def open_delete_confirm(n, selected_data, working_data, columns_info_json,
                            box_select_active, legend_hidden_json):
        if not box_select_active:
            raise PreventUpdate
        if not selected_data:
            raise PreventUpdate
        points = selected_data.get("points", [])
        if not points:
            raise PreventUpdate

        import pandas as pd
        df = pd.read_json(StringIO(working_data), orient="split")
        columns_info = json.loads(columns_info_json) if columns_info_json else {}
        group_column = columns_info.get("group_column")
        legend_hidden = json.loads(legend_hidden_json) if legend_hidden_json else {}

        id_col = None
        for c in ["PART_ID", "part_id"]:
            if c in df.columns: id_col = c; break
        grp_col = None
        for c in ["group", "Group", "GROUP"]:
            if c in df.columns: grp_col = c; break

        selected = []  # 要删除的点列表
        lines = [f"以下点将被去除：", ""]
        count = 0
        for pt in points:
            cd = pt.get("customdata")
            if not cd or len(cd) < 3:
                continue
            col = str(cd[0])
            grp = str(cd[1]) if cd[1] else ""
            lg = f"{col}_{grp}" if grp else col
            if legend_hidden.get(lg):
                continue
            try:
                df_idx = int(cd[2])
            except (ValueError, TypeError):
                continue
            selected.append({"col": col, "df_idx": df_idx})

            row = df.iloc[df_idx]
            pid = str(row[id_col]) if id_col else f"idx={df_idx}"
            grp_name = str(row[grp_col]) if grp_col else "-"
            xv = f"{pt.get('x', '?'):.4g}" if pt.get("x") is not None else "?"
            yv = f"{pt.get('y', '?'):.4f}" if pt.get("y") is not None else "?"
            count += 1
            if count <= 50:
                lines.append(f"  #{count}: {col} | {grp_name} | PID={pid} | x={xv} | y={yv}")
        if count > 50:
            lines.append(f"  ... 还有 {count - 50} 个")
        if count == 0:
            raise PreventUpdate

        # 暂存到 store 供确认后删除
        return True, html.Pre("\n".join(lines), style={
            "fontSize": "0.8rem", "maxHeight": "350px",
            "overflowY": "auto", "whiteSpace": "pre-wrap",
        }), json.dumps(selected)


    # ---- 确认删除 / 取消 ----
    @callback(
        Output("store-working-data", "data", allow_duplicate=True),
        Output("store-selected-points", "data", allow_duplicate=True),
        Output("confirm-delete-modal", "is_open", allow_duplicate=True),
        Input("confirm-delete", "n_clicks"),
        Input("cancel-delete", "n_clicks"),
        State("store-selected-points", "data"),
        State("store-working-data", "data"),
        prevent_initial_call=True,
    )
    def handle_delete(confirm_clicks, cancel_clicks, selected_json, working_data):
        triggered = ctx.triggered_id

        if triggered == "cancel-delete":
            return no_update, no_update, False

        if triggered == "confirm-delete":
            if not selected_json or not working_data:
                raise PreventUpdate

            import pandas as pd
            selected = json.loads(selected_json)
            df = pd.read_json(StringIO(working_data), orient="split")

            for s in selected:
                df.loc[s["df_idx"], s["col"]] = np.nan

            return df.to_json(date_format="iso", orient="split"), json.dumps([]), False

        raise PreventUpdate


    # ---- 自动去除离群点：第一步，计算候选点并弹窗 ----
    @callback(
        Output("auto-remove-modal", "is_open"),
        Output("auto-remove-body", "children"),
        Output("store-auto-remove-candidates", "data"),
        Input("auto-remove", "n_clicks"),
        State("store-working-data", "data"),
        State("store-columns-info", "data"),
        State("model-selector", "value"),
        State("column-selector", "value"),
        State("store-legend-hidden", "data"),
        prevent_initial_call=True,
    )
    def auto_remove_step1(n_clicks, working_data, columns_info_json, model_key, selected_columns, legend_hidden_json):
        if not working_data:
            raise PreventUpdate

        import pandas as pd
        from models import MODEL_INSTANCES

        df = pd.read_json(StringIO(working_data), orient="split")
        model = MODEL_INSTANCES.get(model_key)
        if not model:
            raise PreventUpdate

        legend_hidden = json.loads(legend_hidden_json) if legend_hidden_json else {}
        columns_info = json.loads(columns_info_json) if columns_info_json else {}
        group_column = columns_info.get("group_column")

        if not selected_columns:
            raise PreventUpdate

        # 找 PART_ID 列
        id_col = None
        for c in ["PART_ID", "part_id"]:
            if c in df.columns:
                id_col = c
                break

        all_candidates = []
        for col in selected_columns:
            if col not in df.columns:
                continue

            if group_column and group_column in df.columns:
                groups = sorted(df[group_column].dropna().unique())
            else:
                groups = [None]

            for grp in groups:
                grp_str = str(grp) if grp is not None else ""
                lg = f"{col}_{grp_str}" if grp_str else col
                # 跳过图例中被隐藏的组
                if legend_hidden.get(lg):
                    continue

                if grp is not None:
                    mask = df[group_column] == grp
                    samples = df.loc[mask, col].dropna()
                else:
                    samples = df[col].dropna()

                if len(samples) < 5:
                    continue
                try:
                    vals = samples.values
                    sort_idx = np.argsort(vals)
                    sorted_vals = vals[sort_idx]
                    sorted_indices = samples.index[sort_idx]

                    popt, _, _, _, _ = model.fit(sorted_vals)
                    yp = model.cdf(sorted_vals, popt)
                    yt = (np.arange(1, len(yp) + 1) - 0.3) / (len(yp) + 0.4)
                    res = np.abs(yt - yp)
                    th = 3 * np.std(res)
                    out_mask = res > th
                    if out_mask.any():
                        drop_indices = sorted_indices[out_mask]
                        drop_res = res[out_mask]
                        for i, idx in enumerate(drop_indices):
                            all_candidates.append({
                                "col": col,
                                "group": grp_str,
                                "df_idx": int(idx),
                                "value": float(df.loc[idx, col]),
                                "residual": float(drop_res[i]),
                                "part_id": str(df.loc[idx, id_col]) if id_col else "",
                            })
                except Exception:
                    continue

        if not all_candidates:
            # 没有离群点，直接提示
            import dash_bootstrap_components as dbc
            return True, dbc.Alert("未检测到离群点（所有数据残差均在 3σ 以内）。", color="success"), json.dumps([])

        # 构建确认信息：摘要 + 可滚动完整列表
        by_col = {}
        for c in all_candidates:
            by_col.setdefault(c["col"], []).append(c)

        summary_parts = [f"检测到 {len(all_candidates)} 个离群点将被去除："]
        for col, items in sorted(by_col.items()):
            summary_parts.append(f"  【{col}】{len(items)} 个点")

        # 完整列表（可滚动）
        full_lines = []
        for col, items in sorted(by_col.items()):
            full_lines.append(f"── {col}（{len(items)} 个）──")
            for it in items:
                grp_str = f"[{it.get('group', '')}] " if it.get("group") else ""
                pid_str = f"PID={it['part_id']}, " if it.get("part_id") else ""
                full_lines.append(f"  {grp_str}{pid_str}值={it['value']:.4g}, 残差={it['residual']:.4f}")
            full_lines.append("")

        import dash_bootstrap_components as dbc
        body = html.Div([
            html.Pre("\n".join(summary_parts), style={"fontSize": "0.85rem", "marginBottom": "8px"}),
            html.Hr(),
            html.Pre(
                "\n".join(full_lines),
                style={
                    "fontSize": "0.8rem", "maxHeight": "250px",
                    "overflowY": "auto", "whiteSpace": "pre-wrap",
                    "backgroundColor": "#f8f9fa", "padding": "8px",
                    "border": "1px solid #dee2e6", "borderRadius": "4px",
                },
            ),
        ])

        return True, body, json.dumps(all_candidates)


    # ---- 自动去除离群点：第二步，确认后执行 ----
    @callback(
        Output("store-working-data", "data", allow_duplicate=True),
        Output("store-selected-points", "data", allow_duplicate=True),
        Output("auto-remove-modal", "is_open", allow_duplicate=True),
        Input("confirm-auto-remove", "n_clicks"),
        Input("cancel-auto-remove", "n_clicks"),
        State("store-auto-remove-candidates", "data"),
        State("store-working-data", "data"),
        prevent_initial_call=True,
    )
    def auto_remove_step2(confirm_clicks, cancel_clicks, candidates_json, working_data):
        triggered = ctx.triggered_id

        if triggered == "cancel-auto-remove":
            return no_update, no_update, False

        if triggered == "confirm-auto-remove":
            if not candidates_json or not working_data:
                raise PreventUpdate

            import pandas as pd
            candidates = json.loads(candidates_json)
            df = pd.read_json(StringIO(working_data), orient="split")

            for c in candidates:
                df.loc[c["df_idx"], c["col"]] = np.nan

            return df.to_json(date_format="iso", orient="split"), json.dumps([]), False

        raise PreventUpdate


    # ---- 图表点击显示详情 ----
    @callback(
        Output("point-detail-panel", "children"),
        Input("main-graph", "clickData"),
    )
    def show_point_detail(click_data):
        if not click_data:
            return ""
        pts = click_data.get("points", [])
        if not pts:
            return ""
        pt = pts[0]
        cd = pt.get("customdata")
        if not cd or len(cd) < 4:
            return ""
        col = cd[0]
        grp = cd[1] if cd[1] else "-"
        pid = cd[3]
        xv = f"{pt.get('x', '?'):.4g}" if pt.get("x") is not None else "?"
        yv = f"{pt.get('y', '?'):.4f}" if pt.get("y") is not None else "?"

        import dash_bootstrap_components as dbc
        from dash import dcc
        return dbc.Card(
            dbc.CardBody(dcc.Markdown(
                f"**{col}** | Group: {grp} | PID: {pid}\n\nx = {xv}  |  y = {yv}"
            )),
            className="mt-2",
        )
