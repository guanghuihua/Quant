# 通过如下命令来运行回测
# rqalpha run -f ./examples/buy_and_hold.py -s 2016-06-01 -e 2016-12-01 --account stock 100000 --benchmark 000300.XSHG


# 想要以图形的方式查看回测的结果， 则增加 --plot 参数
# rqalpha run -f ./examples/buy_and_hold.py -s 2016-06-01 -e 2016-12-01 --account stock 100000 --benchmark 000300.XSHG --plot


# 如果想把回测的数据保存下来，可以通过 -o 参数将结果保存成 pkl 文件。
# rqalpha run -f ./examples/buy_and_hold.py -s 2016-06-01 -e 2016-12-01 --account stock 100000 --benchmark 000300.XSHG --plot -o result.pkl



# rqalpha run -f std20_weekly_top10.py \
#   -s 2019-01-01 -e 2021-06-31 \
#   -bm 000300.XSHG \
#   -a stock 1000000 \
#   -cm 1.0 \
#   -sp 0.0005 \
#   --report output/report_std20.html \
#   -o output/result_std20.pkl \
#   -p False

#!/usr/bin/env bash
set -e

START="2019-01-01"
END="2019-03-31"   # 确保是合法日历日期
STRATEGY="std20_weekly_top10.py"

rqalpha run -f "$STRATEGY" \
  -s "$START" -e "$END" \
  -bm 000300.XSHG \
  -cm 1.0 \
  -a stock 1000000 \
  --slippage 0.0005 \
  --report output/report_std20.html \
  -o output/result_std20.pkl \
  --plot
