# -*- coding: utf-8 -*-
"""
生成 https://jichangtuijian2027.github.io 的新版纯静态站点。

用法：
    python build/build.py

输入：
    build/airports.json     机场数据
    build/assets/site.css   新站样式
    build/assets/site-search.js  站内搜索脚本
    source/origin-site/     原站静态文件（保留旧目录与链接）

输出：
    site/                   可直接推送到 jichangtuijian2027.github.io 仓库
"""
import json
import os
import re
import shutil
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = Path(__file__).resolve().parent
SRC_ORIGIN = Path(os.environ.get("LEGACY_DIR", ROOT / "source" / "origin-site"))
OUT = Path(os.environ.get("SITE_OUT", ROOT / "site"))

SITE = "https://jichangtuijian2027.github.io"
SITE_NAME = "机场推荐 2027"
BRAND_SUB = "性价比机场大盘点"

DATA = json.loads((BUILD / "airports.json").read_text(encoding="utf-8"))
AIRPORTS = DATA["airports"]
UPDATED = DATA["updated"]
UPDATED_CN = UPDATED.replace("-", " 年 ", 1).replace("-", " 月 ", 1) + " 日"

# 友情链接（首页与全站不出现机场官网外链，友链只放同类站点）
FRIEND_LINKS = [
    (
        "宝可梦加速器官网入口",
        "https://baokemengjiasuqi.github.io/",
        "宝可梦加速器官方站点：入门套餐月付 ¥8.8 起，IEPL / IPLC 专线与直连线路，解锁流媒体与 AI。",
        "宝可梦",
    ),
    (
        "2026 低价机场推荐",
        "https://youzhijichang.github.io/",
        "另一个机场推荐站点：红杏云、宝可梦云、飞鸟云等低价机场的横向比较与入口整理。",
        "有机",
    ),
]

# 标签：按站内 16 家机场的客观特征归类，点进标签页看对应机场
TAGS = [
    ("yiyuan", "一元机场", "月付一块到几块的极限低价档，适合当备用机。", ["feiniaoyun", "liangxinyun"]),
    ("zhuanxian", "专线机场", "IEPL / IPLC 专线机型，晚高峰稳定性最好。", ["baokemeng", "flywarp", "guangnianti", "wuguijiasu", "edgenova", "hongxingyun", "sujie"]),
    ("iepl", "IEPL 专线", "走内网专线、避开公网拥堵的机型。", ["baokemeng", "flywarp", "wuguijiasu", "edgenova", "hongxingyun", "sujie"]),
    ("daliuliang", "大流量", "流量给得足，适合看片与家庭合用。", ["wangjikuaiche", "liangxinyun", "jisuyun", "xiaohuangya", "hongxingyun", "beibeiyun"]),
    ("ai", "AI 解锁", "写明支持 ChatGPT / Claude 等 AI 服务的机型。", ["m78xingyun", "hongxingyun", "edgenova", "sujie", "wangjikuaiche", "xiaohuangya", "beibeiyun"]),
    ("dijia", "低价机场", "月付折算 10 元以内，先试水再决定。", ["feiniaoyun", "liangxinyun", "m78xingyun", "baokemeng"]),
    ("emby", "送 Emby", "附带影视库的机型，看片党优先。", ["m78xingyun", "wuguijiasu", "hongxingyun"]),
    ("buxianshebei", "不限设备", "不限制同时在线设备数量。", ["feiniaoyun", "m78xingyun", "guangnianti", "xiaohuangya", "wuguijiasu", "wangjikuaiche", "hongxingyun", "sujie"]),
    ("beiyong", "备用机", "适合当第二个机场，断线时救急。", ["feiniaoyun", "liangxinyun", "maoyun"]),
    ("hysteria2", "Hysteria2 协议", "弱网环境下表现更好的协议机型。", ["feiniaoyun", "wuguijiasu", "baokemeng", "hongxingyun"]),
    ("xianggang", "香港节点", "带香港节点的机型。", ["feiniaoyun", "baokemeng", "wuguijiasu", "hongxingyun", "xiaohuangya", "beibeiyun"]),
    ("xinjichang", "新机场", "开业时间不长、长期稳定性还要观察的机型。", ["sujie", "wuguijiasu"]),
]

BY_SLUG = {a["slug"]: a for a in AIRPORTS}

YEAR_TOP3 = ["baokemeng", "keleyun", "wangjikuaiche"]

COMMENTS_FILE = BUILD / "comments.json"
COMMENTS = {}
if COMMENTS_FILE.is_file():
    COMMENTS = {k: v for k, v in json.loads(COMMENTS_FILE.read_text(encoding="utf-8")).items() if not k.startswith("_")}

UTTERANCES_REPO = "jichangtuijian2027/jichangtuijian2027.github.io"


def comments_of(slug):
    return COMMENTS.get(slug, [])


GH_FILE = BUILD / "github-comments.json"
GH_PAGES = {}
if GH_FILE.is_file():
    try:
        GH_PAGES = json.loads(GH_FILE.read_text(encoding="utf-8")).get("pages", {})
    except json.JSONDecodeError:
        GH_PAGES = {}


def gh_of(slug):
    return GH_PAGES.get(slug, {}).get("comments", [])


def gh_count(slug):
    return len(gh_of(slug))


def fmt_gh_time(iso):
    try:
        dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
        return dt.astimezone(timezone(timedelta(hours=8))).strftime("%Y-%m-%d %H:%M")
    except (ValueError, AttributeError):
        return iso or ""


URL_RE = re.compile(r"(https?://[^\s<\"']+)")


def render_gh_text(text):
    safe = esc(text or "")
    safe = URL_RE.sub(
        lambda m: f'<a href="{m.group(1)}" target="_blank" rel="noopener noreferrer">{m.group(1)}</a>',
        safe,
    )
    return safe.replace("\n", "<br>")


def gh_items(items):
    html = ""
    for c in items:
        initial = esc((c.get("user") or "?")[:1].upper())
        src = c.get("url") or ""
        src_link = (
            f'<a class="cmt-src" href="{esc(src)}" target="_blank" rel="noopener">原文 ↗</a>'
            if src else ""
        )
        html += f"""
      <li class="cmt">
        <span class="cmt-avatar">{initial}</span>
        <div class="cmt-body">
          <div class="cmt-head"><b>{esc(c.get('user', 'github-user'))}</b><time>{fmt_gh_time(c.get('time'))}</time>{src_link}</div>
          <p>{render_gh_text(c.get('text', ''))}</p>
        </div>
      </li>"""
    return html


def esc(text):
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


# --------------------------------------------------------------------------
# 通用片段
# --------------------------------------------------------------------------
HEADER_TPL = """
<header class="site-header">
  <div class="wrap header-inner">
    <a class="brand" href="/">
      <span class="brand-mark">J</span>
      <span>机场推荐 2027<small>{brand_sub}</small></span>
    </a>
    <nav class="nav" aria-label="主导航">
      <a href="/" {a_home}>首页</a>
      <a href="/jctj2027/" {a_topic}>机场专题</a>
      <a href="/jctj2027/#rank" {a_rank}>价格榜</a>
      <a href="/categories/" {a_cat}>分类</a>
      <a href="/tags/" {a_tag}>标签</a>
      <a href="/archives/">站点地图</a>
      <a href="/links/">友情链接</a>
      <button class="search-trigger" type="button" data-search-open aria-label="站内搜索">
        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"
             stroke-linecap="round" aria-hidden="true">
          <circle cx="11" cy="11" r="7"></circle>
          <path d="m20 20-3.5-3.5"></path>
        </svg>
        <span>搜索</span><kbd>Ctrl K</kbd>
      </button>
    </nav>
  </div>
</header>
"""

FOOTER_TPL = """
<footer class="site-footer">
  <div class="wrap">
    <div class="footer-inner">
      <div class="footer-brand">
        <strong>机场推荐 2027 · 性价比机场大盘点</strong>
        <span>整理自公开资料的机场信息汇总，价格、套餐、节点以各官网实时信息为准。最近更新：{updated}。</span>
      </div>
      <div class="footer-links">
        <a href="/">首页</a>
        <a href="/jctj2027/">机场专题</a>
        <a href="/jctj2027/#rank">价格榜</a>
        <a href="/categories/">分类</a>
        <a href="/tags/">标签</a>
        <a href="/archives/">站点地图</a>
        <a href="/links/">友情链接</a>
      </div>
    </div>
    <p class="footer-legal">
      本站仅作信息整理与个人使用记录，不构成购买建议，与所推荐服务商无隶属关系。所收录服务均由第三方运营，
      请遵守所在地法律法规，合理合法使用网络。套餐、价格、线路、优惠码随时可能变动，购买前请以官网为准。
    </p>
  </div>
</footer>
<script src="/js/search-index.js"></script>
<script src="/js/site-search.js" defer></script>
"""


