<div align="center">
  <img src="assets/logo_with_txt.png" width="500" alt="FreePDF">
</div>

<div align="center">
  <img src="https://img.shields.io/badge/版本-6.0.4-blue" alt="版本">
  <a href="LICENSE"><img src="https://img.shields.io/badge/许可证-AGPL3.0-green" alt="许可证"></a>
  <h4>
    <a href="README.md">🇨🇳 中文</a>
    <span> | </span>
    <a href="README_EN.md">🇬🇧 English</a>
  </h4>
</div>

## ⭐️ 简介

一个免费的PDF文献阅读器，支持将各语言的PDF文献转成中文，并支持接入大模型基于文献内容进行问答。


## 🏗️ 效果演示

[![FreePDF：颠覆科研人的文献阅读方式](https://i0.hdslb.com/bfs/new_dyn/ee3f2cef036de77d80fe4518ef350f32472442675.jpg@428w_322h_1c.avif)](https://www.bilibili.com/video/BV11EgkziEFg)


## 📦 使用方式

安装包统一从 [GitHub Release](https://github.com/zstar1003/FreePDF/releases/latest) 下载。请根据操作系统和预览方式选择下方版本。

### 选择哪个版本？

| 安装包 | 预览方式 | 适用情况 |
| --- | --- | --- |
| [Windows 标准版](https://github.com/zstar1003/FreePDF/releases/download/v6.0.4/FreePDF_v6.0.4.exe) | PDF.js，默认版本 | 通常选择此版本，保留 PDF.js 的阅读工具 |
| [Windows 原生预览特别版](https://github.com/zstar1003/FreePDF/releases/download/v6.0.4/FreePDF_v6.0.4_Windows_Native.exe) | 内置 Qt PDF，不包含 WebEngine | 遇到 Qt6WebEngineCore.dll 缺失、浏览器渲染失败或空白预览时，可直接安装此版本 |
| [macOS ARM64 标准版](https://github.com/zstar1003/FreePDF/releases/download/v6.0.4/FreePDF_v6.0.4_macOS.dmg) | PDF.js | Apple Silicon Mac；使用 Developer ID 签名并通过 Apple 公证 |

两个 Windows 安装包均提供翻译、问答、导出和日志功能。原生版会安装为 **FreePDF Native**，可与标准版共存；它的阅读工具以翻页、缩放和适宽为主。标准版预览异常时也会尝试自动切换至原生阅读器。原生版源码位于 [`codex/windows-native-v6.0.4`](https://github.com/zstar1003/FreePDF/tree/codex/windows-native-v6.0.4) 分支；主分支默认 PDF.js。“关于软件”显示当前安装包类型。GitHub Release 提供这三个安装包及 SHA256 校验文件。

### 实时进度与部分译文

Bing、Google、硅基流动、Ollama 和自定义翻译引擎遇到限流、连接中断或临时超时时，FreePDF 会错开请求，每个段落最多自动重试 4 次。点击左下角可查看原因、倒计时和重试次数。等待时可以随时点击“停止并保留”。如果请求持续卡住，FreePDF 会尝试从上次保存的页面继续，整份文档最多自动恢复 2 次。

点击左下角状态文字、翻译进度条或百分比，可打开小型进度详情窗口，查看当前步骤、当前页、已保存页数、段落处理情况和等待时间。进度只按实际保存的页面增长。 详情窗口采用更紧凑的宽度，长文件名和错误信息会自动换行。翻译失败时，在“引擎配置”中点击“测试连接”，确认可用后点击“继续翻译”。重试时始终使用所选引擎。

翻译每完成一页，就保存并更新右侧预览。翻译服务长时间没有返回结果、出错或点击“停止并保留”后，已经完成的页面仍可阅读和导出。`文件名-partial-mono.pdf` 保持原文页数和顺序，未完成的页面暂时保留原文；旁边的 `文件名-partial.freepdf.json` 保存断点信息。点击进度窗口的“继续翻译”，或重新导入同一 PDF，即可在原文件和翻译配置未改变时继续。不要删除断点文件，直到翻译完成。

完成后生成 `文件名-mono.pdf`，并清理对应的部分译文和断点；启用左右对照保存时还会生成 `文件名-dual.pdf`。工具栏“导出 PDF”也可导出左右对照或仅译文版本。“关于软件”底部的“导出日志”可保存脱敏 ZIP，供开发者分析。


## 🔧 源码启动

配置环境：

```bash
uv sync
```

启动应用：

```bash
python main.py
```


## 📥 配置说明

### 配置文件结构与参数说明

配置文件（pdf2zh_config.json）示例：

```json
{
  "models": {
    "doclayout_path": "./models/doclayout_yolo_docstructbench_imgsz1024.onnx"
  },
  "fonts": {
    "zh": "./fonts/SourceHanSerifCN-Regular.ttf",
    "ja": "./fonts/SourceHanSerifJP-Regular.ttf",
    "ko": "./fonts/SourceHanSerifKR-Regular.ttf",
    "zh-TW": "./fonts/SourceHanSerifTW-Regular.ttf",
    "default": "./fonts/GoNotoKurrent-Regular.ttf"
  },
  "translation": {
    "service": "bing", // 翻译引擎，可选：bing、google、silicon、ollama、自定义
    "lang_in": "en",   // 源语言，可选：en、zh、ja、ko、zh-TW
    "lang_out": "zh",  // 目标语言，同上
    "envs": {
      // bing/google无需配置
      // silicon示例：
      //   "SILICON_API_KEY": "你的API Key",
      //   "SILICON_MODEL": "Qwen/Qwen2.5-7B-Instruct"
      // ollama示例：
      //   "OLLAMA_HOST": "http://127.0.0.1:11434",
      //   "OLLAMA_MODEL": "deepseek-r1:1.5b"
      // 自定义示例：
      //   "OPENAI_BASE_URL": "https://open.bigmodel.cn/api/paas/v4/",
      //   "OPENAI_API_KEY": "你的智谱 API Key",
      //   "OPENAI_MODEL": "glm-4.7-flash"
    }
  },
  "qa_engine": {
    "service": "关闭", // 问答引擎，可选：关闭、silicon、ollama、自定义
    "envs": {
      // 自定义问答使用 CUSTOM_HOST、CUSTOM_KEY 和 CUSTOM_MODEL
    }
  },
  "qa_settings": {
    "pages": "", // 限定问答分析的PDF页面范围，格式如"1-5,8,10-15"，留空为全部页面
    "system_prompt": "你是一个专业的PDF文档分析助手。用户上传了一个PDF文档，你需要基于文档内容回答用户的问题。\n\nPDF文档内容如下：\n{pdf_content}\n\n请注意：\n1. 请仅基于上述PDF文档内容回答问题\n2. 如果问题与文档内容无关，请明确说明\n3. 回答要准确、详细，并引用相关页面信息\n4. 使用中文回答\n"
  },
  "translation_enabled": true, // 是否启用翻译
  "NOTO_FONT_PATH": "./fonts/SourceHanSerifCN-Regular.ttf", // 全局字体路径（
  "pages": "" // 全局页面范围
}
```

#### 字段说明
- `models.doclayout_path`：DocLayout-YOLO ONNX模型路径。
- `fonts`：各语言PDF渲染字体路径。
- `translation.service`：翻译引擎，支持bing、google、silicon、ollama、自定义。
- `translation.lang_in`/`lang_out`：源/目标语言，支持en（英文）、zh（中文）、ja（日语）、ko（韩语）、zh-TW（繁体中文）。
- `translation.envs` 保存翻译引擎参数。自定义翻译使用 `OPENAI_BASE_URL`、`OPENAI_API_KEY` 和 `OPENAI_MODEL`。
- `qa_engine.service`：问答引擎，支持关闭、silicon、ollama、自定义。
- `qa_engine.envs` 保存问答引擎参数。自定义问答的字段见[配置说明](docs/custom-qa.md)。
- `qa_settings.pages`：问答时分析的PDF页面范围，格式如"1-5,8,10-15"。
- `qa_settings.system_prompt`：问答系统提示词，{pdf_content}占位符表示具体的文档内容。
- `translation_enabled`：是否启用翻译（true/false）。
- `NOTO_FONT_PATH`：全局字体路径。
- `pages`：全局页面范围。

#### 典型配置示例

**硅基流动翻译和问答**

```json
{
  "service": "silicon",
  "envs": {
    "SILICON_API_KEY": "你的 API Key",
    "SILICON_MODEL": "Qwen/Qwen2.5-7B-Instruct"
  }
}
```

**Ollama 本地模型**

```json
{
  "service": "ollama",
  "envs": {
    "OLLAMA_HOST": "http://127.0.0.1:11434",
    "OLLAMA_MODEL": "deepseek-r1:1.5b"
  }
}
```

**自定义翻译，以智谱为例**

```json
{
  "service": "自定义",
  "envs": {
    "OPENAI_BASE_URL": "https://open.bigmodel.cn/api/paas/v4/",
    "OPENAI_API_KEY": "你的智谱 API Key",
    "OPENAI_MODEL": "glm-4.7-flash"
  }
}
```

**自定义问答**

```json
{
  "service": "自定义",
  "envs": {
    "CUSTOM_HOST": "https://example.com/v1",
    "CUSTOM_KEY": "你的 API Key",
    "CUSTOM_MODEL": "模型名"
  }
}
```

> 配置文件建议用记事本/VSCode等编辑，注意JSON格式不能有注释，所有注释仅供参考。

可选翻译引擎：

- 必应翻译(默认)  
  
  选择 Bing 即可使用，无需密钥。当前源码中，每个任务逐段请求 Bing，相邻两段的翻译请求至少间隔 1 秒，缓存命中时无需等待。Bing 和 Google 的“测试连接”会按所选语言试译固定短句，不读取 PDF。若 Bing 返回 HTTP 403，稍后试译成功再继续。

- 谷歌翻译  
  
  选择 Google 即可使用，无需密钥。

- 硅基翻译  
  
  在“引擎配置”左侧选择“硅基流动”（配置值为 `silicon`），按[快速入门](https://docs.siliconflow.cn/docs/userguide/quickstart)创建并填写自己的[硅基流动](https://cloud.siliconflow.cn/i/bjDoFhPf) API Key。首次选择时，翻译模型预填为 `tencent/Hunyuan-MT-7B`。该翻译专用模型目前的[输入和输出均免费](https://www.siliconflow.cn/pricing)，仍受[账户认证和速率限制](https://docs.siliconflow.cn/docs/userguide/faqs/rate-limit-and-upgradation)。

- Ollama翻译  

  选择 Ollama，配置本地 Ollama 服务地址和已下载的模型。

- 自定义翻译

  选择“自定义”可使用兼容 OpenAI 的接口。例如使用[智谱 GLM-4.7-Flash](https://docs.bigmodel.cn/cn/guide/models/free/glm-4.7-flash) 时，[Base URL](https://docs.bigmodel.cn/cn/guide/develop/openai/introduction) 填 `https://open.bigmodel.cn/api/paas/v4/`，模型填 `glm-4.7-flash`，密钥填自己的智谱 API Key。

支持五种语言互相翻译：中文、英文、日文、韩文、繁体中文。

问答引擎支持硅基流动(在线)、ollama(本地)和其它符合`OpenAi API`的自定义方式。

## ❓ 常见问题

1. 支持图片型PDF吗，比如扫描件？    
  **回答：** 不支持，本质上是借助`pdf2zh`检测文本块内容，再进行翻译替换，图片型无法直接替换，会导致内容重合叠加。

2. 使用大模型翻译时，有些内容没有翻译？  
  **回答：** 低参数量的大模型本身的指令遵循能力很差，让它翻译，它可能不会完全听话，就会造成此现象。因此，本地用大模型翻译，必须保证大模型本身具备一定参数规模，建议7B以上。

3. 表格中的内容没有翻译？  
  **回答：** pdf2zh暂不支持表格内容翻译，如需翻译表格，可查看本仓库的`dev`分支，采用`pdf2zh_next`进行翻译，但由于速度较慢，未合并进主分支。

4. win版报错：无法打开要写入的文件 `C:\Program Files\FreePDF\internal\ucrtbase.dll`
  **回答：** 这是文件写入失败的提示，不能仅凭文件名判断是杀毒拦截、权限不足或运行库损坏。请保持安全防护开启，先按以下步骤排查：

   - 保存工作并退出 FreePDF；确认任务管理器中没有残留的 FreePDF 或其子进程，再重试安装。仍无法写入时，可重启 Windows 后重试，避免旧进程占用文件。
   - 确认安装包来自[本项目 Releases](https://github.com/zstar1003/FreePDF/releases)，并记录完整错误路径、发生阶段（安装、升级或启动）、Windows 版本和 FreePDF 版本。
   - 查看 Windows 安全中心的[保护历史记录](https://support.microsoft.com/en-us/windows/security/windows-security/protection-history-in-the-windows-security-app)或所用安全软件的日志。若有拦截，保留检测名称和文件路径，交由维护者或设备管理员核查；不要关闭防护、添加排除项或直接放行未知文件。
   - 当前安装器默认写入 Program Files，并已声明需要管理员权限，由 Windows 的 UAC 提示授权。这不意味着日常运行 FreePDF 也需要管理员权限。若安装授权被拒绝或设备受组织策略管理，请联系设备管理员，不要修改目录权限或绕过安全策略。
   - 若问题持续，请提交脱敏后的错误截图和上述环境信息。安装阶段失败时，应用日志可能尚未生成。不要从第三方 DLL 网站下载或手动覆盖系统的 `ucrtbase.dll`；Windows 10 及更新版本的 UCRT 属于系统组件，参见 [Microsoft UCRT 部署说明](https://learn.microsoft.com/en-us/cpp/windows/universal-crt-deployment?view=msvc-170)。写入失败与缺少运行库是不同问题，应先确认原因。

如有其它问题，欢迎提交 issue 或 直接联系我的微信 zstar1003 反馈问题。

## 🛠️ 如何贡献

1. Fork本GitHub仓库
2. 将fork克隆到本地：  
`git clone git@github.com:<你的用户名>/FreePDF.git`
3. 创建本地分支：  
`git checkout -b my-branch`
4. 提交信息需包含充分说明：  
`git commit -m '提交信息需包含充分说明'`
5. 推送更改到GitHub（含必要提交信息）：  
`git push origin my-branch`
6. 提交PR等待审核

## 🚀 鸣谢

本项目基于以下开源项目开发：

- [PDFMathTranslate](https://github.com/Byaidu/PDFMathTranslate)

- [DocLayout-YOLO](https://github.com/opendatalab/DocLayout-YOLO)

- [PyQt6](https://www.riverbankcomputing.com/software/pyqt)

- [pdf.js](https://github.com/mozilla/pdf.js)
