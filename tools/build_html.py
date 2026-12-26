#!/usr/bin/env python3
"""把整本手册生成一个独立的 HTML 文件，下载后可离线打开。

用法：
    pip install markdown-it-py beautifulsoup4 fonttools brotli
    python3 tools/build_html.py            # 生成 孕期手册.html
    python3 tools/build_html.py 输出路径

正文只在 Markdown 里改，改完重新运行这个脚本即可。
"""

import base64
import io
import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote

from bs4 import BeautifulSoup
from fontTools import subset
from fontTools.ttLib import TTFont
from markdown_it import MarkdownIt

from timeline import WINDOWS

ROOT = Path(__file__).resolve().parent.parent

# 目录分组：(组名, [(文件, 目录里的短标题)])
GROUPS = [
    ("孕早期", [
        ("docs/early/README.md", "逐周总览"),
        ("docs/early/nausea.md", "孕吐怎么办"),
        ("docs/early/eat.md", "该吃什么"),
        ("docs/early/avoid.md", "哪些不能吃"),
        ("docs/early/daily-life.md", "日常生活注意事项"),
        ("docs/early/medicine-vaccine.md", "用药与疫苗"),
        ("docs/early/reports.md", "报告怎么看"),
        ("docs/early/bleeding.md", "出血、腹痛和“保胎”"),
        ("docs/early/discomforts.md", "其他不适与情绪"),
    ]),
    ("孕中期", [
        ("docs/middle/README.md", "逐周总览"),
        ("docs/middle/scan.md", "大排畸怎么看"),
        ("docs/middle/gdm.md", "妊娠期糖尿病怎么吃"),
        ("docs/middle/body.md", "运动、睡觉和不适"),
        ("docs/middle/care-plan.md", "产后谁来帮忙"),
    ]),
    ("孕晚期", [
        ("docs/late/README.md", "时间线和数胎动"),
        ("docs/late/bag.md", "待产包"),
        ("docs/late/problems.md", "常见问题"),
    ]),
    ("分娩", [
        ("docs/birth/README.md", "产程和陪产"),
        ("docs/birth/pain.md", "镇痛怎么选"),
        ("docs/birth/csection.md", "剖宫产"),
    ]),
    ("产后", [
        ("docs/postpartum/README.md", "妈妈的恢复"),
        ("docs/postpartum/feeding.md", "喂养和堵奶"),
        ("docs/postpartum/newborn.md", "新生儿照护"),
        ("docs/postpartum/vaccines.md", "疫苗和体检"),
        ("docs/postpartum/back-to-work.md", "返岗"),
    ]),
    ("全程通用", [
        ("docs/start/danger-signs.md", "危险信号"),
        ("docs/checkups.md", "产检全表"),
        ("docs/screening.md", "染色体筛查怎么选"),
        ("docs/special.md", "特殊情况速查"),
        ("docs/dad/README.md", "准爸爸手册"),
        ("docs/start/weeks.md", "孕周怎么算"),
    ]),
    ("上海办事", [
        ("docs/shanghai/choose-hospital.md", "公立还是私立"),
        ("docs/shanghai/register.md", "建小卡和大卡"),
        ("docs/shanghai/money-leave.md", "费用、假期与补贴"),
    ]),
    ("辨别信息", [
        ("docs/myths.md", "常见说法核实表"),
        ("docs/start/fact-check.md", "怎么判断靠不靠谱"),
    ]),
    ("可填写的表", [
        ("templates/questions-first-visit.md", "首次产检提问清单"),
        ("templates/emergency-card.md", "紧急信息卡"),
        ("templates/checkup-record.md", "产检记录表"),
        ("templates/nausea-log.md", "孕吐与体重记录"),
        ("templates/myth-check.md", "说法核实模板"),
    ]),
    ("关于这本手册", [
        ("docs/sources.md", "来源"),
        ("docs/to-verify.md", "待核实清单"),
    ]),
]

# 每组章节的配色（对应 template.html 里的 c-xxx），以及章节页眉里月亮的圆缺
COLORS = dict(zip([g for g, _ in GROUPS], ["early", "later", "late", "birth", "post", "all", "city", "info", "form", "info"]))
MOONS = {"early": .2, "later": .5, "late": .8, "birth": 1, "post": 1}
FONT = ROOT / "tools/fonts/LXGWMarkerGothic.woff2"