def page(title, desc, body, canonical, keywords="", active=""):
    marks = {
        "home": 'class="is-active"' if active == "home" else "",
        "topic": 'class="is-active"' if active == "topic" else "",
        "rank": 'class="is-active"' if active == "rank" else "",
        "cat": 'class="is-active"' if active == "cat" else "",
        "tag": 'class="is-active"' if active == "tag" else "",
    }
    header = HEADER_TPL.format(
        brand_sub=BRAND_SUB,
        a_home=marks["home"],
        a_topic=marks["topic"],
        a_rank=marks["rank"],
        a_cat=marks["cat"],
        a_tag=marks["tag"],
    )
    footer = FOOTER_TPL.format(updated=UPDATED)
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="keywords" content="{esc(keywords)}">
<meta name="theme-color" content="#060a12">
<link rel="icon" href="/img/fluid.png">
<link rel="apple-touch-icon" href="/img/fluid.png">
<link rel="canonical" href="{SITE}{canonical}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{SITE_NAME}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{SITE}{canonical}">
<meta name="twitter:card" content="summary_large_image">
<link rel="stylesheet" href="/css/site.css">
</head>
<body>
{header}
<main>
{body}
</main>
{footer}
</body>
</html>
"""


def badge_class(text):
    if "谨慎" in text:
        return "tag tag-warn"
    if text in ("一元机场", "极限性价比", "流量王"):
        return "tag tag-gold"
    return "tag tag-brand"


def cmt_items(items):
    html = ""
    for c in items:
        initial = esc(c["user"][:1].upper())
        html += f"""
      <li class="cmt">
        <span class="cmt-avatar">{initial}</span>
        <div class="cmt-body">
          <div class="cmt-head"><b>{esc(c["user"])}</b><time>{esc(c["time"])}</time></div>
          <p>{esc(c["text"])}</p>
        </div>
      </li>"""
    return html


def comments_panel(a, link=True):
    slug = a["slug"]
    seed_all = comments_of(slug)
    gh_all = gh_of(slug)
    if seed_all:
        body = cmt_items(seed_all[-2:])
    elif gh_all:
        body = gh_items(gh_all[-2:])
    else:
        body = '<li class="cmt-empty">还没有评论，去评论页写第一条。</li>'
    more = (
        f'<div class="cmt-more"><a class="btn btn-ghost" href="/jctj2027/{slug}-pl.html#write">'
        f'查看全部评论 · 我要评论 →</a></div>'
        if link
        else ""
    )
    return f"""
  <div class="panel" id="comments">
    <h2>用户评论
      <span class="cmt-count-pill">精选 {len(seed_all)}</span>
      <span class="cmt-count-pill cmt-count-gh">GitHub 讨论 {len(gh_all)}</span>
    </h2>
    <ul class="cmt-list">{body}
    </ul>{more}
  </div>"""


def card(a, rank=None, show_price=True):
    tags = "".join(f'<span class="{badge_class(b)}">{esc(b)}</span>' for b in a["badges"])
    rank_html = f'<span class="card-rank">NO.{rank:02d}</span>' if rank else ""
    price_html = f'<span class="card-price">{esc(a["price"])}</span>' if show_price else ""
    return f"""
    <article class="card">
      {rank_html}
      <div class="card-top">
        <h3><a href="/jctj2027/{a['slug']}.html">{esc(a['name'])}</a></h3>
        {price_html}
      </div>
      <p class="card-desc">{esc(a['summary'])}</p>
      <div class="card-meta">{tags}<span class="tag">{esc(a['line'])}</span></div>
    </article>"""


# --------------------------------------------------------------------------
# 首页
# --------------------------------------------------------------------------
def build_home():
    ordered = sorted(AIRPORTS, key=lambda x: x["price_num"])
    top3 = [BY_SLUG[s] for s in YEAR_TOP3 if s in BY_SLUG]
    podium = "".join(
        f"""
      <article class="podium-card">
        <span class="medal">{['🥇', '🥈', '🥉'][i]}</span>
        <h3><a href="/jctj2027/{a['slug']}.html">{esc(a['name'])}</a></h3>
        <span class="p-price">{esc(a['price'])} · {esc(a['line'])}</span>
        <p>{esc(a['summary'])}</p>
      </article>"""
        for i, a in enumerate(top3)
    )

    cards = "".join(card(a, rank=i + 1) for i, a in enumerate(ordered))

    body = f"""
<section class="hero">
  <div class="wrap">
    <span class="eyebrow"><span class="dot"></span>2026 — 2027 · 榜单持续更新</span>
    <h1>2026-2027<br><span class="grad">性价比机场大盘点</span></h1>
    <p class="hero-sub">
      把一年来用过的、测过的、被读者反复问到的机场整理成一张清单：先看价格，再看线路，最后看它到底适合谁。
      所有结论都写在站内，不跳外链，先把功课做透。
    </p>
    <div class="hero-actions">
      <a class="btn btn-primary" href="/jctj2027/">进入机场专题 →</a>
      <a class="btn btn-ghost" href="/jctj2027/#rank">先看价格榜</a>
      <button class="btn btn-ghost" type="button" data-search-open>搜索站内内容</button>
    </div>
    <div class="stats">
      <div class="stat"><b>{len(AIRPORTS)}</b><span>收录机场</span></div>
      <div class="stat"><b>¥1</b><span>最低月付档</span></div>
      <div class="stat"><b>40+</b><span>覆盖国家与地区</span></div>
      <div class="stat"><b>{UPDATED[5:]}</b><span>最近更新时间</span></div>
    </div>
  </div>
</section>

<hr class="rule">

<section class="section">
  <div class="wrap">
    <div class="section-head">
      <h2>这一年的前三名</h2>
      <p>综合线路稳定性、流量套餐、口碑与性价比选出的三家：宝可梦加速、可乐云、网际快车。点进去看缺点和套餐再决定。</p>
    </div>
    <div class="podium">{podium}
    </div>
  </div>
</section>

<section class="section" id="all">
  <div class="wrap">
    <div class="section-head">
      <h2>全部 {len(AIRPORTS)} 家机场</h2>
      <p>月付折算价从低到高排列。首页只给站内详情页，官网入口都放在专题和各机场页里。</p>
    </div>
    <div class="grid">{cards}
    </div>
  </div>
</section>

<section class="section">
  <div class="wrap">
    <div class="section-head">
      <h2>按需求挑，三句话讲完</h2>
      <p>大部分人的真实需求其实只有四种，先对号入座，比逐家对比省事得多。</p>
    </div>
    <div class="steps">
      <div class="step">
        <h3>只想花几块钱</h3>
        <p>飞鸟云 12 元一年的传家宝、良心云 6 元 1000G，属于“丢了也不心疼”的备用机。缺点是晚高峰会掉速。</p>
      </div>
      <div class="step">
        <h3>要稳定能干活</h3>
        <p>红杏云、edgenova、光年梯、Flywarp 这类 IEPL / IPLC 专线，20 元上下，晚高峰表现差别肉眼可见。</p>
      </div>
      <div class="step">
        <h3>看片与 AI 解锁</h3>
        <p>网际快车流量最猛，M78 星云和乌龟加速送 Emby；用 ChatGPT / Claude 优先挑写明“全平台 AI 解锁”的档位。</p>
      </div>
    </div>
  </div>
</section>

<section class="section">
  <div class="wrap">
    <div class="section-head">
      <h2>更新日志</h2>
      <p>每次改动都留痕，方便你判断这份榜单是不是还在维护。</p>
    </div>
    <div class="panel">
      <ul class="pros" style="list-style:none">
        <li>2026-12-26：新增贝贝云套餐与使用须知；年度前三调整为宝可梦加速、可乐云、网际快车。</li>
        <li>2026-12-26：整站改版为纯静态设计，新增 <a href="/jctj2027/">机场专题</a> 与站内搜索，重排价格榜，剔除 Mitce 相关介绍。</li>
        <li>2026-09-07：移除杜卡迪，增加网际快车，同步更新机场最新稳定入口。</li>
        <li>2026-06-24：新增“一般不用梯子可直接进入的机场”版块，清理失效条目。</li>
        <li>2026-04-23：更新 M78 星云优惠码与红杏云信息。</li>
        <li>2026-04-15：全新发布 2026 年性价比机场推荐指南。</li>
      </ul>
    </div>
    <p class="notice"><strong>提醒：</strong>本站不卖机场、不带充值，所有官网入口都在专题页内。<a href="/jctj2027/">去专题看完整榜单 →</a></p>
  </div>
