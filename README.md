# i短剧插件订阅源

本仓库托管 `idj1` 插件包并自动通过 GitHub Pages 发布订阅清单，与主程序仓库 [my-name-is-alan/iDuanJu](https://github.com/my-name-is-alan/iDuanJu) 完全分离。

## 订阅地址

```text
https://my-name-is-alan.github.io/idj-plugins/subscription.json
```

在 i短剧 App 中打开 **我的 → 插件管理 → 添加订阅地址**，粘贴上方链接即可看到全部插件并一键「全部安装」。

> 含 `18+` 标记的插件导入后需在 App「我的 → 片源管理」解锁隐藏片源后展示；部分海外或加密流媒体源需要配合最新版 App（`v1.0.2+`）与合适网络环境使用。

## 来源仓库与原作者致谢（Attribution）

本仓库尊重每一位开源社区与插件作者的劳动成果，所有改编或收录的插件均在各自 `manifest.author` 与描述中明确保留原作者及来源仓库信息：

| 来源 / 作者 | 仓库链接 | 收录范围与说明 |
| :--- | :--- | :--- |
| **twobirdsfly / Hentai-Park** | https://github.com/twobirdsfly/Hentai-Park | `packages/hp-*.idjplugin`（共 40 个 `com.iduanju.hp.*` 插件）：基于 `Hentai-Park` 开源项目的站点解析规则适配封装为 `idj1` 格式，完整保留原作者及仓库链接。 |
| **s949492225（syiyi）** | https://github.com/s949492225/91porn | `packages/91porn.idjplugin`（`com.idj.bundled.91porn`）：91Porn 视频源插件源码与维护版本，修复登录、最近加精和当前最热播放解析。 |
| **iDuanJu 社区维护** | https://github.com/my-name-is-alan/idj-plugins | 短剧（红果短剧、黄果短剧）、小说（番茄小说，内置 `openfanqie` MIT 搜索协议模块）、音乐（网易云音乐、汽水音乐、QQ 音乐、酷狗音乐、全平台音乐目录）、漫画（包子漫画、MangaDex、18comic、Komikindo、Manga18fx）及常见视频插件。 |

如原作者对本仓库的收录、署名方式或内容有任何意见与调整需求，请随时提交 Issue，我们将第一时间配合修改或下架。

## 后期新增或更新插件

1. **新增插件**：把新的 `xxx.idjplugin` 文件放到 `packages/` 目录（可在 GitHub 网页上传或本地 `git push`），务必在 `manifest.author` 中标注作者与来源仓库。
2. **更新插件**：提高插件 `manifest.version`（例如 `1.0.0` → `1.0.1`），用新版 `.idjplugin` 覆盖 `packages/` 里的同名文件并提交到 `main`。
3. 提交后约 **30 秒**，GitHub Actions 会自动重新生成 `subscription.json`、自动为每个插件注入 `update.url` 并部署到 GitHub Pages。
4. 用户在 App「我的 → 插件管理」点「检查更新 / 刷新订阅」即可看到新增或可更新的插件。