# 孕 14 周以后的每周提示，内容取自各阶段概览。孕 4 到 13 周从 docs/early/README.md 的表格读取。
LATER = [
    dict(**{"from": 14, "to": 17}, todo="问医生补钙用量；中期唐筛最好在 16 到 18 周做，无创 DNA 在 22 周 + 6 天前做；去约大排畸",
         dad="报孕妇学校；商量产后谁来照顾", feel="孕吐多半缓解，精力恢复",
         links=[("染色体筛查怎么选", "screening"), ("产后谁来帮忙", "middle-care-plan")]),
    dict(**{"from": 18, "to": 19}, todo="还没做中期唐筛的，尽量在满 20 周前做；确认大排畸已约好",
         dad="留出陪做大排畸的时间", feel="可能第一次感到胎动，也有人要到 24 周",
         links=[("染色体筛查怎么选", "screening"), ("运动和常见不适", "middle-body")]),
    dict(**{"from": 20, "to": 23}, todo="做大排畸，满 24 周前完成；留意头痛、眼花、突然浮肿",
         dad="陪做大排畸；看月嫂或月子中心", feel="胎动越来越明显",
         links=[("大排畸怎么看", "middle-scan"), ("产后谁来帮忙", "middle-care-plan")]),
    dict(**{"from": 24, "to": 24}, todo="大排畸还没做的要抓紧；糖耐可以开始约了",
         dad="陪同，带好早餐", feel="腰背可能开始酸",
         links=[("糖耐怎么做", "checkups"), ("大排畸怎么看", "middle-scan")]),
    dict(**{"from": 25, "to": 27}, todo="做糖耐。前三天正常吃饭，当天空腹，预留一上午",
         dad="陪同，带好早餐；问清单位陪产假怎么申请", feel="可能腿抽筋、睡不踏实",
         links=[("糖耐怎么做", "checkups"), ("血糖高怎么吃", "middle-gdm")]),
    dict(**{"from": 28, "to": 28}, todo="糖耐还没做的要抓紧；从现在起每天留意胎动，睡觉尽量侧卧",
         dad="一起学怎么数胎动", feel="肚子明显变重",
         links=[("怎么数胎动", "late-README"), ("产检全表", "checkups")]),
    dict(**{"from": 29, "to": 32}, todo="B 超看宝宝大小、羊水、胎位和胎盘；继续每天留意胎动",
         dad="列待产包；学换尿布、拍嗝、冲奶", feel="容易气短、烧心、起夜",
         links=[("待产包", "late-bag"), ("孕晚期常见问题", "late-problems")]),
    dict(**{"from": 33, "to": 34}, todo="医生可能会查肝功能和胆汁酸；聊清楚分娩方式、无痛和陪产",
         dad="白天、晚上各走一遍去医院的路线", feel="可能浮肿、睡不好",
         links=[("镇痛怎么选", "birth-pain"), ("孕晚期常见问题", "late-problems")]),
    dict(**{"from": 35, "to": 36}, todo="医生可能建议做 GBS 筛查；待产包、证件和路线在满 36 周前全部就绪",
         dad="装好安全座椅；冰箱备好能直接热的饭菜", feel="偶尔肚子发紧",
         links=[("待产包", "late-bag"), ("产程和陪产", "birth-README")]),
    dict(**{"from": 37, "to": 40}, todo="每周一次胎心监护；记住见红、破水、规律宫缩各该怎么办",
         dad="手机 24 小时开机，不出差、不喝酒", feel="随时可能临产",
         links=[("什么时候去医院", "late-README"), ("产程和陪产", "birth-README")]),
    dict(**{"from": 41, "to": 41}, todo="联系医院。指南建议满 41 周住院引产，听医生安排",
         dad="带齐证件和待产包，陪她去医院", feel="",
         links=[("产程和陪产", "birth-README"), ("新生儿照护", "postpartum-newborn")]),
]
EARLY_LINKS = {
    4: [("该吃什么", "early-eat"), ("用药与疫苗", "early-medicine-vaccine")],
    5: [("公立还是私立", "shanghai-choose-hospital"), ("日常注意事项", "early-daily-life")],
    6: [("报告怎么看", "early-reports"), ("孕吐怎么办", "early-nausea")],
    8: [("建小卡和大卡", "shanghai-register"), ("孕吐怎么办", "early-nausea")],
    9: [("报告怎么看", "early-reports"), ("首次产检提问清单", "templates-questions-first-visit")],
    10: [("公立还是私立", "shanghai-choose-hospital"), ("建小卡和大卡", "shanghai-register")],
    11: [("染色体筛查怎么选", "screening"), ("产检全表", "checkups")],
    12: [("染色体筛查怎么选", "screening")],
    13: [("染色体筛查怎么选", "screening"), ("孕中期", "middle-README")],
}