</section>
"""
    return page(
        "2026-2027 性价比机场大盘点 | 便宜机场、一元机场与专线推荐",
        "2026-2027 年性价比机场大盘点：收录 %d 家便宜机场、一元机场与 IEPL/IPLC 专线机场，按月付价格排序，附线路、协议、AI 解锁与优缺点。" % len(AIRPORTS),
        body,
        "/",
        "性价比机场,便宜机场,一元机场,专线机场,机场推荐2027,IEPL,IPLC",
        active="home",
    )


# --------------------------------------------------------------------------
# jctj2027 专题页
# --------------------------------------------------------------------------
def build_topic():
    ordered = sorted(AIRPORTS, key=lambda x: x["price_num"])
    rows = "".join(
        f"""
        <tr>
          <td class="num">{i + 1:02d}</td>
          <td><a href="/jctj2027/{a['slug']}.html">{esc(a['name'])}</a></td>
          <td class="price">{esc(a['price'])}</td>
          <td>{esc(a['line'])}</td>
          <td>{esc(a['ai'])}</td>
          <td>{esc(a['devices'])}</td>
        </tr>"""
        for i, a in enumerate(ordered)
    )

    groups = [
        (
            "low",
            "① 一元与低价备用机",
            "月付 10 元以内。适合当第二个机场，或者只在断线时救急。别指望晚高峰跑满带宽。",
            [a for a in ordered if a["price_num"] <= 10],
        ),
        (
            "pro",
            "② 专线主力机",
            "IEPL / IPLC 专线档，20 元上下。晚高峰的差距主要在这一档体现，长期用建议从这里选主力。",
            [a for a in ordered if "IEPL" in a["line"] or "IPLC" in a["line"]],
        ),
        (
            "bulk",
            "③ 大流量与不限时",
            "流量给得足、或者提供一次性不限时流量包，适合看片、囤货和用量不固定的人。",
            [
                a
                for a in ordered
                if a["slug"] in ("wangjikuaiche", "wuguijiasu", "jisuyun", "liangxinyun", "xiaohuangya", "hongxingyun")
            ],
        ),
        (
            "careful",
            "④ 需要多看一眼的",
            "资料齐全但口碑或可用率有争议的，单列出来，买了别怪没人提醒。",
            [a for a in ordered if any("谨慎" in b for b in a["badges"])],
        ),
    ]

    group_html = ""
    for gid, gtitle, gdesc, items in groups:
        seen = set()
        uniq = []
        for a in items:
            if a["slug"] in seen:
                continue
            seen.add(a["slug"])
            uniq.append(a)
        if not uniq:
            continue
        cards = "".join(card(a) for a in uniq)
        group_html += f"""
    <section class="section" id="{gid}">
      <div class="wrap">
        <div class="section-head"><h2>{gtitle}</h2><p>{gdesc}</p></div>
        <div class="grid">{cards}
        </div>
      </div>
    </section>"""

    trial = [
        ("Phantom", "注册送 1 天 5GB", "https://pin.dianping.men/auth/register?code=V1TksbQ0"),
        ("宝贝云", "注册送 10GB（24 小时）", "https://web1.bby011.com/#/register?code=hS7GuU36"),
        ("runway 云", "注册送 6GB（24 小时，试用暂停）", "https://ydzzyujrrv.runwayhz.com/#/register?code=wK8qAeCM"),
        ("网际快车", "注册送 5GB", "https://d5.xn--66tw07h.com/?c=UEXRNB"),
        ("迅连", "注册送 10GB（1 天）", "https://github.com/jichang2026/xunlianjichang-vpn"),
        ("Fscloud", "注册送 3GB（3 天）", "https://dash.fscloud.cc/#/register?code=WwAxJ7a4"),
    ]
    trial_rows = "".join(
        f'<tr><td>{esc(n)}</td><td>{esc(d)}</td>'
        f'<td><a href="{esc(u)}" target="_blank" rel="nofollow noopener">{esc(u.split("/")[2])}</a></td></tr>'
        for n, d, u in trial
    )

    body = f"""
<section class="hero" style="padding-bottom:24px">
  <div class="wrap">
    <p class="crumbs"><a href="/">首页</a><span>/</span>机场专题</p>
    <span class="eyebrow"><span class="dot"></span>专题 · {UPDATED} 更新</span>
    <h1>机场大盘点 <span class="grad">2026-2027</span></h1>
    <p class="hero-sub">
      这一页是整站的入口：先看总榜，再按需求分组，最后点进单家机场看细节。
      每家的官网入口都放在各自的详情页里，避免误点。
    </p>
    <div class="hero-actions">
      <a class="btn btn-primary" href="#rank">跳到价格榜</a>
      <a class="btn btn-ghost" href="#low">低价备用机</a>
      <a class="btn btn-ghost" href="#pro">专线主力机</a>
      <a class="btn btn-ghost" href="#guide">新手三步</a>
    </div>
  </div>
</section>

<section class="section" id="rank">
  <div class="wrap">
    <div class="section-head">
      <h2>价格总榜（按月折算）</h2>
      <p>价格按各家公开套餐折算到月，仅作横向比较；实际以官网结算页为准。点名称看详情。</p>
    </div>
    <div class="table-wrap">
      <table class="rank">
        <thead>
          <tr><th>#</th><th>机场</th><th>月付折算</th><th>线路</th><th>AI 支持</th><th>设备</th></tr>
        </thead>
        <tbody>{rows}
        </tbody>
      </table>
    </div>
    <p class="muted" style="font-size:12.5px;margin-top:12px">共 {len(AIRPORTS)} 家，已剔除 Mitce；套餐、价格与使用限制以各机场官网实时页面为准。</p>
  </div>
</section>
{group_html}
<section class="section" id="guide">
  <div class="wrap">
    <div class="section-head">
      <h2>新手三步走</h2>
      <p>第一次接触机场的人，按这个顺序来就不会乱。</p>
    </div>
    <div class="steps">
      <div class="step">
        <h3>先试用再付费</h3>
        <p>优先选带试用或 1 天体验的机场，晚高峰跑一次测速再决定。别一上来就买年付。</p>
      </div>
      <div class="step">
        <h3>客户端与订阅</h3>
        <p>Windows 用 Clash Verge / v2rayN，macOS 用 Clash Verge，Android 用 Clash Meta，iOS 用 Shadowrocket。在官网「仪表盘」复制订阅链接导入即可。</p>
      </div>
      <div class="step">
        <h3>主备搭配最省心</h3>
        <p>一个专线主力（20 元档）＋ 一个极低价备用（年付十几块），总成本通常不超过 30 元/月，断线风险显著降低。</p>
      </div>
    </div>
  </div>
</section>

<section class="section" id="trial">
  <div class="wrap">
    <div class="section-head">
      <h2>注册即送体验的机场</h2>
      <p>以下入口指向各家官网，仅作信息汇总，先领体验再判断。</p>
    </div>
    <div class="table-wrap">
      <table class="rank">
        <thead><tr><th>机场</th><th>免费体验</th><th>入口</th></tr></thead>
        <tbody>{trial_rows}
        </tbody>
      </table>
    </div>
  </div>
</section>

<section class="section" id="faq">
  <div class="wrap">
    <div class="section-head"><h2>常见问题</h2><p>被问得最多的六个问题。</p></div>
    <div class="panel">
      <details><summary>便宜机场和专线机场差在哪？</summary><p class="muted">主要差在晚高峰。专线走 IPLC / IEPL 内网，不经过公网拥堵节点；便宜机多为公网中转或境外直连，白天没感觉，晚上八点后差距明显。</p></details>
      <details><summary>一元机场能长期用吗？</summary><p class="muted">可以，但只建议当备用。年付十几块的机型用户密度高，节点会临时挂掉，指望它当唯一出口不现实。</p></details>
      <details><summary>为什么页面里不直接放官网链接？</summary><p class="muted">首页只做阅读，不引导跳转；所有官网入口集中放在各机场详情页，避免误点。</p></details>
      <details><summary>价格为什么和我看到的不一样？</summary><p class="muted">机场改价、改套餐很频繁，本站价格是按公开资料折算的参考值，且部分档位需用优惠码才到该价。</p></details>
      <details><summary>为什么没有 Mitce？</summary><p class="muted">Mitce 相关介绍已经下线，本站不再收录。同类需求可看小黄鸭或网际快车。</p></details>
      <details><summary>数据多久更新一次？</summary><p class="muted">不定期，最近一次是 {UPDATED}。发现机场跑路或入口失效，可在仓库提 Issue。</p></details>
    </div>
  </div>
</section>

