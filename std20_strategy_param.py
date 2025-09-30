# -*- coding: utf-8 -*-
from rqalpha.api import (
    all_instruments, history_bars, order_target_percent, logger
)
import numpy as np

def create_strategy(WINDOW=20, TOP_Q=0.10, MAX_STOCKS=2000):
    """
    - 不导入 is_suspended / is_st_stock（避免不同版本 API 差异）
    - 不用 scheduler；在 handle_bar 里检测 “ISO 周号变更” 即触发周度调仓
    """

    def _rebalance(context):
        candidates, values = [], []

        for ins in context.universe:
            vols = history_bars(ins, WINDOW, '1d', 'volume')
            if vols is None or len(vols) < WINDOW:
                continue
            if np.any(np.isnan(vols)) or np.all(vols == 0):
                # 简单流动性/停牌过滤：近 WINDOW 日成交量全 0 或有缺失则跳过
                continue

            values.append(float(np.std(vols, ddof=1)))
            candidates.append(ins)

        if not candidates:
            logger.info("无候选，保持现有持仓。")
            return

        n = max(1, int(len(values) * TOP_Q))
        idx = np.argsort(-np.asarray(values))[:n]
        target = [candidates[i] for i in idx]
        w = 1.0 / len(target)

        # 清掉不在目标中的
        for s in list(context.portfolio.positions.keys()):
            if s not in target:
                order_target_percent(s, 0)

        # 目标等权
        for s in target:
            order_target_percent(s, w)

        logger.info(f"[周度调仓] W={WINDOW} TOP_Q={TOP_Q} 持仓数={len(target)}")

    def init(context):
        # stocks = [ins.order_book_id for ins in all_instruments('CS')]
        # context.universe = stocks[:MAX_STOCKS]

        # 兼容不同版本：可能返回 ['000001.XSHE', ...]，也可能返回含有 .order_book_id 属性的对象列表
        ais = all_instruments('CS')
        try:
            stocks = [getattr(ins, "order_book_id", ins) for ins in ais]
        except TypeError:
            # 万一 ais 不是可迭代（极端情况），退化为空列表
            stocks = []
        # 过滤出字符串形式的 order_book_id
        stocks = [s for s in stocks if isinstance(s, str) and len(s) > 0]
        context.universe = stocks[:MAX_STOCKS]

        context._last_year_week = None  # 记录上次调仓的 (year, week)

    def before_trading(context, bar_dict):
        pass

    def handle_bar(context, bar_dict):
        # 每天进入一次：当 ISO 周号变化，则视为本周第一个交易日 -> 调仓
        yw = (context.now.isocalendar().year, context.now.isocalendar().week)
        if context._last_year_week != yw:
            _rebalance(context)
            context._last_year_week = yw

    return init, handle_bar, before_trading
