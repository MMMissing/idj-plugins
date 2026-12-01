#!/usr/bin/env python3
"""Build subscription.json, inject update.url into packages/*.idjplugin, and generate Pages site."""
import argparse
import base64
import datetime
import hashlib
import html
import json
import os
import shutil

TYPE_ORDER = {"shortdrama": 0, "novel": 1, "music": 2, "video": 3, "comic": 4, "live": 5}
TYPE_LABEL = {"shortdrama": "短剧", "novel": "小说", "music": "音乐", "video": "视频", "comic": "漫画", "live": "直播"}
TYPE_ICON = {
    "shortdrama": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="16" rx="3"/><path d="M7 4v16M17 4v16M3 9h4M17 9h4M3 15h4M17 15h4"/><path d="m10.5 9.5 4 2.5-4 2.5z" fill="currentColor" stroke="none"/></svg>',
    "novel": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M2 4h6a4 4 0 0 1 4 4v13a3 3 0 0 0-3-3H2z"/><path d="M22 4h-6a4 4 0 0 0-4 4v13a3 3 0 0 1 3-3h7z"/></svg>',
    "music": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M9 18V6l11-2v12"/><circle cx="6" cy="18" r="3"/><circle cx="17" cy="16" r="3"/></svg>',
    "video": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="2.5" y="5" width="19" height="14" rx="3"/><path d="m10 9.5 5 2.5-5 2.5z" fill="currentColor" stroke="none"/></svg>',
    "comic": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H20v17H6.5A2.5 2.5 0 0 1 4 17.5z"/><path d="M4 17.5A2.5 2.5 0 0 1 6.5 15H20"/></svg>',
    "live": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="2.5" fill="currentColor"/><path d="M16.2 7.8a6 6 0 0 1 0 8.4M7.8 16.2a6 6 0 0 1 0-8.4M19.1 4.9a10 10 0 0 1 0 14.2M4.9 19.1a10 10 0 0 1 0-14.2"/></svg>',
}


def sha256_b64(text: str) -> str:
    return "sha256-" + base64.b64encode(hashlib.sha256(text.encode("utf-8")).digest()).decode("ascii")


def fmt_size(num_bytes: int) -> str:
    if num_bytes < 1024:
        return f"{num_bytes} B"
    kb = num_bytes / 1024.0
    if kb < 1024:
        return f"{kb:.1f} KB" if kb < 10 else f"{kb:.0f} KB"
    return f"{kb / 1024.0:.2f} MB"


