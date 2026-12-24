#!/usr/bin/env python3
"""按末次月经第一天，推算孕周和各项检查的日期区间。

用法：
    python3 tools/timeline.py 2027-01-01
    python3 tools/timeline.py 2027-01-01 --today 2027-02-15
    python3 tools/timeline.py 2027-01-01 --markdown

只在本机计算，不联网，不保存。适用于周期约 28 天的单胎妊娠；
如果医生按 B 超调整了预产期，以医生的为准（可用 --due 指定）。
"""

import argparse
from datetime import date, timedelta

# (名称, 起始周, 起始天, 结束周, 结束天)，结束日当天包含在内
WINDOWS = [
    ("B 超确认宫内怀孕", 6, 0, 8, 0),
    ("建小卡（最晚）", 6, 0, 12, 6),
    ("NT 检查", 11, 0, 13, 6),
    ("无创 DNA（如选择）", 12, 0, 22, 6),
    ("中期唐筛（如选择）", 15, 0, 20, 0),
    ("大排畸 B 超", 20, 0, 24, 0),
    ("糖耐 OGTT", 24, 0, 28, 0),
    ("孕晚期 B 超", 29, 0, 32, 6),
    ("GBS 筛查（医生建议时）", 35, 0, 37, 0),
    ("待产包和路线就绪（最晚）", 34, 0, 36, 0),
    ("每周胎心监护", 37, 0, 41, 0),
]


def at(lmp, weeks, days=0):
    """返回孕 weeks 周 + days 天对应的日期。"""
    return lmp + timedelta(weeks=weeks, days=days)


def gestation(lmp, day):
    """返回 (周, 天)。"""
    return divmod((day - lmp).days, 7)


def span(sw, sd, ew, ed):
    def one(w, d):
        return f"{w} 周" + (f" + {d} 天" if d else "")
    return f"{one(sw, sd)} 到 {one(ew, ed)}"


def main():
    parser = argparse.ArgumentParser(description="推算孕期时间表")
    parser.add_argument("lmp", type=date.fromisoformat, help="末次月经第一天，如 2027-01-01")
    parser.add_argument("--today", type=date.fromisoformat, default=date.today())
    parser.add_argument("--due", type=date.fromisoformat, help="医生按 B 超确定的预产期")
    parser.add_argument("--markdown", action="store_true", help="输出 Markdown 表格")
    args = parser.parse_args()

    lmp = args.due - timedelta(days=280) if args.due else args.lmp
    due = at(lmp, 40)
    weeks, days = gestation(lmp, args.today)

    if (args.today - lmp).days < 0:
        parser.error("末次月经日期晚于今天，请检查")
    if weeks >= 44:
        parser.error("推算孕周已超过 44 周，请检查日期")

    print(f"今天 {args.today}：孕 {weeks} 周 + {days} 天")
    print(f"预产期：{due}")
    print()

    if args.markdown:
        print("| 事项 | 孕周 | 开始 | 结束 | 状态 |")
        print("|---|---|---|---|---|")
    for name, sw, sd, ew, ed in WINDOWS:
        start, end = at(lmp, sw, sd), at(lmp, ew, ed)
        if args.today > end:
            state = "已过"
        elif args.today >= start:
            state = "进行中"
        else:
            state = f"{(start - args.today).days} 天后开始"
        row = (name, span(sw, sd, ew, ed), str(start), str(end), state)
        if args.markdown:
            print("| " + " | ".join(row) + " |")
        else:
            print(f"{start} 到 {end}  {name}（{row[1]}）  {state}")


if __name__ == "__main__":
    main()
