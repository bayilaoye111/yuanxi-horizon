---
layout: default
title: "Horizon Summary: 2026-12-29 (ZH)"
date: 2026-12-29
lang: "zh"
---

{% raw %}
> 从 111 条内容中筛选出 20 条重要资讯。

---

**AI 前沿**
1. [15 个小实验拆解 AI 可靠性](#item-ai-frontier-1) ⭐️ 6.0/10
2. [低审查模型服务引发讨论](#item-ai-frontier-2) ⭐️ 6.0/10

**科技新闻**
1. [Ansible 官方仓库被曝遭入侵](#item-tech-news-1) ⭐️ 8.0/10
2. [Claude 宣布移除反欺诈测试](#item-tech-news-2) ⭐️ 7.0/10
3. [迁离 Claude 引发社区讨论](#item-tech-news-3) ⭐️ 6.0/10
4. [钓鱼扫描的域名与规则盲区](#item-tech-news-4) ⭐️ 6.0/10
5. [2027 年公共领域作品前瞻](#item-tech-news-5) ⭐️ 5.0/10

**开源项目**
1. [RAGFlow：智能体上下文基础设施](#item-oss-projects-1) ⭐️ 8.0/10
2. [impeccable：智能体设计指导](#item-oss-projects-2) ⭐️ 7.0/10
3. [Claymation with Three.js：互动黏土动画](#item-oss-projects-3) ⭐️ 7.0/10
4. [Agent-Reach：跨平台信息接入](#item-oss-projects-4) ⭐️ 7.0/10
5. [raea：本地渲染引擎](#item-oss-projects-5) ⭐️ 7.0/10
6. [agent-wechat：开源微信客户端](#item-oss-projects-6) ⭐️ 7.0/10
7. [Horizon：个人新闻雷达](#item-oss-projects-7) ⭐️ 7.0/10
8. [hermes-agent：成长型智能体](#item-oss-projects-8) ⭐️ 6.0/10
9. [mattpocock/skills：工程师代理技能集](#item-oss-projects-9) ⭐️ 6.0/10
10. [HeyPuter/everything：从零重建软件](#item-oss-projects-10) ⭐️ 5.0/10
11. [CVPage：简历转作品集](#item-oss-projects-11) ⭐️ 5.0/10
12. [Modelling a building FM/PM firm in plain JS：物业经营测算](#item-oss-projects-12) ⭐️ 5.0/10

**商业创投**
1. [极简硬件的需求验证难题](#item-business-venture-1) ⭐️ 6.0/10

---

## AI 前沿

<a id="item-ai-frontier-1"></a>
### [15 个小实验拆解 AI 可靠性](https://dev.to/sachinchaurasiya/i-ran-15-small-experiments-on-ai-heres-what-each-one-showed-me-1pba) ⭐️ 6.0/10

Sachin Chaurasiya 分享了涵盖词元、注意力、RAG、Agent 和评估等主题的 15 个 AI 小实验，展示模型机制与实际使用中的可靠性问题。作者报告，Claude 因工具的权威性标签连续 20 次选择错误价格来源；另一个小模型在提前过滤未生效的退款政策后，答对次数从 25 次中的 11 次提升至 25 次全对。作者强调这些只是小规模运行而非基准测试，许多实验使用笔记本上的小模型，具体模型信息需查看对应视频或说明，不能据此推断普遍表现。

rss · dev.to WebDev · 12月29日 11:57

**「为什么值得读」** 这些案例把可靠性检查落到了工具描述、知识库时效、输入过滤和评估器验证等具体环节。尤其值得注意的是，作者的小型重排器实验修好了 100 题中的 5 题，却弄错了另外 6 题，提醒开发者不要把增加组件直接等同于效果提升。

**「落地建议」** 为现有 Agent 建立一组可重复的回归测试，覆盖工具描述变化、过期文档和未生效政策，并对比加入过滤或重排前后的答对与答错情况。

**标签**: `#AI Agent`, `#工具选择`, `#模型可靠性`, `#AI原理`, `#实验分享`

---

<a id="item-ai-frontier-2"></a>
### [低审查模型服务引发讨论](https://openuncensored.com/) ⭐️ 6.0/10

OpenUncensored 以类似 OpenRouter 的低审查模型服务定位出现在 Hacker News 讨论中。评论者提到 Monero 支付、Tor 访问及去拒绝化 DeepSeek 的使用体验，但所给材料缺少官方功能说明，尚不足以核实这些说法及其隐私保障。模型清单、价格和性能实测也未提供，社区仍在追问去拒绝化模型的来源，以及不同处理方法对幻觉率的影响。

hackernews · HN Free Deals &amp; Perks · 12月29日 01:30 · [社区讨论](https://news.ycombinator.com/item?id=51097527)

**「关注价值」** 这场讨论呈现了低审查模型用户对访问便利、隐私和回答可靠性的多重需求，也提醒模型服务选型者：减少拒答之外，还需要单独验证输出质量。

**「建议行动」** 试用前先核对模型来源、价格和数据留存政策，再用同一组任务对比原版与去拒绝化版本的拒答情况和事实准确性。

**标签**: `#AI工具`, `#模型服务`, `#低审查模型`, `#隐私`, `#DeepSeek`

---

## 科技新闻

<a id="item-tech-news-1"></a>
### [Ansible 官方仓库被曝遭入侵](https://lava.security/blog/ansible-galaxy-compromise) ⭐️ 8.0/10

一篇在 Hacker News 分享的文章称，Ansible Galaxy 官方仓库遭到入侵。社区评论援引文章内容，建议自 12 月 7 日起直接或经镜像、缓存下载集合的组织核验其完整性。现有材料仅含标题、RSS 信息及评论摘录，缺少原文细节，尚无法确认攻击方式、受影响组件和实际影响范围。

hackernews · HN Free Deals &amp; Perks · 12月28日 17:00 · [社区讨论](https://news.ycombinator.com/item?id=51090466)

**「推荐理由」** 该消息涉及自动化运维组件的供应链安全，值得使用 Ansible Galaxy 的开发和运维团队关注；评论提及的镜像与缓存下载路径也应纳入排查视野，但不能据此认定相关组件均已被污染。

**「建议行动」** 使用相关仓库的团队可先梳理自 12 月 7 日起获取的集合版本、来源及镜像或缓存记录，核验完整性，并关注官方公告以确认受影响范围。

**标签**: `#Ansible`, `#Ansible Galaxy`, `#软件供应链安全`, `#安全事件`, `#开源生态`

---

<a id="item-tech-news-2"></a>
### [Claude 宣布移除反欺诈测试](https://support.claude.com/en/articles/19289096-removing-a-fraud-prevention-test-from-claude) ⭐️ 7.0/10

Claude 支持页面宣布移除一项反欺诈测试，社区讨论聚焦设备数据收集与用户知情问题。社区评论援引页面称，测试于 12 月 15 日至 27 日覆盖使用桌面端的免费及付费账户中不足 10%，收集内容包括经本机哈希处理后上传的设备标识，相关数据正在删除。所供材料未包含公告全文，无法独立核对上述细节、确认完整收集范围或判断具体账户是否受影响，也不足以认定发生数据泄露。

hackernews · HN Free Deals &amp; Perks · 12月29日 01:18 · [社区讨论](https://news.ycombinator.com/item?id=51097445)

**「推荐理由」** 对使用桌面端人工智能工具的开发者和企业，这起事件提示应将设备信息采集、测试告知机制与数据删除承诺纳入工具评估，不能只关注输入的代码和文档。

**「建议动作」** 桌面端用户可查阅官方公告全文，重点核对账户影响查询方式、完整数据清单及删除进展，并关注后续说明。

**标签**: `#Claude`, `#Anthropic`, `#用户隐私`, `#数据收集`, `#反欺诈`, `#平台透明度`

---

<a id="item-tech-news-3"></a>
### [迁离 Claude 引发社区讨论](https://de-claude.net/) ⭐️ 6.0/10

Hacker News 上的“Time to DeClaude”引发大量讨论，所给订阅源快照显示约有 1800 分、超过 420 条评论，话题涉及迁离 Claude 的体验、替代工具及大模型服务的用户黏性。部分评论者称迁移顺利，也有工具作者推荐文档与交互式产物的替代方案，但这些均属社区陈述，不能代表普遍体验。现有材料缺少文章正文及触发讨论的具体事件证据，无法据此确认 Anthropic 存在重大平台或政策变动，也无法判断用户流失规模。

hackernews · HN Free Deals &amp; Perks · 12月28日 20:36 · [社区讨论](https://news.ycombinator.com/item?id=51093837)

**「为何关注」** 讨论提示开发者在评估模型服务时，应区分模型本身的可替换性与文档、交互式产物等工作流的迁移成本；评论中的“几乎零切换成本”仍只是个人观点。

**「建议动作」** 建议先盘点现有工作流对 Claude 专属功能的依赖，再用实际任务小规模验证替代方案，并关注原文及官方后续信息。

**标签**: `#Claude`, `#Anthropic`, `#大语言模型`, `#用户迁移`, `#行业讨论`

---

<a id="item-tech-news-4"></a>
### [钓鱼扫描的域名与规则盲区](https://dev.to/buranhost/our-phishing-scan-said-the-server-was-clean-by-name-it-was-a-fake-government-portal-3ii2) ⭐️ 6.0/10

托管服务商 Buran.host 自述，其每日扫描先后漏掉同一客户两台服务器上的仿冒政府与邮政服务页面：直接访问服务器地址命中默认占位页，携带相应域名访问才显示仿冒站点。作者进一步测试发现，即使让扫描器看到仿冒邮政页面，规则仍因缺少对应品牌、表单不含密码字段而漏报，暴露出页面发现与内容识别两层盲区。两起案例均由投诉推动发现，现有证据来自服务商自述，不能据此推断其他平台的受影响范围。

rss · dev.to WebDev · 12月29日 11:54

**「推荐理由」** 该案例提醒托管与安全团队，扫描结果正常可能只是检查了默认站点，而品牌加密码框的规则也会遗漏索取银行账户等信息的仿冒页面；投诉响应能力同样值得纳入检测体系。

**「建议动作」** 建议排查扫描器是否实际访问已知域名对应的站点，补充非密码类敏感信息表单的识别测试，并检查钓鱼投诉的响应时效。

**标签**: `#网络安全`, `#钓鱼网站`, `#安全扫描`, `#虚拟主机`, `#托管服务`

---

<a id="item-tech-news-5"></a>
### [2027 年公共领域作品前瞻](https://publicdomainreview.org/features/entering-the-public-domain/2027/) ⭐️ 5.0/10

《公共领域评论》关于 2027 年作品进入公共领域的专题，在黑客新闻社区引发版权期限、作品数字化与再利用的讨论。社区用户提及老电影、国际象棋书籍和字体，并表达对高清数字化版本的期待；但所给材料缺少专题正文，无法确认具体作品清单及适用法域。

hackernews · HN Free Deals &amp; Perks · 12月28日 19:39 · [社区讨论](https://news.ycombinator.com/item?id=51092981)

**「推荐理由」** 这类清单可为数字档案、电子出版和文化内容产品提供选材线索，但社区评论不能作为版权状态的确认依据。

**「建议动作」** 可收藏专题作为选材入口，实际再利用前核对作品在目标法域的版权状态及所用版本的权利情况。

**标签**: `#公共领域`, `#版权`, `#数字文化`, `#Hacker News`

---

## 开源项目

<a id="item-oss-projects-1"></a>
### [RAGFlow：智能体上下文基础设施](https://github.com/infiniflow/ragflow) ⭐️ 8.0/10

RAGFlow 是一个从检索增强生成（RAG）引擎发展而来的开源项目，目前定位为智能体原生数据库。其核心方向已从 RAG 引擎扩展到面向智能体的上下文基础设施。

github · infiniflow · 12月29日 12:02

**「收藏理由」** 如果你正在为 RAG 应用或智能体选择上下文基础设施，RAGFlow 值得纳入选型清单。现有材料尚不足以判断实际效果与部署成本，需要结合具体场景验证。

**「上手建议」** 前往 \[GitHub 仓库\]\(https://github.com/infiniflow/ragflow\)查看项目说明与使用方式，并选一个已有的 RAG 或智能体场景开展小规模验证。

**标签**: `#开源项目`, `#RAG`, `#智能体`, `#数据库`, `#上下文基础设施`, `#Go`

---

<a id="item-oss-projects-2"></a>
### [impeccable：智能体设计指导](https://github.com/pbakaus/impeccable) ⭐️ 7.0/10

impeccable 为编程智能体提供设计词汇与指导，帮助开发者更明确地表达界面设计要求。它涵盖设计润色、风格强化、批评与审查，旨在交付前发现并改善低质量的 AI 设计产出。

github · pbakaus · 12月29日 12:02

**「收藏理由」** 如果你常让编程智能体生成界面，却难以说清哪里需要改进，这个项目值得关注：它着眼于设计表达和交付前审查这两个环节。不过，现有资料尚不足以判断实际改善效果。

**「上手建议」** 前往 https://github.com/pbakaus/impeccable 查看使用方式，选一个已有界面尝试设计审查与润色，对比修改前后的效果。

**标签**: `#开源项目`, `#编程智能体`, `#设计工具`, `#界面审查`, `#Rust`

---

<a id="item-oss-projects-3"></a>
### [Claymation with Three.js：互动黏土动画](https://github.com/fournarin/claymation) ⭐️ 7.0/10

Claymation with Three.js 是一个基于 Three.js 的开源互动黏土动画项目，提供黏土绘制与动画创作体验。社区评论称赞其绘制界面的交互体验，也有家长反馈孩子玩得很开心；不过，有评论认为其视觉效果更接近黏土风格的定格动画，缺少真实黏土逐帧变化的手工质感。

hackernews · HN Free Deals &amp; Perks · 12月28日 16:52 · [社区讨论](https://news.ycombinator.com/item?id=51090336)

**「为什么值得试」** 如果你想找一个偏创意表达、亲子互动的开源项目，它值得一试。有家长反馈，孩子体验后还主动玩起了实体黏土，展现了数字创作连接线下动手活动的可能性。

**「上手建议」** 前往 GitHub 仓库 https://github.com/fournarin/claymation 查看项目说明与体验入口，把它作为一次黏土动画创作或亲子互动的小尝试。

**标签**: `#开源项目`, `#Three.js`, `#黏土动画`, `#创意工具`, `#互动体验`

---

<a id="item-oss-projects-4"></a>
### [Agent-Reach：跨平台信息接入](https://github.com/Panniantong/Agent-Reach) ⭐️ 7.0/10

Agent-Reach 是一个 Python 项目，旨在通过统一命令行工具，为 AI Agent 提供跨平台内容读取与搜索能力。项目描述列出的平台包括 Twitter、Reddit、YouTube、GitHub、哔哩哔哩和小红书，并宣称无需 API 费用；这一费用主张及实际可用性尚未得到所给材料之外的验证。

github · Panniantong · 12月29日 12:02

**「收藏理由」** 如果你的 AI Agent 需要从多个内容平台获取信息，统一命令行入口有望减少逐个平台接入的重复工作。不过，目前材料不足以判断平台支持的完整程度、维护质量与使用限制。

**「试用建议」** 前往 Panniantong/Agent-Reach 的 GitHub 仓库查看使用文档，先选一个目标平台验证读取与搜索效果，并核对访问要求及费用说明。

**标签**: `#开源项目`, `#Python`, `#AI Agent`, `#CLI`, `#跨平台搜索`, `#信息获取`

---

<a id="item-oss-projects-5"></a>
### [raea：本地渲染引擎](https://github.com/shinyobjectz/raea) ⭐️ 7.0/10

raea（Render Anything Engine）是一个基于 Rust 和 Bevy 的渲染引擎，主打让 AI 以 React 和 TypeScript 创建视频、动态图形、3D 与游戏。项目描述称，内容可在用户自己的 GPU 上渲染，支持 macOS、Linux 和 Windows。

github · shinyobjectz · 12月29日 12:02

**「收藏理由」** 如果你熟悉 React 和 TypeScript，又想尝试用代码制作动态视觉内容，raea 提供了一个结合 AI 辅助创作与本地 GPU 渲染的探索方向。不过，现有信息尚不足以判断其功能成熟度与实际制作效率。

**「上手建议」** 前往 GitHub 仓库 https://github.com/shinyobjectz/raea 查看安装说明与示例，优先用一个简单动态图形场景验证本机运行条件和创作流程。

**标签**: `#开源项目`, `#渲染引擎`, `#TypeScript`, `#React`, `#Rust`, `#Bevy`, `#本地GPU`, `#AI辅助创作`

---

<a id="item-oss-projects-6"></a>
### [agent-wechat：开源微信客户端](https://github.com/thisnick/agent-wechat) ⭐️ 7.0/10

thisnick/agent-wechat 是一个使用 Rust 开发的开源微信客户端替代项目，面向桌面端、命令行、API 与 AI 代理场景。项目描述提及 OpenClaw，但现有信息未说明具体功能覆盖、集成方式及稳定性。

github · thisnick · 12月29日 12:02

**「收藏理由」** 如果你希望在桌面之外通过命令行或 API 使用微信，或探索与 AI 代理的集成，这个项目值得关注。不过，目前材料不足以判断它能否替代日常客户端。

**「上手建议」** 前往 GitHub 仓库 https://github.com/thisnick/agent-wechat 查看项目文档，先确认所需功能、运行条件及已知限制，再决定是否试用。

**标签**: `#开源项目`, `#Rust`, `#微信客户端`, `#CLI`, `#API`, `#AI代理`

---

<a id="item-oss-projects-7"></a>
### [Horizon：个人新闻雷达](https://github.com/Thysrael/Horizon) ⭐️ 7.0/10

Horizon 是一个基于 Python 的开源项目，定位为个人 AI 新闻雷达，用 AI 筛选用户关注的新闻、减少信息噪声。现有介绍强调个性化的信息筛选，但尚未提供具体功能、部署方式或实际效果，仍需进一步查看仓库确认。

github · Thysrael · 12月29日 12:02

**「收藏理由」** 如果你希望减少浏览新闻的时间、聚焦自己关心的话题，这个项目的定位值得关注；不过，目前信息不足以判断其成熟度与筛选质量。

**「上手建议」** 前往 GitHub 仓库 https://github.com/Thysrael/Horizon 查看项目说明，先确认信息来源、筛选方式与运行要求，再决定是否试用。

**标签**: `#开源项目`, `#Python`, `#AI`, `#新闻聚合`, `#信息筛选`

---

<a id="item-oss-projects-8"></a>
### [hermes-agent：成长型智能体](https://github.com/NousResearch/hermes-agent) ⭐️ 6.0/10

hermes-agent 是 NousResearch 的 Python 智能体开源项目，以“与你共同成长”为定位。现有来源仅提供简短描述，尚未说明具体功能、成长机制或使用案例，因此暂时无法判断其核心能力与成熟度。

github · NousResearch · 12月29日 12:02

**「收藏理由」** 来源记录的 GitHub 星标总数及当日增长显示该项目受到关注，适合加入智能体项目观察清单；但这些指标不能替代对实际功能与可用性的验证。

**「上手建议」** 前往 https://github.com/NousResearch/hermes-agent 查看项目说明，先确认功能范围、安装要求和使用示例，再决定是否试用。

**标签**: `#开源项目`, `#Python`, `#AI Agent`, `#GitHub Trending`

---

<a id="item-oss-projects-9"></a>
### [mattpocock/skills：工程师代理技能集](https://github.com/mattpocock/skills) ⭐️ 6.0/10

mattpocock/skills 是一个面向工程师的 AI 代理技能仓库，内容来自作者自己的 .agents 目录。仓库主要语言为 Shell，亮点是分享作者个人使用的技能资源；现有材料未提供具体技能清单、使用示例或效果验证。

github · mattpocock · 12月29日 12:02

**「收藏理由」** 如果你正在整理自己的代理技能库，这个项目可作为参考，帮助寻找可复用的开发辅助技能；是否适合现有工作流，还需结合具体内容判断。

**「上手建议」** 前往 https://github.com/mattpocock/skills 查看技能内容与使用说明，优先挑选一个贴近日常开发任务的技能做小范围试用。

**标签**: `#开源项目`, `#AI代理技能`, `#开发辅助`, `#Shell`

---

<a id="item-oss-projects-10"></a>
### [HeyPuter/everything：从零重建软件](https://github.com/HeyPuter/everything) ⭐️ 5.0/10

HeyPuter/everything 是一个以 JavaScript 为主要语言的开源仓库，目标是从零重建并开源各类软件。其亮点在于这一覆盖面广的重建愿景，但现有资料没有列出具体功能、可用成果或成熟度，尚无法判断实际使用体验。

github · HeyPuter · 12月29日 12:02

**「关注理由」** 如果你关注软件的从零实现与开源替代，这个项目值得加入观察清单；收藏价值目前主要来自其目标，实际采用价值仍需进一步核实。

**「上手建议」** 前往 https://github.com/HeyPuter/everything 查看项目说明与代码，先确认已完成的软件、运行方式和当前限制，再决定是否试用。

**标签**: `#JavaScript`, `#开源项目`, `#GitHub热门`, `#软件重建`

---

<a id="item-oss-projects-11"></a>
### [CVPage：简历转作品集](https://dev.to/crayonhua/how-i-built-a-zero-llm-pdf-resume-to-portfolio-site-builder-with-6-themes-on-a-4c8g-vm-465g) ⭐️ 5.0/10

CVPage 是一款将 PDF/DOCX 简历转换为作品集网站的在线工具，据作者介绍，无需注册、不依赖 LLM，通过 PyMuPDF 与正则分段提取简历信息。它提供六种主题和分屏实时预览，并支持生成二维码、附带原始 PDF 下载以及查看访问与下载记录，其中 Apple Bento 和 Swiss Minimal 两种主题可免费发布。现有材料未提供代码仓库或许可证，尚无法确认其开源状态。

rss · dev.to WebDev · 12月29日 11:59

**「为什么值得试试」** 适合已有简历、又想增加网页展示入口的求职者：无需从零搭建作品集，还能保留原始 PDF 供招聘方下载。对于偏好非生成式处理流程的用户，其不依赖 LLM 的解析方式也值得关注，但解析效果仍需用实际简历验证。

**「试用建议」** 可前往 https://cv.yitoolbox.com/en ，先用去除敏感信息的简历测试解析与免费主题预览，确认内容准确并了解数据处理方式后再决定是否发布。

**标签**: `#简历工具`, `#作品集网站`, `#PDF解析`, `#无LLM`, `#开源状态未确认`

---

<a id="item-oss-projects-12"></a>
### [Modelling a building FM/PM firm in plain JS：物业经营测算](https://dev.to/dampoostudio/modelling-a-building-fmpm-firm-in-plain-js-management-fee-subcontract-margin-staff-utilisation-496d) ⭐️ 5.0/10

作者介绍了一个用原生 JavaScript 编写、无需第三方库的单文件 HTML 工具，用于模拟楼宇设施管理与物业管理企业的经营情况。模型分别核算管理费、分包业务和项目业务，纳入人员利用率、超负荷外包、欠费坏账、返工投诉损失，以及固定成本、贷款和回本周期，并提供四类经营预设与敏感性分析。当前提供的文章片段未附开源仓库、许可证或完整实现，暂不能确认其开源状态。

rss · dev.to WebDev · 12月29日 11:55

**「值得关注」** 它把分包业务的账单规模与实际利润分开，也区分欠费造成的坏账损失和资金占用成本，有助于避免只看营收判断经营健康度。对于需要评估报价、扩张面积或增配人员的团队，这种模型结构值得参考，但预设结果不应直接当作实际经营预测。

**「上手建议」** 先阅读原文的计算逻辑和情景表，确认能否获取完整工具及使用许可，再用自身的收费、人员产能和回款数据替换预设进行测算。

**标签**: `#JavaScript`, `#HTML`, `#物业管理`, `#设施管理`, `#财务建模`, `#经营测算`

---

## 商业创投

<a id="item-business-venture-1"></a>
### [极简硬件的需求验证难题](https://www.yanirnulman.com/humane) ⭐️ 6.0/10

围绕 Humane Pin 的社区讨论聚焦于极简设备的商业挑战：希望减少智能手机对注意力的占用，仍需说服用户接受功能更少的产品。部分评论者认为产品上市过早，并提到续航、发热和响应速度等问题；当前材料仅含评论摘录，缺少文章正文及可核验的经营数据。

hackernews · HN Free Deals &amp; Perks · 12月29日 01:13 · [社区讨论](https://news.ycombinator.com/item?id=51097400)

**「创业启示」** 这些讨论提示，销售极简设备需要验证用户是否愿意为减少干扰而接受功能取舍。评论中转引的文章观点还强调，硬件进入制造阶段后，部分假设会被锁定到下一版本，因此真实用户反馈应尽早进入产品决策。

**「可借鉴动作」** 量产前用可工作的原型开展真实场景测试，同时验证用户付费意愿、替代手机的具体任务，以及续航和响应速度是否达到用户可接受的水平。

**标签**: `#Humane`, `#智能硬件`, `#创业复盘`, `#产品定位`, `#需求验证`

---
{% endraw %}
