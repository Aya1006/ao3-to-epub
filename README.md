# AO3 to EPUB

将从 Archive of Our Own 下载的 HTML 转成可离线阅读的 EPUB。支持 Codex Skill 和 Python 命令行两种用法。

有作者的 Work Skin 时，优先提取可用于电子书的样式。下载文件缺少皮肤时，根据每章的 HTML 结构尝试匹配内置模板。普通段落保留常规小说排版，中文首行缩进两字。

![同一份示例导出的普通正文、邮件窗口和聊天记录](examples/preview.png)

上图是用 [《海风邮局》虚构样本](examples/demo.html) 导出的 EPUB 在 EPUB.js 中的实际效果。邮件和聊天使用兼容模板。

## 在 Codex 中使用

1. 下载发行版附件 `ao3-to-epub.zip` 并解压。也可以下载整个仓库，从中取出 [skills/ao3-to-epub](skills/ao3-to-epub)。
2. 把含有 `SKILL.md` 的 `ao3-to-epub` 文件夹放到 `~/.codex/skills/`。如果设置过 `CODEX_HOME`，使用该目录下的 `skills/`。避免多套一层目录。
3. 重新打开 Codex 会话，附上从 AO3 的 Download 菜单下载的 HTML，并发送下面的请求。

> 请用 $ao3-to-epub 把这份 HTML 转成 EPUB，保留作品皮肤和作者注，告诉我哪些地方使用了兼容模板。

**更接近原网页的做法**　如果有特殊排版，请在显示作者样式的状态下，把同一部作品的章节网页另存为页面源码，连同下载版一起提供。下载版提供全书正文，网页源码补充皮肤。只有单章网页时，工具不会自动下载其余章节。

## 在本地试跑

需要 Python 3.10 或更高版本。以下命令从仓库根目录运行，使用 [uv](https://docs.astral.sh/uv/) 管理依赖。首次运行可能需要联网安装依赖，转换脚本本身不会连接 AO3。

```sh
uv run --with-requirements skills/ao3-to-epub/scripts/requirements.txt python skills/ao3-to-epub/scripts/ao3.py examples/demo.html --out demo.epub --report demo.json
```

在当前目录打开 `demo.epub`，应看到三章。报告 `demo.json` 的每章记录会显示普通正文、邮件和聊天三种处理结果。再次运行时请指定新的输出文件名，程序会保留已有文件。

### 转换自己的作品

建议把私人输入和输出放在仓库外。将下列路径换成自己的文件路径。仅有普通正文时，省略 `--page` 和 `--media` 即可。

```sh
uv run --with-requirements skills/ao3-to-epub/scripts/requirements.txt python skills/ao3-to-epub/scripts/ao3.py \
  "../work.html" --page "../chapter.html" --media "../images" \
  --out "../book.epub" --report "../book-report.json"
```

| 选项 | 用途 |
| --- | --- |
| 只给输入 HTML 和 `--report` | 先检查章数、皮肤匹配和外链图片，不生成书 |
| `--page` 或 `--css` | 用同一作品的网页源码，或提供单独的含 `#workskin` 规则的 CSS |
| `--media` | 指定单独的本地图片目录。文件名使用报告里的 `img0001` 等编号，或唯一的原图文件名 |
| `--skin none` | 跳过皮肤，以普通排版导出 |
| `--allow-missing` | 允许缺失的图片以文字占位，适合预览 |
| `--lang` | 可指定 `zh-Hans`、`zh-Hant`、`en`。工具生成的导航说明为中文 |

缺图时默认暂停导出。可以先运行检查，再把可使用的图片放入本地目录。脚本不自动下载插图，也不抓取受限作品。

## 样式与局限

- [皮肤目录与来源](skills/ao3-to-epub/references/skins.md) 收录 15 份 CSS，包括 8 份第三方样式和 7 份兼容样式。模板匹配是近似还原，不能保证重现作者自己修改过的排版。
- 外部样式表、CSS 背景图和网络字体不会自动打包。折叠内容、深色模式、复杂脚注和跨章链接需要在目标阅读器里检查。
- 使用下载版 HTML。任意网页、仅有网址或其他网站的导出文件不在此版本的适配范围内。
- 请仅处理有权使用的材料。报告可能含标题、原图 URL 等信息。提交问题时可附最小化的虚构示例，请勿公开真实作品全文、登录信息、私人网页存档或带访问令牌的链接。

## 自测

```sh
uv run --with-requirements skills/ao3-to-epub/scripts/requirements.txt python skills/ao3-to-epub/scripts/selftest.py
```

自测覆盖 15 组样式识别、普通段落和离线导出。可另用 [EPUBCheck](https://www.w3.org/publishing/epubcheck/) 校验生成的书。

## 致谢

感谢 [wovenstarlight](https://archiveofourown.org/users/wovenstarlight)、[ninineen](https://github.com/ninineen/ao3-adaptive-disco-elysium-workskin) 和 [tbvns](https://github.com/tbvns/wo3) 的公开作品皮肤。第三方文件保留各自的许可和署名条件，详见[来源与使用说明](skills/ao3-to-epub/references/skins.md)及 [WO3 许可全文](skills/ao3-to-epub/assets/skins/wo3-LICENSE.txt)。

这是独立制作的工具，与 AO3 及 OTW 没有隶属关系。
