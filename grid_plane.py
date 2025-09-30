# -*- coding: utf-8 -*-
import os
import itertools
import shutil
import pandas as pd
from datetime import datetime
from rqalpha import run_func

STRATEGY_FILE = os.path.abspath("std20_weekly_top10.py")  # 策略文件路径
OUTDIR = os.path.abspath("grid_outputs")
os.makedirs(OUTDIR, exist_ok=True)

# -------- 搜索网格 --------
GRID_WINDOW = [10, 20 ] #, 30, 60]
GRID_TOPQ = [0.05, 0.10 ] #, 0.20]
GRID_MAXHOLD = [30, 50 ] #, 80]  # 可选

START_DATE = "2019-01-01"
END_DATE   = "2019-03-01"
BENCHMARK  = "000300.XSHG"

def run_one(window, top_q, max_hold):
    tag = f"W{window}_Q{int(top_q*100):02d}_H{max_hold}"
    rundir = os.path.join(OUTDIR, tag)
    if os.path.exists(rundir):
        shutil.rmtree(rundir)
    os.makedirs(rundir, exist_ok=True)

    # 每轮将 summary 与 trades 等输出在独立文件夹
    summary_csv = os.path.join(rundir, "summary.csv")
    result_pkl  = os.path.join(rundir, "result.pkl")
    report_html = os.path.join(rundir, "report.html")

    # 用 run_func 在同一解释器内调用策略，便于传参
    config = {
        "base": {
            "start_date": START_DATE,
            "end_date": END_DATE,
            "benchmark": BENCHMARK,
            "accounts": {"stock": 1000000},
            "frequency": "1d",
            "persist": False,
            "strategy_file": STRATEGY_FILE,
            "plot": False
        },
        # 仓位与交易假设
        "mod": {
            "sys_simulation": {
                "enabled": True,
                "commission_multiplier": 1.0,
                "slippage": 0.0005
            },
            "sys_analyser": {
                "enabled": True,
                "plot": False,
                "output_file": result_pkl,
                "report": report_html,
                "summary": summary_csv
            }
        }
    }

    # 通过全局变量向策略注入参数
    global_vars = {
        "WINDOW": window,
        "TOP_Q": top_q,
        "MAX_HOLDINGS": max_hold
    }

    def run_strategy():
        # 让策略文件读取到这些全局变量
        globals().update(global_vars)
        from std20_weekly_top10 import init, handle_bar, before_trading
        return locals()

    # 执行回测
    res = run_func(init=run_strategy()["init"],
                   handle_bar=run_strategy()["handle_bar"],
                   before_trading=run_strategy()["before_trading"],
                   config=config)

    # 解析 summary
    if os.path.exists(summary_csv):
        s = pd.read_csv(summary_csv)
        s["WINDOW"] = window
        s["TOP_Q"] = top_q
        s["MAX_HOLDINGS"] = max_hold
        s["TAG"] = tag
        return s
    else:
        return pd.DataFrame([{
            "annualized_returns": None,
            "max_drawdown": None,
            "sharpe": None,
            "volatility": None,
            "WINDOW": window,
            "TOP_Q": top_q,
            "MAX_HOLDINGS": max_hold,
            "TAG": tag
        }])

def main():
    frames = []
    for w, q, h in itertools.product(GRID_WINDOW, GRID_TOPQ, GRID_MAXHOLD):
        print(f"Running: WINDOW={w}, TOP_Q={q}, MAX_HOLDINGS={h}")
        df = run_one(w, q, h)
        frames.append(df)
    allres = pd.concat(frames, ignore_index=True, sort=False)

    # 统一导出参数平原结果
    csv_path = os.path.join(OUTDIR, "param_plane.csv")
    allres.to_csv(csv_path, index=False)
    print(f"[DONE] Saved param plane to {csv_path}")

    # 生成一个以夏普为主的透视表（可视化友好）
    try:
        pv = allres.pivot_table(index="WINDOW", columns="TOP_Q", values="sharpe", aggfunc="mean")
        pv.to_csv(os.path.join(OUTDIR, "pivot_sharpe.csv"))
        print(f"[DONE] Saved pivot table (sharpe) to {os.path.join(OUTDIR, 'pivot_sharpe.csv')}")
    except Exception as e:
        print(f"[WARN] pivot failed: {e}")

if __name__ == "__main__":
    main()
