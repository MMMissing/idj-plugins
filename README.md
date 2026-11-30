# i短剧插件订阅源

本仓库托管 `idj1` 插件包并自动通过 GitHub Pages 发布订阅清单，与主程序仓库完全分离。

## 订阅地址

```text
https://my-name-is-alan.github.io/idj-plugins/subscription.json
```

在 i短剧 App 中打开 **我的 → 插件管理 → 添加订阅地址**，粘贴上方链接即可看到全部插件并一键「全部安装」。

## 后期新增或更新插件

1. **新增插件**：把新的 `xxx.idjplugin` 文件放到 `packages/` 目录（可以直接在 GitHub 网页点 `packages` → `Add file` → `Upload files` 上传，或本地 `git push`）。
2. **更新插件**：提高插件 `manifest.version`（例如 `1.0.0` → `1.0.1`），用新版 `.idjplugin` 覆盖 `packages/` 里的同名文件并提交到 `main`。
3. 提交后约 **30 秒**，GitHub Actions 会自动重新生成 `subscription.json`、自动为每个插件注入 `update.url` 并部署到 GitHub Pages。
4. 用户在 App「我的 → 插件管理」点「检查更新 / 刷新订阅」即可看到新增或可更新的插件。
