# 离线皮肤目录

输入中的原版样式优先。脚本根据每章 CSS 类的组合选择样式，见 [机器可读识别表](../assets/catalog.json)。名称对应 assets/skins 下的 CSS 文件。特殊模块可以共存，避免将整库 CSS 一次性加载。自动识别结果是候选，需核对上下文。

## 公开项目的原始 CSS

- [@wovenstarlight](https://archiveofourown.org/users/wovenstarlight) 的 [Work Skins](https://github.com/wovenstarlight/workskins/tree/79c09d695cbb6bbe9effee659b909416f54a03f5/css) 含 discord、discord_v2、orv_system、sranks_system、homestuck_ex、sranks_hs。依据[作者说明](https://github.com/wovenstarlight/workskins/blob/79c09d695cbb6bbe9effee659b909416f54a03f5/README.md)保留作者署名和 AO3 链接，修改和扩充后也要保留。Discord 两版标记接近，默认 v2，旧版可手选。外链装饰图标不会自动嵌入。系统窗口与角色色彩类可能需手选。
- [ninineen 的 Disco Elysium 皮肤](https://github.com/ninineen/ao3-adaptive-disco-elysium-workskin/tree/e34a592ca42cd282d51617ad024f3a0fa398f022)，deworkskin，CC0 1.0。辨认 de-convo、de-speaker 和 de-skill。
- [tbvns 的 WO3](https://github.com/tbvns/wo3/blob/19d27d3d2697c21dc941cc96a986e2dc1fc08dec/src/WO3/skin.css)，wo3，含消息框、搜索结果、推文、按钮等。MIT，见 [许可全文](../assets/skins/wo3-LICENSE.txt)，复制或修改时保留许可。

上述 8 个文件随包原样提供。实际导出会筛除外部依赖与部分不兼容规则。第三方资源沿用各自作者的许可，切勿将所有文件标为同一许可。

## 另外编写的 EPUB 兼容样式

这些是本地重写的近似排版，不含下列参考页面的原始样式表或任何用户作品。平台相同也可能使用完全不同的标记。

| 名称 | 识别线索 | 参考 |
|---|---|---|
| email | windowe、textfield、ebody | 邮件窗口与附件 |
| reddit | rd-wrap、rd-card、rd-crow | [Fanfic Templates](https://fanfictemplates.com/tools/social-media/reddit-thread) |
| whatsapp | wa-chat、wa-row、wa-bubble | 头像、日期、左右气泡 |
| twitter | twt、twt-content、twt-handle | [starskin](https://archiveofourown.org/works/26754208/chapters/65268931) 与 [Anlanther](https://github.com/Anlanther/ao3-twitter-generator) |
| texting | texting-container 与 left 或 right | [legowerewolf](https://github.com/legowerewolf/AO3-themes/tree/master/src/components) |
| news | article-box、article-menu | [electricalice](https://github.com/electricalice/Ao3-News-workskin) |
| basic | indent、book、flashback、dropcap 等 | [AO3 Basic Formatting](https://archiveofourown.org/skins/229) 及 [相关改编](https://github.com/BrandonVout/ao3-skins) |

wa 和 rd 类名末尾的六位十六进制后缀会增加无后缀别名，原类名保留。basic 的剧透文字默认可见。不要单凭 message、header、left 等常用词推断模板。

## 手动调整

- 用 `--skin discord` 指定旧版，用 `--skin none` 忽略作者皮肤和模板。可重复指定多个皮肤，手动选择会覆盖全书自动选择。只在已核对所有章节时使用。
- 必须按章改时在工作副本中修改分类结果或对应章节 CSS，避免通用类名污染其他章节。检查报告中的 unmatched_classes，此字段只是粗略提示。
- 扩充时先验证来源、许可、实际 CSS 文件与示例 HTML，区分 Site Skin 与 Work Skin。无法确认能否分发时只记链接，按公开结构另写兼容样式。新增 CSS 后在 catalog.json 添加类名组合，外层为任选一项，内层需全部出现。给 scripts/skins.py 的来源分类、署名处理和自测同步更新。不要打包真实文章、网页存档或登入信息。

更新皮肤库后用相同 Python 环境运行 `python scripts/selftest.py`，核对模板识别与离线导出。