<section class="section">
  <div class="wrap">
    <p class="notice"><strong>免责声明：</strong>本站仅汇总公开信息与个人使用记录，不构成任何购买建议，与上述服务商无隶属关系。服务均由第三方运营，套餐与线路随时变动，请以官网为准，并遵守所在地法律法规。</p>
  </div>
</section>
"""
    return page(
        "机场大盘点 2026-2027 | 全部机场价格榜与分组推荐",
        "2026-2027 机场专题：%d 家性价比机场的价格总榜、低价备用机、专线主力机、大流量与不限时机场分组推荐，附新手教程与常见问题。" % len(AIRPORTS),
        body,
        "/jctj2027/",
        "机场大盘点,机场排行榜,性价比机场,一元机场,专线机场,IEPL机场,机场推荐",
        active="topic",
    )


# --------------------------------------------------------------------------
# 机场详情页
# --------------------------------------------------------------------------
def build_detail(a, idx):
    ordered = sorted(AIRPORTS, key=lambda x: x["price_num"])
    others = [x for x in ordered if x["slug"] != a["slug"]]
    related = others[idx % len(others): idx % len(others) + 3]
    if len(related) < 3:
        related += others[: 3 - len(related)]

    badges = "".join(f'<span class="{badge_class(b)}">{esc(b)}</span>' for b in a["badges"])

    spec_rows = [
        ("开业时间", a["opened"]),
        ("月付折算价", a["price"]),
        ("线路类型", a["line"]),
        ("AI / 流媒体", a["ai"]),
        ("节点地区", a["regions"]),
        ("节点数量", a["nodes"]),
        ("协议", a["protocols"]),
        ("设备限制", a["devices"]),
        ("支付方式", a["pay"]),
        ("一键客户端", a["clients"]),
        ("优惠码", a["coupon"]),
    ]
    if a["tg"]:
        spec_rows.append(("TG 频道", f'<a href="{esc(a["tg"])}" target="_blank" rel="nofollow noopener">{esc(a["tg"].replace("https://", ""))}</a>'))
    spec = "".join(f"<div><dt>{esc(k)}</dt><dd>{v if k == 'TG 频道' else esc(v)}</dd></div>" for k, v in spec_rows)

    pros = "".join(f"<li>{esc(x)}</li>" for x in a["pros"])
    cons = "".join(f"<li>{esc(x)}</li>" for x in a["cons"])
    plans = "".join(
        f"<tr><td>{esc(n)}</td><td>{esc(p)}</td><td>{esc(note)}</td></tr>" for n, p, note in a["plans"]
    )
    notes = a.get("notes", [])
    notes_items = "".join(f"<li>{esc(x)}</li>" for x in notes)
    notes_html = (
        f"""
  <div class="panel">
    <h2>购买与使用须知</h2>
    <ul class="pros">{notes_items}</ul>
  </div>"""
        if notes
        else ""
    )

    faq = a.get("faq", [])
    faq_items = "".join(
        f'<details class="faq-item"><summary>{esc(q)}</summary><p>{esc(x)}</p></details>'
        for q, x in faq
    )
    faq_html = (
        f"""
  <div class="panel" id="airport-faq">
    <h2>接入与续费常见问题</h2>
    <div class="faq-list">{faq_items}</div>
  </div>"""
        if faq
        else ""
    )

    backup_btns = "".join(
        f'<a class="btn btn-ghost" href="{esc(u)}" target="_blank" rel="nofollow noopener">{esc(n)}</a>'
        for n, u in a["backups"]
    )

    related_html = "".join(card(x) for x in related)

    body = f"""
<section class="detail-head">
  <div class="wrap">
    <p class="crumbs"><a href="/">首页</a><span>/</span><a href="/jctj2027/">机场专题</a><span>/</span>{esc(a['name'])}</p>
    <div class="chips" style="margin-top:14px">{badges}</div>
    <h1>{esc(a['name'])}</h1>
    <p class="lead">{esc(a['summary'])}</p>
  </div>
</section>

<div class="wrap">
  <div class="cta-band">
    <div>
      <h2>官网入口</h2>
      <p>价格与套餐请以官网实时页面为准，链接带推广参数，不影响你的价格。</p>
    </div>
    <div class="actions">
      <a class="btn btn-primary" href="{esc(a['official'])}" target="_blank" rel="nofollow noopener">{esc(a['official_name'])} →</a>
      {backup_btns}
    </div>
  </div>

  <div class="panel">
    <h2>基本信息</h2>
    <dl class="spec">{spec}</dl>
  </div>

  <div class="two-col">
    <div class="panel">
      <h2>优势</h2>
      <ul class="pros">{pros}</ul>
    </div>
    <div class="panel">
      <h2>需要留意</h2>
      <ul class="cons">{cons}</ul>
    </div>
  </div>

  <div class="panel">
    <h2>使用体验</h2>
    <p class="verdict">{esc(a['experience'])}</p>
  </div>
{notes_html}
{faq_html}
{comments_panel(a)}

  <div class="panel">
    <h2>套餐一览</h2>
    <div class="table-wrap" style="background:transparent;border:0">
      <table class="plan-table">
        <thead><tr><th>套餐</th><th>价格</th><th>流量 / 说明</th></tr></thead>
        <tbody>{plans}
        </tbody>
      </table>
    </div>
    <p class="muted" style="font-size:12.5px;margin:14px 0 0">优惠码：{esc(a['coupon'])}。优惠与套餐可能随时调整，下单前请在官网确认。</p>
  </div>

  <div class="section" style="padding:26px 0 10px">
    <div class="section-head"><h2>再看看这几家</h2><p>同价位的横向对比，通常比单看一家更有用。</p></div>
    <div class="grid">{related_html}
    </div>
  </div>

  <p class="notice" style="margin:22px 0 0"><strong>提示：</strong>本页信息整理自公开资料与个人使用记录，不构成购买建议。机场改价、换域名、跑路都发生过，请自行评估风险并遵守所在地法律法规。</p>
</div>
"""
    seo_title = a.get("seo_title") or f"{a['name']}怎么样 | {a['price']}·{a['line']} 机场测评 - 2026-2027 机场大盘点"
    seo_keywords = a.get("seo_keywords") or f"{a['name']},机场测评,{a['line']},机场推荐,{a['protocols']}"
    return page(
        seo_title,
        f"{a['name']}：{a['summary']}月付折算 {a['price']}，{a['line']}，{a['devices']}，含优势、缺点、套餐价格与官网入口。",
        body,
        f"/jctj2027/{a['slug']}.html",
        seo_keywords,
        active="topic",
    )


# --------------------------------------------------------------------------
# 分类页：栏目「机场比较」
# --------------------------------------------------------------------------
def cmp_list(items, show_flow=True):
    rows = ""
    for a in items:
        plan_name, plan_price, plan_note = a["plans"][0]
        flow = f"{esc(a['line'])} · {esc(plan_name)} {esc(plan_note)}" if show_flow else esc(a["line"])
        rows += f"""
      <li>
        <a href="/jctj2027/{a['slug']}.html">
          <span class="cmp-name">{esc(a['name'])}</span>
          <span class="cmp-flow">{flow}</span>
          <span class="cmp-price">{esc(a['price'])}</span>
        </a>
      </li>"""
    return rows


# --------------------------------------------------------------------------
# 机场评论页（/jctj2027/<slug>-pl.html）
# --------------------------------------------------------------------------
def build_comment_page(a):
    items = comments_of(a["slug"])
    list_html = cmt_items(items) if items else '<li class="cmt-empty">暂无站内精选评论。</li>'
    gh = gh_of(a["slug"])
    gh_html = gh_items(gh) if gh else '<li class="cmt-empty">还没有 GitHub 讨论，展开下方评论框写第一条。</li>'
    gh_updated = GH_PAGES.get("updated", "")
    total_n = len(items) + len(gh)
    ordered = sorted(AIRPORTS, key=lambda x: x["price_num"])
    idx = [x["slug"] for x in ordered].index(a["slug"])
    prev_a = ordered[idx - 1] if idx > 0 else ordered[-1]
    next_a = ordered[(idx + 1) % len(ordered)]

    body = f"""
<section class="detail-head">
  <div class="wrap">
    <p class="crumbs"><a href="/">首页</a><span>/</span><a href="/jctj2027/">机场专题</a><span>/</span>
      <a href="/jctj2027/{a['slug']}.html">{esc(a['name'])}</a><span>/</span>评论</p>
    <h1>{esc(a['name'])} · 用户评论</h1>
    <p class="lead">看别人怎么用，也留下你自己的使用记录。评论用 GitHub 账号发表，绑定后可直接跟帖、回复。</p>
    <div class="hero-actions">
      <a class="btn btn-ghost" href="/jctj2027/{a['slug']}.html">← 回到 {esc(a['name'])} 详情</a>
      <a class="btn btn-ghost" href="/pl/">全部机场评论页</a>
    </div>
  </div>