md = MarkdownIt("commonmark", {"html": True, "breaks": True}).enable("table")


def page_id(path):
    parts = Path(path).with_suffix("").parts
    return "-".join(p for p in parts if p != "docs")


PAGES = [(f, t, page_id(f)) for _, items in GROUPS for f, t in items]
BY_PATH = {(ROOT / f).resolve(): pid for f, _, pid in PAGES}


def preprocess(path, text):
    """处理只适合在仓库里看的内容。"""
    if path.endswith("weeks.md"):
        text = re.sub(
            r"## 自动算出每个检查的日期\n.*",
            "## 自动算出每个检查的日期\n\n在[首页](#home)填入末次月经第一天，"
            "就能看到每项检查对应的日期。日期只存在你的浏览器里，不会上传。\n",
            text, flags=re.S)
    text = re.sub(r"\n## 接着读\n.*", "\n", text, flags=re.S)
    text = re.sub(r"\n## 待补充\n.*", "\n", text, flags=re.S)  # 写给维护者的清单，读者不需要
    text = re.sub(r"\n> 填好的记录请存在 `private/` 目录，不要提交到公开仓库。\n", "\n", text)
    return text.replace("，不要提交到公开仓库", "").replace("填好的不要提交到公开仓库。", "") \
               .replace("不要提交到公开仓库。", "")


def convert(path, pid):
    src = ROOT / path
    soup = BeautifulSoup(md.render(preprocess(path, src.read_text(encoding="utf-8"))), "html.parser")

    # 标题编号，供目录与搜索跳转
    heads, anchors = [], {}
    for i, h in enumerate(soup.find_all(["h2", "h3"])):
        anchors[h.get_text().strip().replace(" ", "-")] = f"{pid}--{i}"
        h["id"] = f"{pid}--{i}"

    # 链接：站内改成章节锚点，来源编号改成按钮
    for a in soup.find_all("a", href=True):
        href = a["href"]
        if href.startswith("http"):
            a["target"], a["rel"] = "_blank", "noopener"
            continue
        if href.startswith("#"):
            continue
        ref = re.search(r"sources\.md#(s\d+)$", href)
        if ref:
            b = soup.new_tag("button", attrs={"class": "ref", "type": "button", "data-s": ref[1],
                                               "aria-label": "来源 " + ref[1].upper()})
            b.string = ref[1].upper()
            a.replace_with(b)
            continue
        file, _, frag = unquote(href).partition("#")
        target = BY_PATH.get((src.parent / file).resolve())
        if not target:
            raise SystemExit(f"{path} 里的链接在网页版中没有对应章节：{href}")
        a["href"] = f"#{target}" + (f"::{frag}" if frag else "")

    # 配图：嵌进网页，离线也能看
    for img in soup.find_all("img"):
        data = base64.b64encode((src.parent / unquote(img["src"])).read_bytes()).decode()
        img["src"] = "data:image/svg+xml;base64," + data
        fig = soup.new_tag("figure", attrs={"class": "fig"})
        (img.parent if img.parent.name == "p" and len(img.parent.contents) == 1 else img).replace_with(fig)
        fig.append(img)

    # 待核标记
    for node in soup.find_all(string=re.compile("待核(?!实)")):
        if path.endswith("to-verify.md") or node.find_parent(["h1", "h2", "h3"]):
            continue
        html = re.sub(r"（待核）", '<span class="tbc">待核</span>', str(node))
        html = re.sub(r"（待核，", '<span class="tbc">待核</span>（', html)
        if html != str(node):
            node.replace_with(BeautifulSoup(html, "html.parser"))

    # 勾选项
    for n, li in enumerate(soup.find_all("li")):
        box = li.find("p") or li
        first = box.contents[0] if box.contents else None
        if isinstance(first, str) and first.lstrip().startswith("[ ]"):
            first.replace_with(first.lstrip()[3:].lstrip())
            label, span = soup.new_tag("label"), soup.new_tag("span")
            for c in list(box.contents):
                span.append(c.extract())
            label.append(soup.new_tag("input", attrs={"type": "checkbox", "data-k": f"{pid}-{n}"}))
            label.append(span)
            box.append(label)
            li["class"] = "task"

    # 表格：手机上三列以上改成逐条排列
    for t in soup.find_all("table"):
        labels = ["".join(x for x in th.find_all(string=True) if not x.find_parent(class_="tbc")).strip() for th in t.find_all("th")]
        cells = [td.get_text().strip() for td in t.select("tbody td")]
        blank = sum(not c for c in cells) > len(cells) * .4
        for tr in t.select("tbody tr"):
            for lab, td in zip(labels, tr.find_all("td")):
                td["data-l"] = lab
                cell = soup.new_tag("div")
                for c in list(td.contents):
                    cell.append(c.extract())
                if cell.contents:
                    td.append(cell)
        wrap = soup.new_tag("div", attrs={"class": "tbl" + (" blank" if blank else " stack" if len(labels) > 2 else "")})
        t.wrap(wrap)

    # 红黄绿分级区块
    for emoji, cls in (("🔴", "red"), ("🟡", "amber"), ("🟢", "green")):
        for h in soup.find_all("h2"):
            if h.get_text().startswith(emoji):
                h.string = h.get_text().replace(emoji, "").strip()
                rest = []
                for sib in list(h.next_siblings):
                    if getattr(sib, "name", None) == "h2":
                        break
                    rest.append(sib)
                sec = soup.new_tag("section", attrs={"class": f"lvl {cls}"})
                h.insert_before(sec)
                sec.append(h.extract())
                for r in rest:
                    sec.append(r.extract())

    # 来源页：让编号可以被定位
    if path.endswith("sources.md"):
        for a in soup.find_all("a", id=True):
            p = a.parent
            p["class"], p["id"] = "src", a["id"]
            a.decompose()

    h1 = soup.find("h1")
    title = h1.get_text().strip()
    h1.decompose()
    h2s = soup.find_all("h2")
    toc = ""
    if len(h2s) >= 4:
        items = "".join(f'<li><a href="#{h["id"]}">{h.get_text()}</a></li>' for h in h2s)
        toc = f'<details class="toc" open><summary>本页内容</summary><ul>{items}</ul></details>'
    return soup, title, anchors, toc


