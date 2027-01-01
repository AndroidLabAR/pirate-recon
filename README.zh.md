# PirateRecon 🏴‍☠️

[العربية](README.md) · [English](README.en.md) · **简体中文**

一个 Python 命令行工具（无任何外部依赖），通过 **freeapi.so**（Monid 服务商，内部提供方 `sft`）进行社交媒体营销研究：拆解竞品内容（hooks）、从 Reddit 获取客户声音与异议、在签约前筛选网红、监测提及与趋势——覆盖 **TikTok、Reddit 和 YouTube**，只需一个 `MONID_KEY` 密钥。

它覆盖 freeapi.so 上列出的**全部 17 个接口**：每个平台的搜索、主页、帖子、单条帖子、评论和字幕（Reddit 没有字幕）。

## 功能

| 用途 | 命令 |
|---|---|
| 拆解竞品内容（hooks、结构、规律） | `recon` · `hooks` · `matrix` |
| Reddit 客户声音（异议、换产品的原因、用户语言） | `objections` · `gap` |
| 签约前筛选网红（真实互动、播放量波动） | `vet` |
| 竞品受众评论 | `poach` |
| 趋势与提及监测 | `mentions` · `diff` |
| 导出结果 | `export` |
| 直接访问每个接口 | `search` · `profile` · `posts` · `post` · `comments` · `transcript` · `raw` · `endpoints` |

它不提供广告数据、人口统计或你自己账号的分析。限额使它成为**抽样**工具而非完整爬虫，数据可能有延迟。

## 安装

需要 Python 3.9 或更高版本，无依赖。

```bash
git clone https://github.com/AndroidLabAR/pirate-recon.git
cd pirate-recon
python3 pirate.py plan
# 或作为包安装：
pip install .
pirate plan
```

在 Android 上可在 **Termux** 中运行：用 `pkg install python` 安装 Python，然后使用相同命令。

## 密钥

从 <https://app.monid.ai> 获取 Monid 密钥，然后：

```bash
export MONID_KEY=your_key_here
# 可选备用密钥：当网关以 429 拒绝第一个时自动尝试
export MONID_KEY_2=another_key
```

变量也可以放在运行目录旁的 `.env` 文件中（见 `.env.example`）。代码中没有硬编码密钥。`MONID_API_KEY` 也可作为别名。

## 推荐顺序

```bash
python3 pirate.py plan                          # 每日预算与用量
python3 pirate.py recon "meal prep" --top 20    # 1 侦察
python3 pirate.py hooks "meal prep" --top 8     # 2 从字幕提取 hooks
python3 pirate.py matrix                        # 3 结论：每种模式的平均播放量
python3 pirate.py objections "meal prep"        # 4 异议库
python3 pirate.py gap "meal prep" --top 20      # 5 需求缺口（较重）
python3 pirate.py vet --handle someone --plat tiktok
python3 pirate.py poach "competitor name"       # 较重：在侦察之后
python3 pirate.py mentions "brand" && python3 pirate.py diff "brand"
python3 pirate.py export --what hooks > hooks.csv
```

每日预算：120 次搜索 / 40 次字幕 / 40 次评论。运行 `python3 pirate.py --help` 查看全部命令与选项。

## 许可证

MIT — 见 [LICENSE](LICENSE)。