</section>

<div class="wrap">
  <div class="cta-band">
    <div>
      <h2>{esc(a['name'])}</h2>
      <p>{esc(a['price'])} · {esc(a['line'])} · {esc(a['devices'])}</p>
    </div>
    <div class="actions">
      <a class="btn btn-primary" href="/jctj2027/{a['slug']}.html">查看详情与套餐</a>
    </div>
  </div>

  <div class="panel">
    <h2>站内精选评论（{len(items)}）</h2>
    <ul class="cmt-list">{list_html}
    </ul>
  </div>

  <div class="panel">
    <h2>GitHub 讨论（{len(gh)}）</h2>
    <p class="muted" style="margin:-6px 0 14px;font-size:12.5px">
      来自 GitHub Issue 的真实评论，由 Actions 自动拉取并重建本页{('，最近同步 ' + fmt_gh_time(gh_updated)) if gh_updated else ''}；
      发表后约 1 分钟显示在这里。
    </p>
    <ul class="cmt-list">{gh_html}
    </ul>
  </div>

  <div class="panel">
    <details class="cmt-write" id="write">
      <summary>用 GitHub 账号写评论 / 回复（展开评论框）</summary>
      <p class="muted" style="margin:14px 0 12px;font-size:13.5px">
        本评论采用 <a href="https://utteranc.es/" target="_blank" rel="noopener">utterances</a> 应用，使用 GitHub 账号发表。
      </p>
      <div class="cmt-embed" id="cmt-embed">
        <p class="cmt-tip" id="cmt-tip">评论框加载中……若长时间空白，请刷新页面，或
          <a href="https://github.com/{UTTERANCES_REPO}/issues" target="_blank" rel="noopener">直接到仓库 Issues 留言</a>。</p>
      </div>
    </details>
    <script>
    (function () {{
      var d = document.getElementById('write');
      var box = document.getElementById('cmt-embed');
      var tip = document.getElementById('cmt-tip');
      var loaded = false;
      function hideTip() {{ if (tip) tip.style.display = 'none'; }}
      function loadUtterances() {{
        if (loaded) return;
        loaded = true;
        var s = document.createElement('script');
        s.src = 'https://utteranc.es/client.js';
        s.async = true;
        s.setAttribute('repo', '{UTTERANCES_REPO}');
        s.setAttribute('issue-term', 'pathname');
        s.setAttribute('label', 'comment');
        s.setAttribute('theme', 'github-dark');
        s.setAttribute('crossorigin', 'anonymous');
        box.appendChild(s);
        window.addEventListener('message', function (e) {{
          if (e.origin === 'https://utteranc.es') hideTip();
        }});
        setTimeout(function () {{
          var f = box.querySelector('iframe');
          if (f && f.offsetHeight > 120) hideTip();
        }}, 5000);
      }}
      if (location.hash === '#write') d.open = true;
      if (d.open) loadUtterances();
      d.addEventListener('toggle', function () {{ if (d.open) loadUtterances(); }});
    }})();
    </script>
  </div>

  <div class="section" style="padding:6px 0 10px">
    <div class="section-head"><h2>换个机场看评论</h2><p>按价格排序的相邻两家。</p></div>
    <div class="grid">
      <article class="card"><div class="card-top"><h3><a href="/jctj2027/{prev_a['slug']}-pl.html">{esc(prev_a['name'])} 评论</a></h3><span class="card-price">{esc(prev_a['price'])}</span></div><p class="card-desc">{esc(prev_a['summary'])}</p></article>
      <article class="card"><div class="card-top"><h3><a href="/jctj2027/{next_a['slug']}-pl.html">{esc(next_a['name'])} 评论</a></h3><span class="card-price">{esc(next_a['price'])}</span></div><p class="card-desc">{esc(next_a['summary'])}</p></article>
    </div>
  </div>

  <p class="notice" style="margin:6px 0 0"><strong>说明：</strong>评论由用户自行发表，仅代表评论者个人体验，与本站立场无关。请勿发布广告、联系方式与违法内容。</p>
</div>
"""
    return page(
        f"{a['name']} 用户评论 · 真实使用体验 - 2026-2027 机场大盘点",
        f"{a['name']} 用户评论区：站内精选 {len(items)} 条、GitHub 讨论 {len(gh)} 条，用 GitHub 账号即可发表评论，附机场价格与线路信息。",
        body,
        f"/jctj2027/{a['slug']}-pl.html",
        f"{a['name']}评论,用户评价,机场体验,{a['line']}",
        active="topic",
    )


def build_pl_index():
    ordered = sorted(AIRPORTS, key=lambda x: x["price_num"])
    rows = ""
    for a in ordered:
        n = len(comments_of(a["slug"]))
        g = gh_count(a["slug"])
        rows += f"""
      <li><a href="/jctj2027/{a['slug']}-pl.html">
        <span class="cmp-name">{esc(a['name'])}</span>
        <span class="cmp-flow">{esc(a['line'])} · {esc(a['devices'])}</span>
        <span class="cmp-price">精选 {n} · GitHub {g} →</span>
      </a></li>"""
    body = f"""
<section class="detail-head">
  <div class="wrap">
    <p class="crumbs"><a href="/">首页</a><span>/</span>评论</p>
    <h1>机场评论区</h1>
    <p class="lead">{len(AIRPORTS)} 家机场各自的评论页，评论用 GitHub 账号发表，按价格从低到高排列。</p>
    <div class="hero-actions">
      <a class="btn btn-ghost" href="/jctj2027/">去机场专题</a>
      <button class="btn btn-ghost" type="button" data-search-open>搜索站内内容</button>
    </div>
  </div>
</section>

<section class="section" style="padding-top:6px">
  <div class="wrap">
    <div class="panel">
      <h2>全部评论页</h2>
      <ul class="cmp">{rows}
      </ul>
    </div>
    <p class="muted" style="font-size:12.5px">GitHub 真实评论由 Actions 自动同步正文与数量；站内精选评论每周持续补充。</p>
  </div>
</section>
"""
    return page(
        "机场评论区 | 用户真实体验汇总 - 2026-2027 机场大盘点",
        "16 家机场各自的评论页入口，按价格排序，每页可用 GitHub 账号发表与回复评论。",
        body,
        "/pl/",
        "机场评论,用户评价,机场体验,评论区",
        active="",
    )


def build_categories_page():
    ordered = sorted(AIRPORTS, key=lambda x: x["price_num"])
    cheap = [a for a in ordered if a["price_num"] <= 10]
    flow = [a for a in ordered if a["price_num"] > 10]

    body = f"""
<section class="detail-head">
  <div class="wrap">
    <p class="crumbs"><a href="/">首页</a><span>/</span>分类</p>
    <h1>分类浏览</h1>
    <p class="lead">按计费方式和价格把站内 {len(AIRPORTS)} 家机场分成两组，两组互不重复，16 家全部归类在内。</p>
  </div>
</section>

<section class="section" style="padding-top:8px">
  <div class="wrap">
    <div class="section-head">
      <h2>机场比较</h2>
      <p>同一份榜单的两种切法：一按计费方式，二按价格。点名称进详情页看优缺点与套餐。</p>
    </div>

    <div class="panel" id="flow">
      <h2>按流量计费机场</h2>
      <p class="muted" style="margin:-6px 0 14px;font-size:13.5px">
        按月或按量买流量（GB 计费），价格从 ¥12 起。这一档多用来当主力，晚高峰表现是主要差别。
      </p>
      <ul class="cmp">{cmp_list(flow)}
      </ul>
    </div>

    <div class="panel" id="cheap">
      <h2>超便宜机场</h2>
      <p class="muted" style="margin:-6px 0 14px;font-size:13.5px">
        月付折算 ¥10 以内，年付十几块到几十块。适合当第二个机场或轻度使用，别指望晚高峰跑满带宽。
      </p>
      <ul class="cmp">{cmp_list(cheap)}
      </ul>
    </div>

    <p class="muted" style="font-size:12.5px;margin-top:14px">
      说明：分组以月付折算价为界（≤ ¥10 归入超便宜机场），计费方式以公开套餐为准，均为 GB 流量档；价格与套餐以官网实时页面为准。
    </p>
  </div>
