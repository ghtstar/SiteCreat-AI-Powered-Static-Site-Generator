# SiteCreat 输出目录

构建产物默认输出到 `sites/<站点名>/dist/`。

## 目录结构

每个站点的 `dist/` 目录包含完整的 SEO/GEO 优化静态站点文件：

```
sites/<site-name>/dist/
├── sitemap.xml              # 主站点地图 (含 hreflang 7语言替代URL)
├── sitemap_index.xml        # 站点地图索引
├── robots.txt               # 爬虫规则 (允许所有AI训练爬虫)
├── llms.txt                 # LLM 友好内容索引 (GEO)
├── manifest.json            # 站点元数据与合规清单
├── faq.json                 # FAQ Schema.org JSON-LD
├── organization.json        # Organization Schema.org JSON-LD
├── website.json             # WebSite Schema.org JSON-LD
├── breadcrumbs.json         # BreadcrumbList Schema.org JSON-LD
├── product-*.json           # 每个产品的 Schema.org JSON-LD
└── *.html                   # 生成的静态 HTML 页面
```

## 全局输出目录

如需将所有站点的构建产物统一输出到此目录，在 `.sitecreat.yaml` 中设置:
```yaml
paths:
  out_dir: out    # 全局输出目录 (项目根)
```

构建时使用 `--out` 参数可将产物输出到此目录:
```bash
sitecreat --site www.moduleslink.com build --out
```

## 实际示例：ModulesLink 站点

完整的生产级 SEO/GEO 优化示例位于 [sites/moduleslink/dist/](../sites/moduleslink/dist/)：

| 文件 | 用途 | 大小 |
|------|------|------|
| [sitemap.xml](../sites/moduleslink/dist/sitemap.xml) | 27个URL，7语言 hreflang | 22 KB |
| [sitemap_index.xml](../sites/moduleslink/dist/sitemap_index.xml) | 子地图索引 | 1 KB |
| [robots.txt](../sites/moduleslink/dist/robots.txt) | 允许12+个AI爬虫 | 2 KB |
| [llms.txt](../sites/moduleslink/dist/llms.txt) | LLM 友好索引 | 4.5 KB |
| [faq.json](../sites/moduleslink/dist/faq.json) | 10个Q&A JSON-LD | 8 KB |
| [organization.json](../sites/moduleslink/dist/organization.json) | 组织结构化数据 | 3.6 KB |
| [product-multi-protocol-gateways.json](../sites/moduleslink/dist/product-multi-protocol-gateways.json) | 产品结构化数据 | 4.2 KB |
| [website.json](../sites/moduleslink/dist/website.json) | 网站结构化数据 | 2.5 KB |
| [breadcrumbs.json](../sites/moduleslink/dist/breadcrumbs.json) | 面包屑结构化数据 | 2 KB |
| [manifest.json](../sites/moduleslink/dist/manifest.json) | 元数据与合规清单 | 3.3 KB |

### 合规性验证

所有输出文件均通过：
- ✅ JSON 语法验证 (python3 json.load)
- ✅ XML 语法验证 (python3 xml.etree.ElementTree.parse)
- ✅ Schema.org 结构化数据规范
- ✅ Sitemaps.org 协议规范
- ✅ Google Search Central hreflang 规范
- ✅ robots.txt 规范 (Google/Bing/Baidu/Yandex)

### 引用的国际标准

输出内容引用了以下 23 项国际标准，确保专业可信：
- IEC 61010-1, IEC 60664-1, IEC 60529, IEC 60721-3-3, IEC 61158, IEC 61784, IEC 62443-3-3, IEC 62443-4-2, IEC 62541, IEC 60715, IEC 61076-2-101
- EN 61000-6-2, EN 61000-6-4
- ISO 9001:2015, ISO/IEC 20922, ISO 11898
- IEEE 802.1Qbv, IEEE 802.1AS, IEEE 802.3
- NIST SP 800-82 Rev. 3
- MIL-HDBK-217F
- IPC-CC-830, IPC-A-610 Class 3
