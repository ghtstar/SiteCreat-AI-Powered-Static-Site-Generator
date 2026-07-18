# SiteCreat 输出目录

构建产物默认输出到 `sites/<站点名>/output/`。

如需将所有站点的构建产物统一输出到此目录，在 `.sitecreat.yaml` 中设置:
```yaml
paths:
  out_dir: out    # 全局输出目录 (项目根)
```

构建时使用 `--out` 参数可将产物输出到此目录:
```bash
sitecreat --site mysite build --out
```