</section>
"""
    return page(
        "分类浏览 | 机场比较 · 按流量计费机场与超便宜机场 - 2026-2027 机场大盘点",
        f"机场比较分类：{len(flow)} 家按流量计费的机场与 {len(cheap)} 家月付 10 元以内的超便宜机场，逐家列出价格、线路与最低套餐。",
        body,
        "/categories/",
        "机场分类,机场比较,按流量计费机场,超便宜机场,低价机场",
        active="cat",
    )


# --------------------------------------------------------------------------
# 标签页与标签详情
# --------------------------------------------------------------------------
def build_tags_page():
    pills = ""
    for slug, name, desc, members in TAGS:
        n = len([s for s in members if s in BY_SLUG])
        pills += f'<a href="/tags/{slug}/" title="{esc(desc)}">{esc(name)}<span class="c">{n}</span></a>'
    body = f"""
<section class="detail-head">
  <div class="wrap">
    <p class="crumbs"><a href="/">首页</a><span>/</span>标签</p>
    <h1>标签</h1>
    <p class="lead">按线路、协议、价格和用途给站内 {len(AIRPORTS)} 家机场打的标签，点标签进去看对应的机场清单。</p>
  </div>
</section>

<section class="section" style="padding-top:8px">
  <div class="wrap">
    <div class="panel">
      <h2>全部标签</h2>
      <div class="tagcloud2">{pills}
      </div>
    </div>
    <p class="muted" style="font-size:12.5px">共 {len(TAGS)} 个标签，同一家机场可以属于多个标签。</p>
  </div>
</section>
"""
    return page(
        "标签 | 机场线路、协议与价格标签 - 2026-2027 机场大盘点",
        "站内机场标签页：一元机场、专线机场、IEPL、大流量、AI 解锁、低价机场、送 Emby、不限设备、备用机等标签，点进去看对应机场清单。",
        body,
        "/tags/",
        "机场标签,一元机场,专线机场,IEPL,大流量,AI解锁,低价机场",
        active="tag",
    )


def build_tag_page(slug, name, desc, members):
    items = [BY_SLUG[s] for s in members if s in BY_SLUG]
    items.sort(key=lambda x: x["price_num"])
    cards = "".join(card(a) for a in items)
    chips = "".join(
        f'<a class="chip" href="/tags/{s}/">{esc(n)}</a>' for s, n, _d, _m in TAGS if s != slug
    )
    body = f"""
<section class="detail-head">
  <div class="wrap">
    <p class="crumbs"><a href="/">首页</a><span>/</span><a href="/tags/">标签</a><span>/</span>{esc(name)}</p>
    <h1>{esc(name)}</h1>
    <p class="lead">{esc(desc)}共 {len(items)} 家，按月付折算价从低到高排列。</p>
  </div>
</section>

<section class="section" style="padding-top:6px">
  <div class="wrap">
    <div class="grid">{cards}
    </div>
    <div class="panel" style="margin-top:26px">
      <h2>其他标签</h2>
      <div class="chips">{chips}
      </div>
    </div>
  </div>
</section>
"""
    return page(
        f"{name}有哪些机场 | 标签 - 2026-2027 机场大盘点",
        f"{name}：{desc}共 {len(items)} 家机场，含价格、线路与详情页入口。",
        body,
        f"/tags/{slug}/",
        f"{name},机场标签,机场推荐",
        active="tag",
    )


# --------------------------------------------------------------------------
# 友情链接页
# --------------------------------------------------------------------------
def build_links_page():
    cards = ""
    for name, url, desc, mark in FRIEND_LINKS:
        cards += f"""
    <article class="card">
      <div class="card-top">
        <h3><a href="{esc(url)}" target="_blank" rel="noopener">{esc(name)}</a></h3>
        <span class="card-price">{esc(mark)}</span>
      </div>
      <p class="card-desc">{esc(desc)}</p>
      <div class="card-meta"><span class="tag tag-brand">友情链接</span><span class="tag">{esc(url.split("//")[1].rstrip("/"))}</span></div>
    </article>"""

    body = f"""
<section class="detail-head">
  <div class="wrap">
    <p class="crumbs"><a href="/">首页</a><span>/</span>友情链接</p>
    <h1>友情链接</h1>
    <p class="lead">只放同类站点，全部为新窗口打开。旧站的模板链接已经清理，这里只留现在还在维护的站。</p>
  </div>
</section>

<section class="section" style="padding-top:6px">
  <div class="wrap">
    <div class="section-head">
      <h2>友链站点</h2>
      <p>都在做机场信息整理，内容可以互相参照。</p>
    </div>
    <div class="grid">{cards}
    </div>

    <div class="panel" style="margin-top:26px">
      <h2>站内导航</h2>
      <ul class="cmp">
        <li><a href="/"><span class="cmp-name">首页</span><span class="cmp-flow">2026-2027 性价比机场大盘点</span><span class="cmp-price">→</span></a></li>
        <li><a href="/jctj2027/"><span class="cmp-name">机场专题</span><span class="cmp-flow">价格总榜与分组推荐</span><span class="cmp-price">→</span></a></li>
        <li><a href="/categories/"><span class="cmp-name">分类 · 机场比较</span><span class="cmp-flow">按流量计费机场 / 超便宜机场</span><span class="cmp-price">→</span></a></li>
        <li><a href="/tags/"><span class="cmp-name">标签</span><span class="cmp-flow">按线路、协议、价格筛选</span><span class="cmp-price">→</span></a></li>
        <li><a href="/archives/"><span class="cmp-name">归档</span><span class="cmp-flow">历史文章</span><span class="cmp-price">→</span></a></li>
      </ul>
    </div>

    <p class="notice" style="margin-top:18px"><strong>说明：</strong>友链内容由各站自行维护，本站不对其准确性与可用性负责。如需交换链接，可在仓库提 Issue。</p>
  </div>