def split_title(title):
    """长标题拆成主标题和一行说明，页眉更清爽。"""
    m = re.match(r"(.{3,}?)（(.+)）(?:· (.+))?$", title) or re.match(r"(.{3,}?)：(.+)$", title)
    if m:
        return m[1], "，".join(x for x in m.groups()[1:] if x)
    m = re.match(r"(.+?) · (.+)$", title)
    return (m[1], m[2]) if m else (title, "")


def moon(f):
    """月相：f 是被照亮的比例，0 到 1。"""
    rx = round(abs(1 - 2 * f) * 100, 1)
    return f"M0-100A100 100 0 0 1 0 100A{rx} 100 0 0 {int(f > .5)} 0-100Z"


def title_font(chars):
    """只把标题用到的字嵌进网页，文件不会太大。"""
    font = TTFont(FONT)
    missing = sorted(c for c in chars if ord(c) not in font.getBestCmap() and not c.isspace())
    if missing:
        print("标题字体缺字，会改用系统字体：" + "".join(missing))
    opt = subset.Options(flavor="woff2", layout_features=["kern"], notdef_outline=True)
    sub = subset.Subsetter(opt)
    sub.populate(text="".join(chars))
    sub.subset(font)
    font.flavor, buf = "woff2", io.BytesIO()
    font.save(buf)
    return base64.b64encode(buf.getvalue()).decode()


def early_weeks():
    text = (ROOT / "docs/early/README.md").read_text(encoding="utf-8")
    out = [dict(**{"from": 0, "to": 3}, todo="这时通常还测不出来。准备怀孕的话，现在就可以开始吃叶酸",
                dad="一起戒烟、停酒", feel="多数人没有感觉", links=[("该吃什么", "early-eat"), ("孕周怎么算", "start-weeks")])]
    links = EARLY_LINKS[4]
    for line in text.splitlines():
        m = re.match(r"\| (\d+) 周 \|(.*)\|$", line)
        if m:
            w = int(m[1])
            baby, feel, todo, dad = [re.sub(r"\s*\[\[S\d+\]\]\([^)]*\)", "", c).strip() for c in m[2].split("|")]
            links = EARLY_LINKS.get(w, links)
            out.append(dict(**{"from": w, "to": w}, todo=todo, dad=dad, feel=feel, baby=baby, links=links))
    return out


