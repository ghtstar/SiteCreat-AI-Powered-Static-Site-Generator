# SiteCreat configurationdirectory

本directory存放 SiteCreat 的全局config file. 

## filedescription

| file | description | submitGit |
|------|------|-------------|
| `settings.yaml` | 全局configuration — site/language/build/deploy/SEO等参 |  |
| `credentials.yaml` | credentialsconfiguration — all第三方platformAPI Key/password (唯一credentialsfile) | **** (加入.gitignore) |

## 快速开始

```bash
# 1. 编辑credentialsfile, 填入你的API Key (use环境variablereference)
#    direct edit config/credentials.yaml
#    support环境variable: 值处写 ${OPENAI_API_KEY}

# 2. viewconfiguration
sitecreat config show

# 3. checkcredentials完整性
sitecreat config credentials
```

## configurationpriority级

```
command行参 > --config 指定file > config/settings.yaml > ~/.sitecreat/settings.yaml > 内置default值
```

## credentialsfileloadpriority级

```
1. 环境variable SITECREAT_CREDENTIALS_FILE 指定path
2. config/credentials.yaml (项目级, 本file)
3. ~/.sitecreat/credentials.yaml (user级)
```

## credentials安全

- `credentials.yaml` 加入 `.gitignore`, 永远not要submit Git
- 推荐use环境variable:  `credentials.yaml` 写 `${OPENAI_API_KEY}`
- settings `SITECREAT_CREDENTIALS_FILE` 环境variable可指定自定义credentialsfilepath

## support的credentialstype

| 段 | platform | purpose |
|----|------|------|
| `deploy` | rsync/SFTP/S3/CDN | deployserverpassword, S3密钥, CDN API Key |
| `ai` | OpenAI/Anthropic/Azure | AI模型API Key |
| `seo` | GSC/GA/Bing/百度/Sogou/360 | SEOplatformauthentication |
| `promo` | WordPress/Medium/LinkedIn/Twitter/Facebook/Telegram/WeChat/Weibo/Email | content发推送 |
| `backlink` | Ahrefs/SEMrush/Moz | 链analyze |
| `crawl` | BrightData/Smartproxy | crawler proxy |
| `analytics` | GA/百度statistics/Hotjar/Clarity | dataanalyze |