</section>
"""
    return page(
        "友情链接 | 同类机场推荐站点 - 2026-2027 机场大盘点",
        "本站友情链接：宝可梦加速器官网入口、2026 低价机场推荐等同类站点，另附站内导航。",
        body,
        "/links/",
        "友情链接,机场推荐站点,友链",
        active="",
    )


# --------------------------------------------------------------------------
# 搜索索引 / sitemap / 旧站文件
# --------------------------------------------------------------------------
def build_search_index():
    items = [
        {"t": "首页 · 2026-2027 性价比机场大盘点", "u": "/", "d": "整站入口：前三名、全部机场卡片、按需求挑选与更新日志。", "k": "首页 大盘点 机场推荐 2027 性价比 排行"},
        {"t": "机场专题 · 价格总榜", "u": "/jctj2027/", "d": "全部机场按月付折算排序的总榜，含低价备用机、专线主力机、大流量与不限时分组。", "k": "专题 排行榜 价格 总榜 分组 新手教程 常见问题"},
        {"t": "分类 · 机场比较", "u": "/categories/", "d": "按计费方式与价格分成两组：按流量计费机场、超便宜机场。", "k": "分类 机场比较 按流量计费 超便宜 低价 对比"},
        {"t": "标签", "u": "/tags/", "d": "按线路、协议、价格与用途给机场打的标签集合。", "k": "标签 分类 一元机场 专线 协议 价格"},
        {"t": "站点地图", "u": "/archives/", "d": "全站页面清单，并提供符合 Bing 规范的 sitemap.xml。", "k": "站点地图 网站地图 sitemap 全站索引 归档"},
        {"t": "友情链接", "u": "/links/", "d": "同类机场推荐站点与站内导航。", "k": "友情链接 伙伴 站点 友链"},
    ]
    for slug, name, desc, members in TAGS:
        items.append({"t": f"标签 · {name}", "u": f"/tags/{slug}/", "d": desc, "k": f"{name} 标签 机场"})
    items.append({"t": "机场评论区", "u": "/pl/", "d": "16 家机场各自的评论页，可用 GitHub 账号发表评论。", "k": "评论 用户评价 体验 留言"})
    for a in sorted(AIRPORTS, key=lambda x: x["price_num"]):
        items.append(
            {
                "t": f"{a['name']} 用户评论",
                "u": f"/jctj2027/{a['slug']}-pl.html",
                "d": f"{a['name']} 的评论区，已有 {len(comments_of(a['slug']))} 条使用反馈。",
                "k": f"{a['name']} 评论 评价 体验 留言",
            }
        )
    for a in sorted(AIRPORTS, key=lambda x: x["price_num"]):
        items.append(
            {
                "t": f"{a['name']} · {a['price']}",
                "u": f"/jctj2027/{a['slug']}.html",
                "d": a["summary"],
                "k": " ".join(
                    [a["name"], a["line"], a["protocols"], a["regions"], a["devices"], a["price"], "机场"]
                    + a["badges"]
                ),
            }
        )
    payload = json.dumps(items, ensure_ascii=False, indent=0).replace("\n", "")
    return "window.SITE_SEARCH_INDEX = " + payload + ";\n"


SITEMAP_TS = f"{UPDATED}T08:00:00+08:00"


def sitemap_entries():
    """(路径, changefreq, priority)，按 Bing 站点地图建议给出绝对地址与 W3C 时间。"""
    rows = [
        ("/", "daily", "1.0"),
        ("/jctj2027/", "weekly", "0.9"),
        ("/categories/", "weekly", "0.7"),
        ("/tags/", "weekly", "0.7"),
        ("/links/", "monthly", "0.5"),
        ("/archives/", "monthly", "0.4"),
    ]
    rows += [(f"/jctj2027/{a['slug']}.html", "weekly", "0.8") for a in AIRPORTS]
    rows += [(f"/jctj2027/{a['slug']}-pl.html", "weekly", "0.6") for a in AIRPORTS]
    rows += [("/pl/", "weekly", "0.6")]
    rows += [(f"/tags/{t[0]}/", "monthly", "0.6") for t in TAGS]
    rows += [
        ("/2026/06/09/hello-world/", "yearly", "0.3"),
        ("/archives/2026/", "yearly", "0.2"),
        ("/archives/2026/06/", "yearly", "0.2"),
    ]
    return rows


def build_sitemap():
    """Bing 规范：UTF-8 无 BOM、绝对 URL、& 转义、lastmod 用 W3C 时间、单文件 ≤ 5 万条。"""
    blocks = []
    for path, freq, prio in sitemap_entries():
        loc = esc(SITE + path)
        blocks.append(
            "  <url>\n"
            f"    <loc>{loc}</loc>\n"
            f"    <lastmod>{SITEMAP_TS}</lastmod>\n"
            f"    <changefreq>{freq}</changefreq>\n"
            f"    <priority>{prio}</priority>\n"
            "  </url>"
        )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(blocks)
        + "\n</urlset>\n"
    )


def sitemap_group(title, desc, rows):
    items = "".join(
        f'<li><a href="{href}"><span class="cmp-name">{esc(name)}</span>'
        f'<span class="cmp-flow">{esc(note)}</span><span class="cmp-price">{esc(tag)}</span></a></li>'
        for name, href, note, tag in rows
    )
    return f"""
    <div class="panel">
      <h2>{esc(title)}</h2>
      <p class="muted" style="margin:-6px 0 14px;font-size:13.5px">{esc(desc)}</p>
      <ul class="cmp">{items}
      </ul>
    </div>"""


def build_sitemap_page():
    ordered = sorted(AIRPORTS, key=lambda x: x["price_num"])
    main_rows = [
        ("首页", "/", "2026-2027 性价比机场大盘点", "首页"),
        ("机场专题", "/jctj2027/", "价格总榜与分组推荐", "专题"),
        ("分类 · 机场比较", "/categories/", "按流量计费机场 / 超便宜机场", "分类"),
        ("标签", "/tags/", f"{len(TAGS)} 个标签索引", "标签"),
        ("机场评论区", "/pl/", f"{len(AIRPORTS)} 家机场的评论页入口", "评论"),
        ("友情链接", "/links/", "同类站点", "友链"),
    ]
    airport_rows = [
        (a["name"], f"/jctj2027/{a['slug']}.html", f"{a['price']} · {a['line']}", "详情")
        for a in ordered
    ]
    comment_rows = [
        (f"{a['name']} 评论", f"/jctj2027/{a['slug']}-pl.html", a["line"], f"{len(comments_of(a['slug']))} 条")
        for a in ordered
    ]
    tag_rows = [(name, f"/tags/{slug}/", desc, f"{len([s for s in m if s in BY_SLUG])} 家") for slug, name, desc, m in TAGS]
    legacy_rows = [
        ("Hello World（旧文章）", "/2026/06/09/hello-world/", "改版前保留的历史文章", "旧页"),
        ("归档 · 2026", "/archives/2026/", "按年份归档", "旧页"),
        ("归档 · 2026 年 6 月", "/archives/2026/06/", "按月份归档", "旧页"),
        ("xml 版站点地图", "/sitemap.xml", "给搜索引擎抓取用的 XML 文件", "XML"),
    ]

    body = f"""
<section class="detail-head">
  <div class="wrap">
    <p class="crumbs"><a href="/">首页</a><span>/</span>站点地图</p>
    <h1>站点地图</h1>
    <p class="lead">
      全站 {len(sitemap_entries())} 个页面的清单，按板块分组。这个地址同时提供 XML 版：
      <a href="/sitemap.xml">/sitemap.xml</a>，符合 Bing、Google 的站点地图规范，可直接提交给站长平台。
    </p>
    <div class="hero-actions">
      <a class="btn btn-primary" href="/sitemap.xml">打开 sitemap.xml →</a>
      <a class="btn btn-ghost" href="/jctj2027/">去机场专题</a>
    </div>
  </div>
</section>

<section class="section" style="padding-top:10px">
  <div class="wrap">
{sitemap_group("主要页面", "整站入口与栏目首页。", main_rows)}
{sitemap_group("机场专题详情", f"收录的 {len(AIRPORTS)} 家机场，每家一个详情页。", airport_rows)}
{sitemap_group("机场评论页", f"每家机场一个独立评论页，可用 GitHub 账号发表评论。", comment_rows)}
{sitemap_group("标签页", f"{len(TAGS)} 个标签，各带独立的机场清单页。", tag_rows)}
{sitemap_group("历史页面与 XML", "改版时保留下来的旧链接，仍在可访问状态。", legacy_rows)}
    <p class="notice" style="margin-top:18px">
      <strong>给站长的说明：</strong>XML 版按 Bing 的要求写：UTF-8 编码无 BOM、全部为绝对 URL、
      <code>lastmod</code> 用 W3C 时间格式（{SITEMAP_TS}）、<code>loc</code> 中的 &amp; 已转义，
      单文件条目数远低于 5 万条上限。<code>robots.txt</code> 已声明该文件。
    </p>
  </div>
</section>
"""
    return page(
        "站点地图 | 全站页面索引与 sitemap.xml - 2026-2027 机场大盘点",
        "本站站点地图：首页、机场专题、16 家机场详情页、分类、标签、友链与历史页面的完整索引，并提供符合 Bing 规范的 sitemap.xml。",
        body,
        "/archives/",
        "站点地图,网站地图,sitemap,全站索引",
        active="",
    )


def build_local_search_xml():
    """旧页面的 Fluid 搜索读这个文件，按现有页面重建，避免残留旧文章内容。"""
    import html as _html

    entries = []
    pages = [
        ("首页 · 2026-2027 性价比机场大盘点", "/", "整站入口：前三名、全部机场卡片、按需求挑选与更新日志。"),
        ("机场专题 · 价格总榜", "/jctj2027/", "全部机场按月付折算排序的总榜，含低价备用机、专线主力机、大流量与不限时分组。"),
        ("分类 · 机场比较", "/categories/", "按流量计费机场与超便宜机场两组列表。"),
        ("标签", "/tags/", "按线路、协议、价格与用途划分的机场标签。"),
        ("站点地图", "/archives/", "全站页面清单与 sitemap.xml 入口。"),
        ("友情链接", "/links/", "同类机场推荐站点。"),
    ]
    for slug, name, desc, _m in TAGS:
        pages.append((f"标签 · {name}", f"/tags/{slug}/", desc))
    for a in sorted(AIRPORTS, key=lambda x: x["price_num"]):
        pages.append((f"{a['name']} · {a['price']}", f"/jctj2027/{a['slug']}.html", a["summary"]))
    for title, url, content in pages:
        entries.append(
            "  <entry>\n"
            f"    <title>{_html.escape(title, quote=False)}</title>\n"
            f"    <url>{url}</url>\n"
            '    <content type="html"><![CDATA['
            + content.replace("]]>", "]]&gt;")
            + "]]></content>\n"
            "  </entry>"
        )
    return (
        '<?xml version="1.0" encoding="utf-8"?>\n<search>\n'
        + "\n".join(entries)
        + "\n</search>\n"
    )


def copy_legacy():
    """保留原站目录与链接：归档、分类、标签、友情链接、图片、旧 CSS/JS、404、搜索 XML。"""
    dirs = ["2026", "archives", "categories", "tags", "links", "xml", "img"]
    for d in dirs:
        src = SRC_ORIGIN / d
        if src.is_dir():
            shutil.copytree(src, OUT / d, dirs_exist_ok=True)
    for f in ["404.html", "local-search.xml"]:
        src = SRC_ORIGIN / f
        if src.is_file():
            shutil.copy2(src, OUT / f)

    (OUT / "css").mkdir(exist_ok=True)
    for f in SRC_ORIGIN.glob("css/*.css"):
        if f.name != "site.css":
            shutil.copy2(f, OUT / "css" / f.name)

    (OUT / "js").mkdir(exist_ok=True)
    for f in SRC_ORIGIN.glob("js/*.js"):
        shutil.copy2(f, OUT / "js" / f.name)


FOOTER_BLOCK_RE = re.compile(r'<div class="footer-content">.*?</div>', re.S)
HEXO_ANCHOR_RE = re.compile(
    r'<a\s[^>]*href="https?://(?:hexo\.io|hexojs\.github\.io|github\.com/(?:fluid-dev|hexojs)/)[^"]*"[^>]*>(.*?)</a>',
    re.S,
)
HEXO_RAW_RE = re.compile(
    r'https?://(?:hexo\.io|hexojs\.github\.io|github\.com/(?:fluid-dev|hexojs))(?:/[^\s"\'<>|]*)?'
)


def sanitize_legacy():
    """全站去掉 hexo.io 与 github.com/fluid-dev（含 hexo-theme-fluid）链接，旧页脚改成站名。"""
    for f in OUT.rglob("*"):
        if not f.is_file():
            continue
        suffix = f.suffix.lower()
        if suffix not in (".html", ".xml", ".js"):
            continue
        text = f.read_text(encoding="utf-8", errors="ignore")
        original = text
        if suffix == ".js":
            kept = [ln for ln in text.splitlines() if not HEXO_RAW_RE.search(ln) and "Hexo" not in ln]
            text = "\n".join(kept) + "\n"
        else:
            text = FOOTER_BLOCK_RE.sub(
                '<div class="footer-content"><span>机场推荐 2027 · 性价比机场大盘点</span></div>', text
            )
            text = HEXO_ANCHOR_RE.sub(lambda m: re.sub(r"</?span[^>]*>", "", m.group(1)), text)
            text = HEXO_RAW_RE.sub("", text)
            # 旧模板遗留的品牌字样
            text = re.sub(r" - Hexo</title>", " | 机场推荐 2027</title>", text)
            text = text.replace('property="og:site_name" content="Hexo"', f'property="og:site_name" content="{SITE_NAME}"')
            text = re.sub(r'\s*<meta name="generator" content="Hexo[^"]*">', "", text)
        if text != original:
            f.write_text(text, encoding="utf-8")


def build_legacy_post():
    """旧链接 /2026/06/09/hello-world/ 保留，内容换成 2026 年整站改版说明。"""
    body = f"""
