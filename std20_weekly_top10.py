import numpy as np
import pandas as pd

from rqalpha.api import (
    all_instruments, index_components, history_bars, order_target_percent,
    logger
)
from rqalpha.api import instruments

WINDOW = 20
TOP_Q = 0.10
MAX_STOCKS = 2000
MAX_HOLDINGS = 50
BENCH_INDEX = '000300.XSHG'

def _calc_std20(o):
    if o is None or len(o) < WINDOW:
        return np.nan
    return float(np.std(o, ddof=1)) if len(o) > 1 else 0.0

# 其余代码保持不变；在计算循环处用 _is_suspended/_is_st_stock（或直接移除过滤）


# ---------------- 工具函数 ----------------
def _safe_index_components(index_code):
    try:
        comps = index_components(index_code)
        if isinstance(comps, (list, tuple)) and comps and isinstance(comps[0], str):
            return list(comps)
    except Exception as e:
        logger.warn(f"index_components fallback due to: {e}")
    return None

def _safe_all_instruments():
    try:
        ins = all_instruments('CS')
        # 兼容 DataFrame / List[str] / 其他
        if hasattr(ins, 'symbol') and hasattr(ins, 'order_book_id'):
            # 可能是 DataFrame
            if 'order_book_id' in ins.columns:
                return ins['order_book_id'].tolist()
            if 'symbol' in ins.columns:
                return ins['symbol'].tolist()
        if isinstance(ins, (list, tuple)) and ins and isinstance(ins[0], str):
            return list(ins)
    except Exception as e:
        logger.warn(f"all_instruments fallback due to: {e}")
    return []

def _get_pool():
    """
    返回股票池列表。优先用沪深300成分，失败则回退到全部 A 股。
    """
    hs300 = _safe_index_components(BENCH_INDEX)
    if hs300:
        pool = hs300
    else:
        pool = _safe_all_instruments()
    # 限制规模
    if len(pool) > MAX_STOCKS:
        pool = pool[:MAX_STOCKS]
    return pool

def _weekly_rebalance_day(context):
    """
    是否为本周首次交易日（周一）：
    - 若交易所日历存在节假日跳变，以 isoweekday == 1 判别最直观
    """
    return context.now.isoweekday() == 1

def _calc_std20(o):
    # o: ndarray of volume, shape=(WINDOW,)
    if o is None or len(o) < WINDOW:
        return np.nan
    # 使用样本标准差
    return float(np.std(o, ddof=1)) if len(o) > 1 else 0.0

# ---------------- RQAlpha 标准入口 ----------------
def init(context):
    # 允许运行时通过 run_func 覆盖全局参数
    g = context.global_vars = {}
    g['WINDOW'] = globals().get('WINDOW', 20)
    g['TOP_Q'] = globals().get('TOP_Q', 0.10)
    g['MAX_STOCKS'] = globals().get('MAX_STOCKS', 2000)
    g['MAX_HOLDINGS'] = globals().get('MAX_HOLDINGS', 50)
    g['BENCH_INDEX'] = globals().get('BENCH_INDEX', '000300.XSHG')

    g['last_reb_day'] = None
    logger.info(f"[init] WINDOW={g['WINDOW']} TOP_Q={g['TOP_Q']} MAX_STOCKS={g['MAX_STOCKS']} MAX_HOLDINGS={g['MAX_HOLDINGS']}")

    # 初始股票池
    g['pool'] = _get_pool()
    logger.info(f"[init] pool size={len(g['pool'])}")

def before_trading(context):
    # 每日开盘前刷新股票池（防止成分调整）
    context.global_vars['pool'] = _get_pool()

def handle_bar(context, bar_dict):
    g = context.global_vars

    # 仅在周一调仓
    if not _weekly_rebalance_day(context):
        return

    today = context.now.date()
    if g['last_reb_day'] == today:
        return
    g['last_reb_day'] = today

    pool = list(context.global_vars['pool'])
    if not pool:
        logger.warn("Empty pool, skip rebalance.")
        return

    # 计算每只股票的 std20（过滤停牌、ST）
    records = []
    for s in pool:
        try:
            if instruments(s).suspend or instruments(s).is_st:
                continue
            vols = history_bars(s, g['WINDOW'], '1d', 'volume', skip_suspended=True, include_now=False)
            if vols is None or len(vols) < g['WINDOW']:
                continue
            std20 = _calc_std20(vols)
            if np.isfinite(std20):
                records.append((s, std20))
        except Exception:
            # 某些标的可能缺数据，忽略
            continue

    if not records:
        logger.warn("No valid records for std20.")
        return

    df = pd.DataFrame(records, columns=['order_book_id', 'std20']).sort_values('std20', ascending=False).reset_index(drop=True)

    # 选取前 TOP_Q
    k = max(1, int(len(df) * g['TOP_Q']))
    target = df.head(k)
    # 控制最大持仓数量
    if g['MAX_HOLDINGS'] is not None and k > g['MAX_HOLDINGS']:
        target = target.head(g['MAX_HOLDINGS'])

    target_set = set(target['order_book_id'].tolist())
    n = len(target_set)
    if n == 0:
        logger.warn("Empty target set after filtering.")
        return

    target_weight = 1.0 / n

    # 卖出不在目标中的持仓
    current_positions = list(context.portfolio.positions.keys())
    for s in current_positions:
        if s not in target_set:
            order_target_percent(s, 0)

    # 买入/调仓到等权
    for s in target_set:
        order_target_percent(s, target_weight)

    logger.info(f"[rebalance] holdings={n} target_weight={target_weight:.4f}")
