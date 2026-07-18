# Shared Fonts Directory

本directory存放generalfontfile, support全球文字system. 

## fontchecklist

| directory | fontname | support文字 |
|------|----------|----------|
| `noto-sans/` | Noto Sans | Latin/西里尔/Greece |
| `noto-sans-sc/` | Noto Sans SC | 简体Chinese |
| `noto-sans-tc/` | Noto Sans TC | 繁体Chinese |
| `noto-sans-jp/` | Noto Sans JP | Japanese |
| `noto-sans-kr/` | Noto Sans KR | Korean |
| `noto-sans-arabic/` | Noto Sans Arabic | Arabic |
| `noto-sans-devanagari/` | Noto Sans Devanagari | 印地文 |
| `noto-sans-thai/` | Noto Sans Thai | Thai |

## usedescription

1. fontfile通过 CSS `@font-face` reference
2. build时auto集化, 仅includepageuse的字符
3. support `font-display: swap` ensure文字始终可见
4. fontfile格式: WOFF2 (priority) + WOFF (回退)

## fontloadstrategy

```css
@font-face {
  font-family: 'Noto Sans';
  src: url('/shared/fonts/noto-sans/regular.woff2') format('woff2'),
       url('/shared/fonts/noto-sans/regular.woff') format('woff');
  font-weight: 400;
  font-style: normal;
  font-display: swap;
  unicode-range: U+0000-00FF, U+0400-04FF; /* Latin+西里尔 */
}
```

## 注意事项

- fontfile需manualdownload放入对应directory
- download地址: https://fonts.google.com/noto
- 商业usefree (OFL License)
- build时 `engine/design/font_optimizer.py` auto集化