<section class="detail-head">
  <div class="wrap">
    <p class="crumbs"><a href="/">首页</a><span>/</span><a href="/archives/">站点地图</a><span>/</span>改版说明</p>
    <h1>2026 年 12 月整站改版说明</h1>
    <p class="lead">这个地址原来是站里的一篇占位文章，改版时保留了下来，内容换成了这次改动的记录。</p>
  </div>
</section>

<div class="wrap">
  <div class="panel">
    <h2>这次改了什么</h2>
    <ul class="pros">
      <li>整站改为纯静态页面，去掉模板与外部依赖，打开速度更快。</li>
      <li>新增 <a href="/jctj2027/">机场专题</a>，把收录的 {len(AIRPORTS)} 家机场做成价格总榜 + 分组推荐 + 单家详情页。</li>
      <li>首页只做阅读，官网入口统一下沉到各机场详情页，避免误点。</li>
      <li>站内搜索重写，支持 Ctrl K / 快捷键唤起，可搜机场、标签与栏目。</li>
      <li>新增 <a href="/categories/">分类 · 机场比较</a> 与 <a href="/tags/">标签</a>，按计费方式、价格、线路筛选。</li>
      <li>清理旧模板链接，页脚与全站不再出现第三方主题地址。</li>
      <li>Mitce 相关介绍下线，不再收录。</li>
    </ul>
  </div>

  <div class="panel">
    <h2>旧链接还在吗</h2>
    <p class="muted" style="margin:0">
      旧站目录继续保留，历史地址都能打开。<a href="/archives/">站点地图</a> 里能看到全部页面清单，
      XML 版在 <a href="/sitemap.xml">/sitemap.xml</a>。
    </p>
  </div>

  <p class="notice" style="margin-top:18px"><strong>更新时间：</strong>{UPDATED}。价格、套餐与线路以各机场官网为准。</p>
</div>
"""
    return page(
        "2026 年 12 月整站改版说明 | 机场推荐 2027",
        "本站 2026 年 12 月改版记录：纯静态化、新增机场专题与站内搜索、分类与标签页、清理旧模板链接、Mitce 下线。",
        body,
        "/2026/06/09/hello-world/",
        "改版说明,网站更新,机场推荐2027",
        active="",
    )


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    keep = {".git", ".github"}
    for p in OUT.iterdir():
        if p.name in keep:
            continue
        if p.is_dir():
            shutil.rmtree(p)
        else:
            p.unlink()

    copy_legacy()

    (OUT / "css").mkdir(exist_ok=True)
    (OUT / "js").mkdir(exist_ok=True)
    wf_dir = OUT / ".github" / "workflows"
    wf_dir.mkdir(parents=True, exist_ok=True)

    shutil.copy2(BUILD / "assets" / "site.css", OUT / "css" / "site.css")
    shutil.copy2(BUILD / "assets" / "site-search.js", OUT / "js" / "site-search.js")
    shutil.copy2(BUILD / "assets" / "sync-comments.yml", wf_dir / "sync-comments.yml")

    # 内置生成器源码与数据，供 GitHub Actions 拉取评论后在云端重建
    gen_dir = OUT / "_generator"
    shutil.copytree(
        BUILD,
        gen_dir,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
    )

    counts = {
        slug: {
            "count": data.get("count", len(data.get("comments", []))),
            "issues": data.get("issues", []),
        }
        for slug, data in GH_PAGES.items()
    }
    (OUT / "comments-count.json").write_text(
        json.dumps(
            {"updated": GH_PAGES.get("updated"), "repo": UTTERANCES_REPO, "comments": counts},
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    (OUT / ".gitattributes").write_text(
        "* text=auto eol=lf\n"
        "*.png binary\n*.jpg binary\n*.jpeg binary\n*.gif binary\n"
        "*.ico binary\n*.woff binary\n*.woff2 binary\n*.zip binary\n",
        encoding="utf-8",
    )
    (OUT / "js" / "search-index.js").write_text(build_search_index(), encoding="utf-8")
    (OUT / "local-search.xml").write_text(build_local_search_xml(), encoding="utf-8")

    (OUT / "index.html").write_text(build_home(), encoding="utf-8")
    topic_dir = OUT / "jctj2027"
    topic_dir.mkdir(exist_ok=True)
    (topic_dir / "index.html").write_text(build_topic(), encoding="utf-8")
    for i, a in enumerate(AIRPORTS):
        (topic_dir / f"{a['slug']}.html").write_text(build_detail(a, i), encoding="utf-8")
        (topic_dir / f"{a['slug']}-pl.html").write_text(build_comment_page(a), encoding="utf-8")

    (OUT / "pl").mkdir(exist_ok=True)
    (OUT / "pl" / "index.html").write_text(build_pl_index(), encoding="utf-8")

    (OUT / "categories").mkdir(exist_ok=True)
    (OUT / "categories" / "index.html").write_text(build_categories_page(), encoding="utf-8")

    tag_root = OUT / "tags"
    tag_root.mkdir(exist_ok=True)
    (tag_root / "index.html").write_text(build_tags_page(), encoding="utf-8")
    for slug, name, desc, members in TAGS:
        d = tag_root / slug
        d.mkdir(exist_ok=True)
        (d / "index.html").write_text(build_tag_page(slug, name, desc, members), encoding="utf-8")

    (OUT / "links").mkdir(exist_ok=True)
    (OUT / "links" / "index.html").write_text(build_links_page(), encoding="utf-8")

    (OUT / "archives").mkdir(exist_ok=True)
    (OUT / "archives" / "index.html").write_text(build_sitemap_page(), encoding="utf-8")

    post_dir = OUT / "2026" / "06" / "09" / "hello-world"
    post_dir.mkdir(parents=True, exist_ok=True)
    (post_dir / "index.html").write_text(build_legacy_post(), encoding="utf-8")

    sanitize_legacy()

    (OUT / "sitemap.xml").write_text(build_sitemap(), encoding="utf-8")
    (OUT / "robots.txt").write_text(
        "User-agent: *\nAllow: /\nSitemap: %s/sitemap.xml\n" % SITE, encoding="utf-8"
    )

    total = sum(1 for _ in OUT.rglob("*") if _.is_file())
    print(f"OK -> {OUT}")
    print(f"pages: 1 home + 1 topic + {len(AIRPORTS)} detail, files: {total}")


if __name__ == "__main__":
    main()
