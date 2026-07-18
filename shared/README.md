# SiteCreat 享资sourcedirectory

本directory存放allsite的general资source. 

## directory结构

```
shared/
├── themes/          # generaltheme(跨site复)
├── components/      # general HTML component
├── polyfills/       # JS Polyfill 库
└── fonts/           # generalfont(含复杂文字system)
```

## themes/
generaltheme包, 可被任意siteimportuse. eachthemeinclude: 
- `variables.css` — CSS 自定义attribute
- `components.css` — componentstyle
- `responsive.css` — response式style
- `theme.yaml` — theme元data

## components/
general HTML component库, support通过 `<!-- @import:component-name -->` reference: 
- `nav-main.html` — 主导航
- `language-switcher.html` — language switch器
- `search-bar.html` — search栏
- `footer-links.html` — 脚链接
- `cookie-consent.html` — Cookie 同意banner
- `product-card.html` — productcard
- `contact-form.html` — 联系表单

## polyfills/
JS Polyfill 库, 浏览器compatible性需求load: 
- `dialog-polyfill.js` — `<dialog>` element
- `intersection-observer.js` — IntersectionObserver
- `custom-elements.js` — Web Components
- `array-at.js` — Array.prototype.at()

## fonts/
generalfontfile, support全球文字system: 
- `noto-sans/` — Noto Sans(Latin/西里尔/Greece)
- `noto-sans-sc/` — Noto Sans SC(简体Chinese)
- `noto-sans-tc/` — Noto Sans TC(繁体Chinese)
- `noto-sans-jp/` — Noto Sans JP(Japanese)
- `noto-sans-kr/` — Noto Sans KR(Korean)
- `noto-sans-arabic/` — Noto Sans Arabic(Arabic)
- `noto-sans-devanagari/` — Noto Sans Devanagari(印地文)
- `noto-sans-thai/` — Noto Sans Thai(Thai)
