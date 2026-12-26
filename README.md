# 孕期手册：写给准爸爸，也给准妈妈

网上的怀孕信息太多，互相打架，还常常吓人。这本手册只想回答三个问题：

1. **现在这个阶段，该做什么？**
2. **这条信息靠不靠谱，出处在哪？**
3. **什么情况要马上去医院？**

> **先说清楚**
> - 这是整理出来的科普资料，不能代替医生。诊断、用药和检查方案，以产检医生的意见为准。
> - 内容由作者与 AI 协作整理。关键说法标了来源编号（如 [[S1]](docs/sources.md#s1)），点开能看到出处。
> - 标了「待核」的句子，是通行说法，但还没有对照原文核实，参考时请多留一分心。清单在 [待核实清单](docs/to-verify.md)。
> - 办事和报销部分以**上海**为例，其他城市流程不同。

## 在线阅读，手机也能看

### 👉 [zhiyusun.github.io/pregnant-book](https://zhiyusun.github.io/pregnant-book/)

可以搜索、调字号，填入末次月经日期后会显示你们自己的检查日历（日期只存在你的浏览器里，不会上传）。

打不开或想离线看，下载 [孕期手册.html](孕期手册.html)，用浏览器打开就行，不用联网。

正文改动后，运行 `python3 tools/build_html.py` 重新生成。

## 遇到紧急情况，先看这一页

👉 [危险信号：什么时候去急诊，什么时候打电话](docs/start/danger-signs.md)

## 按阶段看

| 阶段 | 孕周 | 内容 | 完成度 |
|---|---|---|---|
| [孕早期](docs/early/README.md) | 13 周 + 6 天以前 | 逐周要做的事、孕吐、饮食、用药、看报告、出血腹痛 | 详细版 |
| [孕中期](docs/middle/README.md) | 14 周到 27 周 + 6 天 | 筛查选择、大排畸、糖耐、胎动 | 概览版 |
| [孕晚期](docs/late/README.md) | 28 周以后 | 数胎动、待产包、何时去医院 | 概览版 |
| [分娩](docs/birth/README.md) | 临产到出院 | 产程、镇痛、陪产、新生儿手续 | 概览版 |
| [产后](docs/postpartum/README.md) | 产后 42 天内为主 | 妈妈恢复、情绪、新生儿照护 | 概览版 |

## 按问题查

**孕早期最常用**
- [孕吐怎么办](docs/early/nausea.md)
- [该吃什么](docs/early/eat.md)
- [哪些不能吃，哪些被冤枉了](docs/early/avoid.md)
- [日常生活注意事项](docs/early/daily-life.md)：运动、出行、宠物、护肤、装修、性生活
- [用药与疫苗](docs/early/medicine-vaccine.md)
- [报告怎么看：B 超单和抽血单](docs/early/reports.md)
- [出血、腹痛和“保胎”](docs/early/bleeding.md)
- [其他常见不适与情绪](docs/early/discomforts.md)

**全程通用**
- [产检全表：每次查什么、怎么准备](docs/checkups.md)
- [染色体筛查怎么选：NT、唐筛、无创和羊穿](docs/screening.md)
- [准爸爸手册](docs/dad/README.md)
- [孕周和预产期怎么算](docs/start/weeks.md)
- [怎么判断一条信息靠不靠谱](docs/start/fact-check.md)
- [常见说法核实表](docs/myths.md)

**上海办事**
- [公立还是私立：怎么选分娩医院](docs/shanghai/choose-hospital.md)
- [建小卡、建大卡](docs/shanghai/register.md)，含外地户籍怎么办
- [费用、假期与补贴](docs/shanghai/money-leave.md)

## 可以直接用的工具

- [首次产检提问清单](templates/questions-first-visit.md)
- [产检记录表](templates/checkup-record.md)
- [紧急信息卡](templates/emergency-card.md)
- [孕吐与体重记录表](templates/nausea-log.md)
- `tools/timeline.py`：输入末次月经日期，算出每个检查的日期区间

  ```bash
  python3 tools/timeline.py 2027-01-01
  ```

## 参与完善

欢迎指出错误、补充来源。写作和核实规则见 [CONTRIBUTING.md](CONTRIBUTING.md)。请不要提交任何人的姓名、检查单、末次月经日期等个人信息。
