"""导出相关回调"""
import json
import io
import pandas as pd
from dash import Input, Output, State, callback, dcc
from dash.exceptions import PreventUpdate


def register():
    @callback(
        Output("download-component", "data"),
        Input("export-params", "n_clicks"),
        State("store-fit-results", "data"),
        prevent_initial_call=True,
    )
    def export_csv(n_clicks, fit_results_json):
        if not fit_results_json:
            raise PreventUpdate
        results = json.loads(fit_results_json)
        rows = []
        for key, info in results.items():
            row = {
                "列": info["col"],
                "分组": info.get("group", ""),
                "模型": info["model"],
                "R²": info["r_squared"],
                "样本数": info["n"],
                "均值": info["mean"],
                "标准差": info["std"],
                "最小值": info.get("min", ""),
                "最大值": info.get("max", ""),
                "中位数": info.get("median", ""),
            }
            for pname, pval in info.get("params", {}).items():
                row[pname] = pval
            if info.get("limit_val") is not None:
                row["limit"] = info["limit_val"]
            if info.get("f_limit") is not None:
                row["F(limit)"] = info["f_limit"]
            rows.append(row)
        df = pd.DataFrame(rows)
        buf = io.BytesIO()
        df.to_csv(buf, index=False, encoding="utf-8-sig")
        buf.seek(0)
        return dcc.send_bytes(buf.getvalue(), "拟合参数.csv")
