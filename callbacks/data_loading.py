"""数据加载相关回调"""
import json
import io
import base64
import pandas as pd
from dash import Input, Output, State, callback, ctx, dcc, html
import dash
import dash_bootstrap_components as dbc
from dash.exceptions import PreventUpdate

from utils import detect_columns, generate_test_data, default_test_path


def register():
    @callback(
        Output("store-raw-data", "data"),
        Output("store-working-data", "data"),
        Output("store-original-data", "data"),
        Output("store-columns-info", "data"),
        Output("upload-info", "children"),
        Output("sheet-selector-container", "style"),
        Output("sheet-selector", "options"),
        Output("sheet-selector", "value"),
        Input("upload-data", "contents"),
        Input("generate-test-data", "n_clicks"),
        Input("sheet-selector", "value"),
        State("upload-data", "filename"),
        State("store-raw-data", "data"),
        State("store-working-data", "data"),
    )
    def handle_data_loading(contents, gen_clicks, sheet_value, filename, raw_data, working_data):
        triggered = ctx.triggered_id

        # ---- 生成测试数据 ----
        if triggered == "generate-test-data":
            p = default_test_path()
            generate_test_data(p)
            df = pd.read_csv(p)
            info = detect_columns(df)
            data_json = df.to_json(date_format="iso", orient="split")
            return (
                data_json, data_json, data_json,
                json.dumps(info),
                f"✅ 已生成测试数据: {len(df)} 行 × {len(df.columns)} 列",
                {"display": "none"}, [], None,
            )

        # ---- Sheet 切换（Excel 多 sheet） ----
        if triggered == "sheet-selector" and sheet_value and raw_data:
            # 重新从 session 读取原始文件信息并解析对应 sheet
            # 这个逻辑较简单：raw_data 存的是完整 Excel 的 sheet→DataFrame 映射
            raw = json.loads(raw_data)
            if sheet_value in raw:
                df = pd.read_json(StringIO(raw[sheet_value]), orient="split")
            else:
                raise PreventUpdate
            info = detect_columns(df)
            data_json = df.to_json(date_format="iso", orient="split")
            return (
                data_json, data_json, data_json,
                json.dumps(info),
                f"✅ 已加载 Sheet: {sheet_value} — {len(df)} 行 × {len(df.columns)} 列",
                {"display": "block"}, [], sheet_value,
            )

        # ---- 文件上传 ----
        if contents is None:
            raise PreventUpdate

        content_type, content_string = contents.split(",")
        decoded = base64.b64decode(content_string)

        ext = filename.rsplit(".", 1)[-1].lower() if filename else ""

        try:
            if ext == "csv":
                df = pd.read_csv(io.BytesIO(decoded))
                sheet_style = {"display": "none"}
                sheet_options = []
                sheet_val = None
                raw_store = df.to_json(date_format="iso", orient="split")
            elif ext in ("xls", "xlsx"):
                xls = pd.ExcelFile(io.BytesIO(decoded))
                sheets = xls.sheet_names
                if len(sheets) == 1:
                    df = pd.read_excel(io.BytesIO(decoded), sheet_name=sheets[0])
                    sheet_style = {"display": "none"}
                    sheet_options = []
                    sheet_val = None
                    raw_store = df.to_json(date_format="iso", orient="split")
                else:
                    # 多个 sheet：先展示 selector
                    sheet_style = {"display": "block"}
                    sheet_options = [{"label": s, "value": s} for s in sheets]
                    sheet_val = sheets[0]
                    df = pd.read_excel(io.BytesIO(decoded), sheet_name=sheets[0])
                    # raw_data 存所有 sheet 的 JSON，以便后续切换
                    raw_store = json.dumps({
                        s: pd.read_excel(io.BytesIO(decoded), sheet_name=s)
                        .to_json(date_format="iso", orient="split")
                        for s in sheets
                    })
            else:
                return (
                    None, None, None, None,
                    f"❌ 不支持的文件格式: .{ext}",
                    {"display": "none"}, [], None,
                )
        except Exception as e:
            return (
                None, None, None, None,
                f"❌ 读取文件失败: {str(e)}",
                {"display": "none"}, [], None,
            )

        info = detect_columns(df)
        data_json = df.to_json(date_format="iso", orient="split")
        return (
            raw_store, data_json, data_json,
            json.dumps(info),
            f"✅ 已加载: {filename} — {len(df)} 行 × {len(df.columns)} 列",
            sheet_style, sheet_options, sheet_val,
        )


    @callback(
        Output("store-working-data", "data", allow_duplicate=True),
        Output("store-selected-points", "data"),
        Input("restore-data", "n_clicks"),
        State("store-original-data", "data"),
        prevent_initial_call=True,
    )
    def restore_data(n_clicks, original_data):
        if not original_data:
            raise PreventUpdate
        return original_data, json.dumps([])


    @callback(
        Output("column-selector", "options"),
        Output("column-selector", "value"),
        Output("column-hint", "children"),
        Input("store-columns-info", "data"),
        prevent_initial_call=True,
    )
    def update_column_options(columns_info_json):
        if not columns_info_json:
            raise PreventUpdate
        info = json.loads(columns_info_json)
        value_columns = info.get("value_columns", [])
        options = [{"label": c, "value": c} for c in value_columns]
        hint = f"共 {len(value_columns)} 列，选中要显示的列后开始拟合" if value_columns else ""
        return options, [], hint


    @callback(
        Output("limit-inputs-container", "children"),
        Input("column-selector", "value"),
        State("store-limit-values", "data"),
    )
    def build_limit_inputs(selected_columns, limit_values_json):
        """为每个选中的列生成 limit 输入框"""
        from dash import dcc, html
        if not selected_columns:
            return [html.Small("选中显示列后在此设置各列的 limit 值", className="text-muted")]

        limit_values = json.loads(limit_values_json) if limit_values_json else {}
        inputs = []
        for col in selected_columns:
            val = limit_values.get(col)
            inputs.append(
                dbc.Row(
                    [
                        dbc.Col(dbc.Label(col, className="small text-truncate"), width=5),
                        dbc.Col(
                            dcc.Input(
                                id={"type": "limit-col-input", "column": col},
                                type="number", placeholder="limit",
                                value=val,
                                size="sm",
                                style={"width": "100%"},
                            ),
                            width=7,
                        ),
                    ],
                    className="mb-1",
                )
            )
        return inputs


    @callback(
        Output("store-limit-values", "data"),
        Input({"type": "limit-col-input", "column": dash.dependencies.ALL}, "value"),
        State("store-limit-values", "data"),
        State("column-selector", "value"),
        prevent_initial_call=True,
    )
    def update_limit_values(values, current_json, selected_columns):
        """更新按列 limit 值存储"""
        from dash import ctx
        current = json.loads(current_json) if current_json else {}
        if not ctx.triggered_id or not selected_columns:
            return json.dumps(current)

        # pattern-matching: ctx.triggered_id 是 {"type":"limit-col-input","column":"IDSS1"}
        # values 是按 selected_columns 顺序的值列表
        triggered_col = ctx.triggered_id.get("column")
        if triggered_col and values:
            idx = list(selected_columns).index(triggered_col) if triggered_col in selected_columns else -1
            if idx >= 0 and idx < len(values):
                current[triggered_col] = values[idx]

        return json.dumps(current)