def sources():
    text = (ROOT / "docs/sources.md").read_text(encoding="utf-8")
    out = {}
    for m in re.finditer(r'<a id="(s\d+)"></a>\*\*S\d+\*\* (.+)\n\[(.+?)\]\((\S+)\)\n', text):
        out[m[1]] = {"t": m[2], "n": "打开原文" + ("（PDF）" if m[3] == "PDF" else ""), "u": m[4]}
    return out


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "孕期手册.html"
    built = {pid: convert(f, pid) for f, _, pid in PAGES}
    anchors = {pid: b[2] for pid, b in built.items()}

    group_of = {page_id(f): g for g, items in GROUPS for f, _ in items}
    html = []
    for i, (f, short, pid) in enumerate(PAGES):
        soup, title, _, toc = built[pid]
        for a in soup.find_all("a", href=re.compile("::")):
            target, frag = a["href"][1:].split("::")
            a["href"] = "#" + anchors[target][frag]
        turn = ""
        if i:
            turn += f'<a href="#{PAGES[i-1][2]}"><small>上一章</small>{PAGES[i-1][1]}</a>'
        if i + 1 < len(PAGES):
            turn += f'<a href="#{PAGES[i+1][2]}"><small>下一章</small>{PAGES[i+1][1]}</a>'
        color = "danger" if pid == "start-danger-signs" else COLORS[group_of[pid]]
        phase = MOONS.get(color)
        lune = "" if phase is None else (
            '<svg class="lune" viewBox="-104 -104 208 208" aria-hidden="true"><circle r="100"/>'
            f'<path d="{moon(phase)}"/></svg>')
        name, note = split_title(title)
        note = f"<p>{note}</p>" if note else ""
        html.append(
            f'<article class="page c-{color}" id="{pid}" data-title="{name}">'
            f'<header class="band"><div class="wrap"><div><h1>{name}</h1>{note}</div>{lune}</div>'
            '<svg class="hills" viewBox="0 0 1200 260" preserveAspectRatio="none" aria-hidden="true"><use href="#hills"/></svg></header>'
            f'<div class="wrap cols{" has-toc" if toc else ""}">{toc}<div class="body">{soup}</div></div>'
            f'<nav class="turn wrap" aria-label="翻页">{turn}</nav></article>')

    def links(items):
        return "<ul>" + "".join(f'<li><a href="#{page_id(f)}">{t}</a></li>' for f, t in items) + "</ul>"

    nav = "".join(f'<details class="c-{COLORS[g]}" open><summary>{g}</summary>{links(items)}</details>'
                  for g, items in GROUPS)
    groups = "".join(f'<div class="c-{COLORS[g]}"><h3>{g}</h3>{links(items)}</div>' for g, items in GROUPS)

    weeks = early_weeks() + LATER
    covered = [w for x in weeks for w in range(x["from"], x["to"] + 1)]
    assert covered == list(range(42)), "每周提示没有覆盖 0 到 41 周"
    ids = {pid for _, _, pid in PAGES}
    assert all(i in ids for x in weeks for _, i in x["links"]), "每周提示里有失效的章节链接"

    spans = [{"n": n, "a": sw * 7 + sd, "b": ew * 7 + ed} for n, sw, sd, ew, ed in WINDOWS]
    spans.sort(key=lambda s: s["a"])
    js = lambda o: json.dumps(o, ensure_ascii=False).replace("</", "<\\/")
    page = (ROOT / "tools/template.html").read_text(encoding="utf-8")
    # 标题字体：收集所有标题、目录组名和首页用到的字
    shown = BeautifulSoup("\n".join(html), "html.parser")
    chars = set("".join(h.get_text() for h in shown.find_all(["h1", "h2"])))
    chars |= set("".join(g + "".join(t for _, t in items) for g, items in GROUPS))
    chars |= set("".join(re.findall(r"<h[12][^>]*>(.*?)</h[12]>", page))) | set("孕周")
    chars = {c for c in chars if "\u4e00" <= c <= "\u9fff"}  # 数字和标点用系统字体，更好认
    for key, val in {"NAV": nav, "GROUPS": groups, "PAGES": "\n".join(html), "FONT": title_font(chars),
                     "MOON": moon(.1),
                     "WEEKS": js(weeks), "SPANS": js(spans), "SOURCES": js(sources())}.items():
        page = page.replace("{{" + key + "}}", val)
    out.write_text(page, encoding="utf-8")
    print(f"已生成 {out}（{len(page.encode()) // 1024} KB，{len(PAGES)} 章，{len(sources())} 条来源）")


if __name__ == "__main__":
    main()