def render_html(args_name: str, base_url: str, entries: list) -> str:
    sub_url = f"{base_url}/subscription.json"
    now_cst = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=8)).strftime("%Y-%m-%d %H:%M")

    type_counts = {}
    adult_count = 0
    for e in entries:
        t = e["type"]
        type_counts[t] = type_counts.get(t, 0) + 1
        if e["adult"]:
            adult_count += 1

    filter_buttons = [
        f'<button class="pill active" data-filter="all" type="button">全部 <span class="cnt">{len(entries)}</span></button>'
    ]
    for t in sorted(type_counts.keys(), key=lambda x: TYPE_ORDER.get(x, 99)):
        label = html.escape(TYPE_LABEL.get(t, t))
        filter_buttons.append(
            f'<button class="pill" data-filter="{html.escape(t)}" type="button">{label} <span class="cnt">{type_counts[t]}</span></button>'
        )

    cards_html = []
    for idx, e in enumerate(entries):
        t = e["type"]
        tlabel = html.escape(TYPE_LABEL.get(t, t))
        icon_svg = TYPE_ICON.get(t, TYPE_ICON["video"])
        fname = html.escape(e["_fname"])
        pkg_url = html.escape(f"{base_url}/packages/{e['_fname']}")
        size_str = html.escape(fmt_size(e["_size"]))
        is_adult = e["adult"]
        author_name = (e.get("_author_name") or "").strip()
        author_url = (e.get("_author_contact") or "").strip()
        search_blob = html.escape(f"{e['name']} {e['id']} {e['description']} {tlabel} {author_name} {author_url}".lower())
        adult_tag = '<span class="tag tag-adult" title="需在 App 片源管理解锁隐藏片源后可见">18+</span>' if is_adult else ""
        adult_note = '<div class="adult-hint">需在 App「片源管理」解锁隐藏片源后显示</div>' if is_adult else ""
        if author_url.startswith("https://") or author_url.startswith("http://"):
            short_repo = author_url.replace("https://github.com/", "").replace("https://", "").rstrip("/")
            source_html = (
                f'<div class="p-source">'
                f'<span>来源：</span>'
                f'<a href="{html.escape(author_url)}" target="_blank" rel="noopener">{html.escape(author_name or short_repo)} ({html.escape(short_repo)}) ↗</a>'
                f'</div>'
            )
        elif author_name:
            source_html = f'<div class="p-source"><span>作者：{html.escape(author_name)}</span></div>'
        else:
            source_html = ""
        cards_html.append(
            f'<article class="p-card" data-type="{html.escape(t)}" data-adult="{"true" if is_adult else "false"}" '
            f'data-search="{search_blob}" style="--delay:{min(idx, 20) * 28}ms">'
            f'<div class="p-top">'
            f'<div class="p-icon icon-{html.escape(t)}">{icon_svg}</div>'
            f'<div class="p-meta">'
            f'<div class="p-title-row">'
            f'<h3 class="p-name">{html.escape(e["name"])}</h3>'
            f'<div class="p-tags">'
            f'<span class="tag tag-{html.escape(t)}">{tlabel}</span>'
            f'{adult_tag}'
            f'<span class="tag tag-ver">v{html.escape(e["version"])}</span>'
            f'</div>'
            f'</div>'
            f'<div class="p-id">{html.escape(e["id"])} · {size_str}</div>'
            f'</div>'
            f'</div>'
            f'<p class="p-desc">{html.escape(e["description"] or "idj1 外部扩展插件")}</p>'
            f'{source_html}'
            f'{adult_note}'
            f'<div class="p-actions">'
            f'<button class="btn-ghost copy-pkg" type="button" data-url="{pkg_url}" data-label="{html.escape(e["name"])}">'
            f'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="9" y="9" width="13" height="13" rx="2.5"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>'
            f'<span>复制链接</span>'
            f'</button>'
            f'<a class="btn-soft" href="packages/{fname}" download="{fname}">'
            f'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3v12m0 0-4-4m4 4 4-4"/><path d="M4 17v2a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-2"/></svg>'
            f'<span>下载插件包</span>'
            f'</a>'
            f'</div>'
            f'</article>'
        )

    adult_callout = (
        f'<div class="notice">'
        f'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M12 8v4m0 4h.01"/></svg>'
        f'<span>当前清单包含 <strong>{adult_count}</strong> 个标记为 <code>18+</code> 的插件，导入订阅后需在 App「我的 → 片源管理」解锁隐藏片源才会展示。</span>'
        f'</div>'
        if adult_count > 0
        else ""
    )

    upstream_repos = {}
    for e in entries:
        u = (e.get("_author_contact") or "").strip()
        name = (e.get("_author_name") or u).strip()
        if (u.startswith("https://") or u.startswith("http://")) and name not in ("iDuanJu", "i短剧"):
            rec = upstream_repos.setdefault(u, {"name": name, "count": 0})
            rec["count"] += 1
    if upstream_repos:
        repo_links = "、".join(
            f'<a href="{html.escape(u)}" target="_blank" rel="noopener">{html.escape(info["name"])}</a>（{info["count"]} 个插件）'
            for u, info in sorted(upstream_repos.items(), key=lambda kv: -kv[1]["count"])
        )
        credits_section = (
            f'<section id="credits" aria-label="来源与致谢">'
            f'<h2 class="section-title">上游仓库与原作者致谢</h2>'
            f'<div class="notice credits-box">'
            f'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 21s-7-4.35-9.5-8.5C.5 9.2 2.4 5 6.5 5c2.2 0 3.7 1.2 4.5 2.4C11.8 6.2 13.3 5 15.5 5 19.6 5 21.5 9.2 21.5 12.5 19 16.65 12 21 12 21z"/></svg>'
            f'<span>本订阅源部分外部插件改编并封装自开源社区项目，特此致谢原作者：{repo_links}。所有插件均在清单与卡片中保留原作者及来源仓库链接；如有署名或收录调整需求，欢迎在 GitHub 提 Issue 联系处理。</span>'
            f'</div>'
            f'</section>'
        )
    else:
        credits_section = ""

    title_esc = html.escape(args_name)
    sub_url_esc = html.escape(sub_url)

    return f"""<!doctype html>
<html lang="zh-CN" data-theme="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="color-scheme" content="dark light">
<title>{title_esc}</title>
<script>
(function(){{
  var s = localStorage.getItem('idj_sub_theme');
  if (s === 'light' || s === 'dark') {{ document.documentElement.dataset.theme = s; return; }}
  if (window.matchMedia && window.matchMedia('(prefers-color-scheme: light)').matches) {{
    document.documentElement.dataset.theme = 'light';
  }}
}})();
</script>
<style>
:root {{
  --bg: #09090d;
  --bg-elev: rgba(22, 22, 29, 0.72);
  --bg-elev-solid: #16161d;
  --bg-soft: rgba(255, 255, 255, 0.05);
  --bg-soft-hover: rgba(255, 255, 255, 0.09);
  --border: rgba(255, 255, 255, 0.09);
  --border-strong: rgba(255, 255, 255, 0.16);
  --fg: #f5f5f7;
  --fg-sub: #a1a1aa;
  --fg-muted: #71717a;
  --accent: #ff5d55;
  --accent-2: #ff9447;
  --accent-glow: rgba(255, 93, 85, 0.22);
  --music: #34d399;
  --music-bg: rgba(52, 211, 153, 0.13);
  --drama: #ff7a59;
  --drama-bg: rgba(255, 122, 89, 0.14);
  --novel: #2dd4bf;
  --novel-bg: rgba(45, 212, 191, 0.14);
  --video: #60a5fa;
  --video-bg: rgba(96, 165, 250, 0.14);
  --comic: #c084fc;
  --comic-bg: rgba(192, 132, 252, 0.14);
  --live: #fbbf24;
  --live-bg: rgba(251, 191, 36, 0.14);
  --danger: #fb7185;
  --danger-bg: rgba(251, 113, 133, 0.14);
  --shadow: 0 20px 50px -24px rgba(0, 0, 0, 0.75);
  --radius-lg: 22px;
  --radius-md: 16px;
  --radius-sm: 11px;
}}
:root[data-theme="light"] {{
  --bg: #f6f6f9;
  --bg-elev: rgba(255, 255, 255, 0.84);
  --bg-elev-solid: #ffffff;
  --bg-soft: rgba(15, 23, 42, 0.045);
  --bg-soft-hover: rgba(15, 23, 42, 0.08);
  --border: rgba(15, 23, 42, 0.08);
  --border-strong: rgba(15, 23, 42, 0.15);
  --fg: #111318;
  --fg-sub: #525866;
  --fg-muted: #7c8496;
  --accent: #ef4444;
  --accent-2: #f97316;
  --accent-glow: rgba(239, 68, 68, 0.14);
  --music: #059669;
  --music-bg: rgba(5, 150, 105, 0.1);
  --drama: #ea580c;
  --drama-bg: rgba(234, 88, 12, 0.1);
  --novel: #0d9488;
  --novel-bg: rgba(13, 148, 136, 0.1);
  --video: #2563eb;
  --video-bg: rgba(37, 99, 235, 0.1);
  --comic: #9333ea;
  --comic-bg: rgba(147, 51, 234, 0.1);
  --live: #d97706;
  --live-bg: rgba(217, 119, 6, 0.1);
  --danger: #e11d48;
  --danger-bg: rgba(225, 29, 72, 0.1);
  --shadow: 0 18px 40px -24px rgba(15, 23, 42, 0.16);
}}
* {{ box-sizing: border-box; }}
html {{ scroll-behavior: smooth; }}
body {{
  margin: 0;
  min-height: 100vh;
  background: var(--bg);
  color: var(--fg);
  font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
  -webkit-font-smoothing: antialiased;
  line-height: 1.55;
  overflow-x: hidden;
}}
/* Subtle atmospheric backdrop */
.backdrop {{
  position: fixed;
  inset: 0;
  pointer-events: none;
  z-index: 0;
  background:
    radial-gradient(640px 360px at 16% -6%, var(--accent-glow), transparent 65%),
    radial-gradient(560px 340px at 88% 4%, rgba(52, 211, 153, 0.10), transparent 65%),
    radial-gradient(700px 420px at 50% 108%, rgba(96, 165, 250, 0.08), transparent 65%);
}}
.shell {{
  position: relative;
  z-index: 1;
  max-width: 1040px;
  margin: 0 auto;
  padding: 20px 20px 64px;
}}

/* Top Navigation */
.topbar {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 10px 14px;
  border-radius: 999px;
  background: var(--bg-elev);
  border: 1px solid var(--border);
  backdrop-filter: blur(20px);
  -webkit-backdrop-filter: blur(20px);
  margin-bottom: 36px;
}}
.brand {{
  display: flex;
  align-items: center;
  gap: 10px;
  text-decoration: none;
  color: var(--fg);
  font-weight: 650;
  font-size: 15px;
  letter-spacing: -0.01em;
}}
.brand-mark {{
  width: 30px;
  height: 30px;
  border-radius: 9px;
  display: grid;
  place-items: center;
  background: linear-gradient(135deg, var(--accent), var(--accent-2));
  color: #fff;
  box-shadow: 0 6px 16px -4px var(--accent-glow);
}}
.brand-mark svg {{ width: 16px; height: 16px; }}
.nav-right {{
  display: flex;
  align-items: center;
  gap: 8px;
}}
.live-pill {{
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 5px 11px;
  border-radius: 999px;
  background: var(--bg-soft);
  color: var(--fg-sub);
  font-size: 12px;
  font-weight: 500;
}}
.live-dot {{
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: #22c55e;
  box-shadow: 0 0 0 3px rgba(34, 197, 94, 0.22);
}}
.icon-btn {{
  width: 34px;
  height: 34px;
  border-radius: 999px;
  border: 1px solid var(--border);
  background: var(--bg-soft);
  color: var(--fg-sub);
  display: grid;
  place-items: center;
  cursor: pointer;
  text-decoration: none;
  transition: background .18s ease, color .18s ease, border-color .18s ease, transform .18s ease;
}}
.icon-btn:hover {{
  background: var(--bg-soft-hover);
  color: var(--fg);
  border-color: var(--border-strong);
}}
.icon-btn svg {{ width: 16px; height: 16px; }}

/* Hero */
.hero {{
  text-align: center;
  max-width: 760px;
  margin: 0 auto 36px;
}}
.eyebrow {{
  display: inline-flex;
  align-items: center;
  gap: 7px;
  padding: 5px 12px;
  border-radius: 999px;
  background: var(--bg-elev);
  border: 1px solid var(--border);
  color: var(--fg-sub);
  font-size: 12px;
  font-weight: 500;
  margin-bottom: 16px;
}}
.eyebrow strong {{
  background: linear-gradient(90deg, var(--accent), var(--accent-2));
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}}
h1 {{
  margin: 0 0 12px;
  font-size: clamp(30px, 5vw, 44px);
  font-weight: 760;
  letter-spacing: -0.03em;
  line-height: 1.15;
}}
.hero-sub {{
  margin: 0 auto 28px;
  max-width: 580px;
  font-size: 15px;
  color: var(--fg-sub);
}}

/* Subscription Spotlight Card */
.sub-card {{
  background: var(--bg-elev);
  border: 1px solid var(--border-strong);
  border-radius: var(--radius-lg);
  padding: 16px;
  box-shadow: var(--shadow);
  backdrop-filter: blur(24px);
  -webkit-backdrop-filter: blur(24px);
  text-align: left;
}}
.sub-label-row {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 10px;
  padding: 0 4px;
}}
.sub-label {{
  font-size: 12px;
  font-weight: 600;
  color: var(--fg-sub);
  letter-spacing: 0.02em;
}}
.sub-links {{
  display: flex;
  gap: 14px;
  font-size: 12px;
}}
.sub-links a {{
  color: var(--fg-sub);
  text-decoration: none;
  transition: color .15s;
}}
.sub-links a:hover {{ color: var(--fg); }}
.sub-bar {{
  display: flex;
  align-items: stretch;
  gap: 10px;
  flex-wrap: wrap;
}}
.sub-input {{
  flex: 1 1 320px;
  min-width: 0;
  padding: 13px 15px;
  border-radius: 13px;
  border: 1px solid var(--border);
  background: var(--bg);
  color: var(--fg);
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 13px;
  outline: none;
  transition: border-color .18s ease;
}}
.sub-input:focus {{ border-color: var(--accent); }}
.btn-primary {{
  flex: 0 0 auto;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 13px 22px;
  border: 0;
  border-radius: 13px;
  background: linear-gradient(135deg, var(--accent), var(--accent-2));
  color: #fff;
  font-size: 14px;
  font-weight: 650;
  cursor: pointer;
  box-shadow: 0 10px 24px -10px var(--accent-glow);
  transition: transform .15s ease, filter .15s ease, box-shadow .15s ease;
}}
.btn-primary:hover {{ filter: brightness(1.06); transform: translateY(-1px); }}
.btn-primary:active {{ transform: translateY(0); }}
.btn-primary svg {{ width: 16px; height: 16px; }}

/* Controls Bar */
.toolbar {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
  margin: 34px 0 18px;
}}
.pills {{
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}}
.pill {{
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 7px 14px;
  border-radius: 999px;
  border: 1px solid var(--border);
  background: var(--bg-elev);
  color: var(--fg-sub);
  font-size: 13px;
  font-weight: 550;
  cursor: pointer;
  transition: all .18s ease;
}}
.pill:hover {{ color: var(--fg); border-color: var(--border-strong); }}
.pill.active {{
  background: var(--fg);
  color: var(--bg);
  border-color: var(--fg);
}}
.pill .cnt {{
  font-size: 11px;
  opacity: 0.72;
  font-variant-numeric: tabular-nums;
}}
.search-wrap {{
  position: relative;
  flex: 0 1 250px;
  min-width: 190px;
}}
.search-wrap svg {{
  position: absolute;
  left: 12px;
  top: 50%;
  transform: translateY(-50%);
  width: 15px;
  height: 15px;
  color: var(--fg-muted);
  pointer-events: none;
}}
.search-input {{
  width: 100%;
  padding: 8px 12px 8px 36px;
  border-radius: 999px;
  border: 1px solid var(--border);
  background: var(--bg-elev);
  color: var(--fg);
  font-size: 13px;
  outline: none;
  transition: border-color .18s ease;
}}
.search-input::placeholder {{ color: var(--fg-muted); }}
.search-input:focus {{ border-color: var(--border-strong); }}

/* Notice */
.notice {{
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 11px 15px;
  border-radius: 13px;
  background: var(--bg-elev);
  border: 1px solid var(--border);
  color: var(--fg-sub);
  font-size: 13px;
  margin-bottom: 18px;
}}
.notice svg {{ width: 16px; height: 16px; flex-shrink: 0; color: var(--accent); }}
.notice code {{
  padding: 1px 6px;
  border-radius: 6px;
  background: var(--danger-bg);
  color: var(--danger);
  font-size: 12px;
  font-weight: 600;
}}

/* Plugin Cards Grid */
.grid {{
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
  gap: 14px;
}}
.p-card {{
  display: flex;
  flex-direction: column;
  padding: 18px;
  border-radius: var(--radius-md);
  background: var(--bg-elev);
  border: 1px solid var(--border);
  backdrop-filter: blur(18px);
  -webkit-backdrop-filter: blur(18px);
  transition: transform .2s ease, border-color .2s ease, box-shadow .2s ease;
  animation: fadeUp .38s cubic-bezier(.2,.8,.2,1) both;
  animation-delay: var(--delay, 0ms);
}}
.p-card:hover {{
  transform: translateY(-2px);
  border-color: var(--border-strong);
  box-shadow: var(--shadow);
}}
.p-card[hidden] {{ display: none; }}
.p-top {{
  display: flex;
  align-items: flex-start;
  gap: 12px;
  margin-bottom: 12px;
}}
.p-icon {{
  width: 42px;
  height: 42px;
  border-radius: 12px;
  display: grid;
  place-items: center;
  flex-shrink: 0;
}}
.p-icon svg {{ width: 20px; height: 20px; }}
.icon-shortdrama {{ background: var(--drama-bg); color: var(--drama); }}
.icon-novel {{ background: var(--novel-bg); color: var(--novel); }}
.icon-music {{ background: var(--music-bg); color: var(--music); }}
.icon-video {{ background: var(--video-bg); color: var(--video); }}
.icon-comic {{ background: var(--comic-bg); color: var(--comic); }}
.icon-live {{ background: var(--live-bg); color: var(--live); }}
.p-meta {{ flex: 1; min-width: 0; }}
.p-title-row {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  flex-wrap: wrap;
}}
.p-name {{
  margin: 0;
  font-size: 16px;
  font-weight: 660;
  letter-spacing: -0.01em;
}}
.p-tags {{
  display: flex;
  align-items: center;
  gap: 5px;
  flex-wrap: wrap;
}}
.tag {{
  display: inline-flex;
  align-items: center;
  padding: 2px 8px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 600;
  line-height: 1.5;
}}
.tag-shortdrama {{ background: var(--drama-bg); color: var(--drama); }}
.tag-novel {{ background: var(--novel-bg); color: var(--novel); }}
.tag-music {{ background: var(--music-bg); color: var(--music); }}
.tag-video {{ background: var(--video-bg); color: var(--video); }}
.tag-comic {{ background: var(--comic-bg); color: var(--comic); }}
.tag-live {{ background: var(--live-bg); color: var(--live); }}
.tag-adult {{ background: var(--danger-bg); color: var(--danger); }}
.tag-ver {{
  background: var(--bg-soft);
  color: var(--fg-sub);
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
}}
.p-id {{
  margin-top: 3px;
  font-size: 11.5px;
  color: var(--fg-muted);
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}}
.p-desc {{
  margin: 0 0 12px;
  font-size: 13.5px;
  color: var(--fg-sub);
  line-height: 1.62;
  flex: 1;
}}
.p-source {{
  margin: -4px 0 10px;
  font-size: 12px;
  color: var(--fg-muted);
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 2px;
}}
.p-source a {{
  color: var(--accent);
  text-decoration: none;
  font-weight: 500;
  word-break: break-all;
}}
.p-source a:hover {{ text-decoration: underline; }}
.credits-box a {{
  color: var(--accent);
  text-decoration: none;
  font-weight: 600;
}}
.credits-box a:hover {{ text-decoration: underline; }}
.adult-hint {{
  margin: -6px 0 14px;
  font-size: 12px;
  color: var(--danger);
  opacity: 0.9;
}}
.p-actions {{
  display: flex;
  gap: 8px;
  padding-top: 12px;
  border-top: 1px solid var(--border);
}}
.btn-ghost, .btn-soft {{
  flex: 1;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  padding: 8px 10px;
  border-radius: 10px;
  font-size: 12.5px;
  font-weight: 600;
  text-decoration: none;
  cursor: pointer;
  transition: background .15s ease, color .15s ease, border-color .15s ease;
}}
.btn-ghost {{
  border: 1px solid var(--border);
  background: transparent;
  color: var(--fg-sub);
}}
.btn-ghost:hover {{
  background: var(--bg-soft);
  color: var(--fg);
  border-color: var(--border-strong);
}}
.btn-soft {{
  border: 1px solid transparent;
  background: var(--bg-soft);
  color: var(--fg);
}}
.btn-soft:hover {{ background: var(--bg-soft-hover); }}
.btn-ghost svg, .btn-soft svg {{ width: 14px; height: 14px; }}
.empty {{
  text-align: center;
  padding: 48px 16px;
  color: var(--fg-muted);
  font-size: 14px;
}}

/* Guide Section */
.section-title {{
  margin: 44px 0 16px;
  font-size: 17px;
  font-weight: 680;
  letter-spacing: -0.01em;
}}
.steps {{
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 14px;
}}
.step {{
  padding: 18px;
  border-radius: var(--radius-md);
  background: var(--bg-elev);
  border: 1px solid var(--border);
}}
.step-num {{
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 26px;
  height: 26px;
  border-radius: 8px;
  background: var(--bg-soft);
  color: var(--accent);
  font-size: 12px;
  font-weight: 700;
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  margin-bottom: 10px;
}}
.step h4 {{ margin: 0 0 6px; font-size: 14.5px; font-weight: 650; }}
.step p {{ margin: 0; font-size: 13px; color: var(--fg-sub); line-height: 1.6; }}

/* Footer */
footer {{
  margin-top: 44px;
  padding-top: 20px;
  border-top: 1px solid var(--border);
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
  font-size: 12.5px;
  color: var(--fg-muted);
}}
footer a {{ color: var(--fg-sub); text-decoration: none; }}
footer a:hover {{ color: var(--fg); }}
.foot-links {{ display: flex; gap: 16px; flex-wrap: wrap; }}

/* Toast */
.toast {{
  position: fixed;
  left: 50%;
  bottom: 28px;
  transform: translate(-50%, 16px);
  padding: 10px 18px;
  border-radius: 999px;
  background: var(--fg);
  color: var(--bg);
  font-size: 13px;
  font-weight: 600;
  box-shadow: 0 12px 30px rgba(0, 0, 0, 0.35);
  opacity: 0;
  pointer-events: none;
  transition: opacity .2s ease, transform .2s ease;
  z-index: 50;
}}
.toast.show {{
  opacity: 1;
  transform: translate(-50%, 0);
}}

@keyframes fadeUp {{
  from {{ opacity: 0; transform: translateY(8px); }}
  to {{ opacity: 1; transform: translateY(0); }}
}}
@media (max-width: 760px) {{
  .shell {{ padding: 14px 14px 48px; }}
  .topbar {{ margin-bottom: 24px; }}
  .live-pill {{ display: none; }}
  .steps {{ grid-template-columns: 1fr; }}
  .search-wrap {{ flex: 1 1 100%; }}
  .btn-primary {{ width: 100%; }}
}}
</style>
</head>
<body>
<div class="backdrop"></div>
<div class="shell">
  <header class="topbar">
    <a class="brand" href="./">
      <span class="brand-mark">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="6 4 20 12 6 20 6 4" fill="currentColor" stroke="none"/></svg>
      </span>
      <span>{title_esc}</span>
    </a>
    <div class="nav-right">
      <span class="live-pill"><span class="live-dot"></span>自动同步 · {len(entries)} 个插件</span>
      <button class="icon-btn" id="themeBtn" type="button" title="切换深浅色主题" aria-label="切换深浅色主题">
        <svg id="themeIcon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"></svg>
      </button>
      <a class="icon-btn" href="https://github.com/my-name-is-alan/idj-plugins" target="_blank" rel="noopener" title="查看插件仓库" aria-label="查看插件仓库">
        <svg viewBox="0 0 24 24" fill="currentColor"><path d="M12 2C6.48 2 2 6.58 2 12.26c0 4.54 2.87 8.39 6.84 9.75.5.09.68-.22.68-.49 0-.24-.01-.88-.01-1.73-2.78.62-3.37-1.37-3.37-1.37-.45-1.18-1.11-1.5-1.11-1.5-.91-.64.07-.63.07-.63 1 .07 1.53 1.05 1.53 1.05.9 1.57 2.36 1.12 2.94.86.09-.67.35-1.12.63-1.38-2.22-.26-4.56-1.14-4.56-5.07 0-1.12.39-2.03 1.03-2.75-.1-.26-.45-1.3.1-2.71 0 0 .84-.28 2.75 1.05A9.36 9.36 0 0 1 12 6.84c.85 0 1.71.12 2.51.35 1.91-1.33 2.75-1.05 2.75-1.05.55 1.41.2 2.45.1 2.71.64.72 1.03 1.63 1.03 2.75 0 3.94-2.34 4.81-4.57 5.06.36.32.68.94.68 1.9 0 1.37-.01 2.48-.01 2.82 0 .27.18.59.69.49A10.26 10.26 0 0 0 22 12.26C22 6.58 17.52 2 12 2Z"/></svg>
      </a>
    </div>
  </header>

  <section class="hero">
    <div class="eyebrow">iOS / Android / PC 通用 · <strong>idj1 插件协议</strong></div>
    <h1>一个订阅地址，收齐常用源</h1>
    <p class="hero-sub">在 i短剧 App 中添加下方 HTTPS 订阅链接，即可一键批量安装所有短剧、小说、音乐与漫画插件，并在新版本发布后直接检测升级。</p>

    <div class="sub-card">
      <div class="sub-label-row">
        <span class="sub-label">官方订阅地址（HTTPS）</span>
        <div class="sub-links">
          <a href="subscription.json" target="_blank" rel="noopener">查看原始 JSON</a>
          <a href="#guide">导入教程</a>
        </div>
      </div>
      <div class="sub-bar">
        <input class="sub-input" id="subUrl" value="{sub_url_esc}" readonly aria-label="订阅地址">
        <button class="btn-primary" id="copySub" type="button">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="9" y="9" width="13" height="13" rx="2.5"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>
          <span>复制订阅地址</span>
        </button>
      </div>
    </div>
  </section>

  <section aria-label="插件列表">
    <div class="toolbar">
      <div class="pills" id="filterBar">{"".join(filter_buttons)}</div>
      <div class="search-wrap">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>
        <input class="search-input" id="searchInput" type="search" placeholder="搜索插件名称或功能…" aria-label="搜索插件">
      </div>
    </div>

    {adult_callout}

    <div class="grid" id="pluginGrid">{"".join(cards_html)}</div>
    <div class="empty" id="emptyState" hidden>没有找到匹配的插件，换个关键词试试。</div>
  </section>

  <section id="guide" aria-label="导入教程">
    <h2 class="section-title">三步完成订阅与更新</h2>
    <div class="steps">
      <div class="step">
        <div class="step-num">01</div>
        <h4>复制订阅链接</h4>
        <p>点击上方「复制订阅地址」，也可以在下方卡片中单独复制或下载某一个 <code>.idjplugin</code> 文件。</p>
      </div>
      <div class="step">
        <div class="step-num">02</div>
        <h4>粘贴到插件管理</h4>
        <p>打开 i短剧 App → 进入「我的 → 插件管理 → 添加订阅地址」，粘贴链接并确认拉取清单。</p>
      </div>
      <div class="step">
        <div class="step-num">03</div>
        <h4>一键安装与升级</h4>
        <p>点击「全部安装」批量导入；后期有新源或新版时，点击「检查更新 / 刷新订阅」即可一键升级。</p>
      </div>
    </div>
  </section>

  {credits_section}

  <footer>
    <span>最近同步：{now_cst} (UTC+8) · 共 {len(entries)} 个插件</span>
    <div class="foot-links">
      <a href="https://github.com/my-name-is-alan/iDuanJu/releases" target="_blank" rel="noopener">下载 i短剧 App</a>
      <a href="subscription.json" target="_blank" rel="noopener">subscription.json</a>
      <a href="https://github.com/my-name-is-alan/idj-plugins" target="_blank" rel="noopener">GitHub</a>
    </div>
  </footer>
</div>

<div class="toast" id="toast" role="status" aria-live="polite"></div>

<script>
(function() {{
  var toastEl = document.getElementById('toast');
  var toastTimer;
  function showToast(msg) {{
    toastEl.textContent = msg;
    toastEl.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function() {{ toastEl.classList.remove('show'); }}, 2200);
  }}

  function copyText(text, okMsg) {{
    if (navigator.clipboard && navigator.clipboard.writeText) {{
      navigator.clipboard.writeText(text).then(function() {{ showToast(okMsg); }}).catch(function() {{ fallbackCopy(text, okMsg); }});
    }} else {{
      fallbackCopy(text, okMsg);
    }}
  }}
  function fallbackCopy(text, okMsg) {{
    var ta = document.createElement('textarea');
    ta.value = text;
    ta.style.position = 'fixed';
    ta.style.opacity = '0';
    document.body.appendChild(ta);
    ta.select();
    try {{ document.execCommand('copy'); showToast(okMsg); }} catch (e) {{ showToast('请长按或手动复制链接'); }}
    document.body.removeChild(ta);
  }}

  var subInput = document.getElementById('subUrl');
  subInput.addEventListener('click', function() {{ subInput.select(); }});
  document.getElementById('copySub').addEventListener('click', function() {{
    copyText(subInput.value, '已复制订阅地址，可直接粘贴到 App');
  }});

  document.querySelectorAll('.copy-pkg').forEach(function(btn) {{
    btn.addEventListener('click', function() {{
      copyText(btn.dataset.url, '已复制「' + btn.dataset.label + '」直链');
    }});
  }});

  // Filtering + Search
  var activeType = 'all';
  var cards = Array.from(document.querySelectorAll('.p-card'));
  var emptyEl = document.getElementById('emptyState');
  var searchEl = document.getElementById('searchInput');

  function applyFilters() {{
    var q = (searchEl.value || '').trim().toLowerCase();
    var shown = 0;
    cards.forEach(function(c) {{
      var okType = activeType === 'all' || c.dataset.type === activeType;
      var okQuery = !q || c.dataset.search.indexOf(q) !== -1;
      var vis = okType && okQuery;
      c.hidden = !vis;
      if (vis) shown++;
    }});
    emptyEl.hidden = shown > 0;
  }}

  document.getElementById('filterBar').addEventListener('click', function(ev) {{
    var btn = ev.target.closest('.pill');
    if (!btn) return;
    activeType = btn.dataset.filter;
    document.querySelectorAll('.pill').forEach(function(b) {{ b.classList.toggle('active', b === btn); }});
    applyFilters();
  }});
  searchEl.addEventListener('input', applyFilters);

  // Theme Toggle
  var sunSvg = '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/>';
  var moonSvg = '<path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/>';
  var themeIcon = document.getElementById('themeIcon');
  function syncIcon() {{
    var isDark = document.documentElement.dataset.theme !== 'light';
    themeIcon.innerHTML = isDark ? sunSvg : moonSvg;
  }}
  syncIcon();
  document.getElementById('themeBtn').addEventListener('click', function() {{
    var next = document.documentElement.dataset.theme === 'light' ? 'dark' : 'light';
    document.documentElement.dataset.theme = next;
    localStorage.setItem('idj_sub_theme', next);
    syncIcon();
  }});
}})();
</script>
</body>
</html>
"""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", default="https://my-name-is-alan.github.io/idj-plugins")
    ap.add_argument("--name", default="i短剧插件订阅源")
    ap.add_argument("--in-place", action="store_true", help="Write subscription.json and updated packages into repo root")
    ap.add_argument("--out", default="", help="Output directory for static GitHub Pages site")
    args = ap.parse_args()

    repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    src_pkg_dir = os.path.join(repo_root, "packages")
    base_url = args.base_url.rstrip("/")

    out_dirs = []
    if args.in_place:
        out_dirs.append(repo_root)
    if args.out:
        out_site = os.path.abspath(args.out)
        if os.path.exists(out_site):
            shutil.rmtree(out_site)
        os.makedirs(os.path.join(out_site, "packages"), exist_ok=True)
        out_dirs.append(out_site)
    if not out_dirs:
        out_dirs.append(repo_root)

    entries = []
    processed = {}

    for fname in sorted(os.listdir(src_pkg_dir)):
        if not fname.endswith(".idjplugin"):
            continue
        fpath = os.path.join(src_pkg_dir, fname)
        with open(fpath, "r", encoding="utf-8") as f:
            bundle = json.load(f)
        manifest = bundle.get("manifest")
        files = bundle.get("files")
        if not isinstance(manifest, dict) or not isinstance(files, dict):
            raise SystemExit(f"Invalid .idjplugin format: {fname}")

        entry_file = manifest.get("entry", "main.js")
        source = files.get(entry_file)
        if not isinstance(source, str):
            raise SystemExit(f"Missing entry {entry_file} in {fname}")

        computed_hash = sha256_b64(source)
        integrity = manifest.setdefault("integrity", {})
        integrity_files = integrity.setdefault("files", {})
        if not integrity.get("signature"):
            integrity_files[entry_file] = computed_hash
            manifest["update"] = {"url": f"{base_url}/packages/{fname}"}

        author = manifest.get("author") if isinstance(manifest.get("author"), dict) else {}
        serialized = json.dumps(bundle, ensure_ascii=False, indent=2) + "\n"
        entries.append({
            "id": manifest["id"],
            "name": manifest["name"],
            "version": manifest["version"],
            "type": manifest.get("type", "video"),
            "adult": bool(manifest.get("adult", False)),
            "description": manifest.get("description", ""),
            "manifest": f"packages/{fname}",
            "_fname": fname,
            "_size": len(serialized.encode("utf-8")),
            "_author_name": str(author.get("name") or ""),
            "_author_contact": str(author.get("contact") or ""),
        })
        processed[fname] = serialized

    entries.sort(key=lambda e: (TYPE_ORDER.get(e["type"], 99), e["adult"], e["name"]))
    public_entries = [{k: v for k, v in e.items() if not k.startswith("_")} for e in entries]
    subscription = {
        "name": args.name,
        "plugins": public_entries,
    }
    sub_json = json.dumps(subscription, ensure_ascii=False, indent=2) + "\n"
    index_html = render_html(args.name, base_url, entries)

    for out in out_dirs:
        os.makedirs(os.path.join(out, "packages"), exist_ok=True)
        for fname, content in processed.items():
            with open(os.path.join(out, "packages", fname), "w", encoding="utf-8") as f:
                f.write(content)
        with open(os.path.join(out, "subscription.json"), "w", encoding="utf-8") as f:
            f.write(sub_json)
        with open(os.path.join(out, "index.html"), "w", encoding="utf-8") as f:
            f.write(index_html)
        with open(os.path.join(out, ".nojekyll"), "w", encoding="utf-8") as f:
            f.write("")

    print(f"Built subscription with {len(entries)} plugins -> {', '.join(out_dirs)}")


if __name__ == "__main__":
    main()
