#!/usr/bin/env python3
"""Build subscription.json, inject update.url into packages/*.idjplugin, and generate Pages site."""
import argparse
import base64
import hashlib
import html
import json
import os
import shutil
import sys

TYPE_ORDER = {"shortdrama": 0, "music": 1, "video": 2, "comic": 3, "live": 4}
TYPE_LABEL = {"shortdrama": "短剧", "music": "音乐", "video": "视频", "comic": "漫画", "live": "直播"}


def sha256_b64(text: str) -> str:
    return "sha256-" + base64.b64encode(hashlib.sha256(text.encode("utf-8")).digest()).decode("ascii")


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

        # Verify/pin file hash & inject HTTPS update.url so iOS/Android check-updates works directly.
        computed_hash = sha256_b64(source)
        integrity = manifest.setdefault("integrity", {})
        integrity_files = integrity.setdefault("files", {})
        if not integrity.get("signature"):
            integrity_files[entry_file] = computed_hash
            manifest["update"] = {"url": f"{base_url}/packages/{fname}"}

        rel_manifest = f"packages/{fname}"
        entries.append({
            "id": manifest["id"],
            "name": manifest["name"],
            "version": manifest["version"],
            "type": manifest.get("type", "video"),
            "adult": bool(manifest.get("adult", False)),
            "description": manifest.get("description", ""),
            "manifest": rel_manifest,
            "_fname": fname,
        })
        processed[fname] = json.dumps(bundle, ensure_ascii=False, indent=2) + "\n"

    entries.sort(key=lambda e: (TYPE_ORDER.get(e["type"], 99), e["adult"], e["name"]))
    public_entries = [{k: v for k, v in e.items() if not k.startswith("_")} for e in entries]
    subscription = {
        "name": args.name,
        "plugins": public_entries,
    }
    sub_json = json.dumps(subscription, ensure_ascii=False, indent=2) + "\n"

    sub_url = f"{base_url}/subscription.json"
    rows = []
    for e in entries:
        tlabel = TYPE_LABEL.get(e["type"], e["type"])
        adult_badge = ' <span class="badge warn">18+</span>' if e["adult"] else ""
        fname = html.escape(e["_fname"])
        rows.append(
            f"<tr>"
            f"<td><strong>{html.escape(e['name'])}</strong>{adult_badge}<div class='sub'>{html.escape(e['id'])}</div></td>"
            f"<td><span class='badge'>{html.escape(tlabel)}</span></td>"
            f"<td><code>v{html.escape(e['version'])}</code></td>"
            f"<td>{html.escape(e['description'])}</td>"
            f"<td><a href='packages/{fname}'>下载</a></td>"
            f"</tr>"
        )

    index_html = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(args.name)}</title>
<style>
  :root {{ color-scheme: light dark; --bg:#0d1117; --card:#161b22; --bd:#30363d; --fg:#e6edf3; --sub:#8b949e; --acc:#58a6ff; }}
  @media (prefers-color-scheme: light) {{ :root {{ --bg:#f6f8fa; --card:#fff; --bd:#d0d7de; --fg:#1f2328; --sub:#59636e; --acc:#0969da; }} }}
  body {{ margin:0; font:14px/1.6 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif; background:var(--bg); color:var(--fg); }}
  .wrap {{ max-width:920px; margin:32px auto; padding:0 16px; }}
  .card {{ background:var(--card); border:1px solid var(--bd); border-radius:12px; padding:20px; margin-bottom:20px; }}
  h1 {{ margin:0 0 8px; font-size:22px; }}
  p {{ margin:6px 0; color:var(--sub); }}
  .url-box {{ display:flex; gap:8px; margin-top:12px; flex-wrap:wrap; }}
  input {{ flex:1; min-width:240px; padding:10px 12px; border-radius:8px; border:1px solid var(--bd); background:var(--bg); color:var(--fg); font-family:ui-monospace,monospace; font-size:13px; }}
  button {{ padding:10px 16px; border-radius:8px; border:0; background:var(--acc); color:#fff; font-weight:600; cursor:pointer; }}
  table {{ width:100%; border-collapse:collapse; }}
  th,td {{ text-align:left; padding:10px 8px; border-bottom:1px solid var(--bd); vertical-align:top; }}
  th {{ color:var(--sub); font-weight:600; font-size:12px; }}
  .sub {{ font-size:12px; color:var(--sub); font-family:ui-monospace,monospace; }}
  .badge {{ display:inline-block; padding:2px 8px; border-radius:999px; font-size:12px; background:rgba(88,166,255,.15); color:var(--acc); }}
  .badge.warn {{ background:rgba(248,81,73,.15); color:#f85149; }}
  a {{ color:var(--acc); text-decoration:none; }}
</style>
</head>
<body>
<div class="wrap">
  <div class="card">
    <h1>{html.escape(args.name)}</h1>
    <p>打开 i短剧 App → <strong>我的 → 插件管理 → 添加订阅地址</strong>，粘贴下方地址即可一键安装全部插件并在更新后一键升级。</p>
    <div class="url-box">
      <input id="sub" value="{html.escape(sub_url)}" readonly onclick="this.select()">
      <button onclick="navigator.clipboard.writeText(document.getElementById('sub').value);this.textContent='已复制';setTimeout(()=>this.textContent='复制订阅地址',1800)">复制订阅地址</button>
    </div>
  </div>
  <div class="card">
    <h2 style="margin:0 0 12px;font-size:16px">当前收录（{len(entries)} 个插件）</h2>
    <table>
      <thead><tr><th>插件</th><th>分类</th><th>版本</th><th>说明</th><th>包</th></tr></thead>
      <tbody>{"".join(rows)}</tbody>
    </table>
  </div>
</div>
</body>
</html>
"""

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
