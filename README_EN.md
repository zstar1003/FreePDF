<div align="center">

<img src="assets/logo_with_txt.png" width="500" alt="FreePDF">

</div>

<div align="center">

<img src="https://img.shields.io/badge/版-6.0.4-blue" alt="版">

<a href="LICENSE"><img src="https://img.shields.io/badge/许可证-AGPL3.0-green" alt="许可证"></a>

<h4>

<a href="README.md">🇨🇳 中文</a>

<span> | </span>

<a href="README_EN.md">🇬🇧 English</a>

</h4>

</div>

## ⭐️ Introduction

A free PDF document reader that supports converting PDF documents in various languages ​​to Chinese and supports integration with large-scale models for question answering based on document content.

## 🏗️ Demo

[![FreePDF: Revolutionizing the Way Researchers Read Literature](https://i0.hdslb.com/bfs/new_dyn/ee3f2cef036de77d80fe4518ef350f32472442675.jpg@428w_322h_1c.avif)](https://www.bilibili.com/video/BV11EgkziEFg)

## 📦 How to Use

Download all installers from [GitHub Release](https://github.com/zstar1003/FreePDF/releases/latest). Choose a package below for your operating system and preferred PDF reader.

### Choose an installer

| Package | Reader | When to choose it |
| --- | --- | --- |
| [Windows standard](https://github.com/zstar1003/FreePDF/releases/download/v6.0.4/FreePDF_v6.0.4.exe) | PDF.js (default) | Recommended for regular use and the PDF.js reading tools |
| [Windows native preview edition](https://github.com/zstar1003/FreePDF/releases/download/v6.0.4/FreePDF_v6.0.4_Windows_Native.exe) | Qt PDF, without WebEngine | Choose it if WebEngine DLL errors or blank previews occur |
| [macOS ARM64 standard](https://github.com/zstar1003/FreePDF/releases/download/v6.0.4/FreePDF_v6.0.4_macOS.dmg) | PDF.js | Apple Silicon; Developer ID signed and Apple notarized |

Both Windows packages include translation, Q&A, export and diagnostic logs. The native edition installs as **FreePDF Native** alongside the standard edition and provides page navigation, zoom and fit-to-width controls. The standard edition also attempts native recovery when PDF.js fails. The native source is in the [`codex/windows-native-v6.0.4`](https://github.com/zstar1003/FreePDF/tree/codex/windows-native-v6.0.4) branch; main defaults to PDF.js. About identifies the installed edition. GitHub Release includes all three packages and SHA256 checksums.

### Live progress and partial translations

FreePDF staggers requests when Bing, Google, SiliconFlow, Ollama or a custom translation service times out, loses its connection or limits requests. It retries up to four times per paragraph. Click the progress indicator at the bottom left to see the reason, countdown and retry count. You can stop and keep saved pages at any time. If a request hangs, FreePDF can restart from the last checkpoint up to twice per document.

Click the bottom-left status, progress bar or percentage to open live details: actual stage, current page, saved pages, paragraph processing and waiting time. Progress advances only after pages are saved. The compact details window wraps long filenames and errors. After a failure, open Engine configuration and select Test connection. Once it succeeds, select Continue translation. Retries always use the selected engine.

Each completed page is saved and displayed immediately. A timeout, error or “Stop and keep” preserves completed work for reading and export. `name-partial-mono.pdf` preserves the original page count and order; pending pages retain their original contents. `name-partial.freepdf.json` stores the checkpoint. Use “Continue translation” in the progress window or reimport the same PDF to resume when the source and translation settings match. Keep both checkpoint files until completion.

Successful completion creates `name-mono.pdf` and removes the partial PDF/checkpoint. Optional side-by-side saving creates `name-dual.pdf`. The toolbar export action supports side-by-side or translation-only output; About provides a redacted diagnostic ZIP export.


## 🔧 Source Code Startup

Configuration Environment:

```bash
uv sync

```
Start the Application:

```bash
python main.py

```
## 📥 Configuration Instructions

### Configuration File Structure and Parameter Description

Configuration File (pdf2zh_config.json) Example:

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

"service": "bing", // Translation engine, options: bing, google, silicon, ollama, 自定义

"lang_in": "en", // Source language, options: en, zh, ja, ko, zh-TW

"lang_out": "zh", // Target language, same as above

"envs": {

// bing/google no configuration required

// silicon example:

// "SILICON_API_KEY": "Your API Key",

// "SILICON_MODEL": "Qwen/Qwen2.5-7B-Instruct"

// ollama example:

// "OLLAMA_HOST": "http://127.0.0.1:11434",

// "OLLAMA_MODEL": "deepseek-r1:1.5b"

// Custom example:

// "OPENAI_BASE_URL": "https://open.bigmodel.cn/api/paas/v4/",

// "OPENAI_API_KEY": "Your Zhipu API key",

// "OPENAI_MODEL": "glm-4.7-flash"

}
},

"qa_engine": {

"service": "关闭", // Q&A options: 关闭, silicon, ollama, 自定义

"envs": {

// Custom Q&A uses CUSTOM_HOST, CUSTOM_KEY and CUSTOM_MODEL

}
},

"qa_settings": {

"pages": "", // Limit the range of PDF pages for question answering analysis, format such as "1-5,8,10-15", leave blank for all pages

"system_prompt": "You are a professional PDF document analysis assistant. A user has uploaded a PDF document, and you need to answer the user's questions based on the document content.\n\nThe PDF document content is as follows:\n{pdf_content}\n\nPlease note:\n1. Please answer the questions only based on the above PDF document content\n2. If the question is unrelated to the document content, please clearly state this\n3. Answers should be accurate, detailed, and cite relevant page information\n4. Answer in Chinese\n"

},

"translation_enabled": true, // Whether to enable translation

"NOTO_FONT_PATH": "./fonts/SourceHanSerifCN-Regular.ttf", // Global font path (

"pages": "" // Global page range

}
```

#### Field Description

- `models.doclayout_path`: DocLayout-YOLO ONNX model path.

- `fonts`: Font path for PDF rendering in various languages.

- `translation.service`: Translation engine, supports Bing, Google, Silicon, Ollama, and custom.

- `translation.lang_in`/`lang_out`: Source/target language, supporting en (English), zh (Chinese), ja (Japanese), ko (Korean), and zh-TW (Traditional Chinese).

- `translation.envs` holds translation settings. Custom translation uses `OPENAI_BASE_URL`, `OPENAI_API_KEY` and `OPENAI_MODEL`.

- `qa_engine.service`: Question answering engine, supporting off, silicon, ollama, and custom.

- `qa_engine.envs` holds the [Q&A engine settings](docs/custom-qa.md).

- `qa_settings.pages`: The range of PDF pages analyzed during question answering, formatted as "1-5,8,10-15".

- `qa_settings.system_prompt`: Question answering system prompts; the `{pdf_content}` placeholder represents the specific document content.

- `translation_enabled`: Whether translation is enabled (true/false).

- `NOTO_FONT_PATH`: Global font path.

- `pages`: Global page scope.

#### Typical Configuration Example

**SiliconFlow translation and Q&A**

```json
{
  "service": "silicon",
  "envs": {
    "SILICON_API_KEY": "Your API key",
    "SILICON_MODEL": "Qwen/Qwen2.5-7B-Instruct"
  }
}
```

**Local Ollama model**

```json
{
  "service": "ollama",
  "envs": {
    "OLLAMA_HOST": "http://127.0.0.1:11434",
    "OLLAMA_MODEL": "deepseek-r1:1.5b"
  }
}
```

**Custom translation with Zhipu**

```json
{
  "service": "自定义",
  "envs": {
    "OPENAI_BASE_URL": "https://open.bigmodel.cn/api/paas/v4/",
    "OPENAI_API_KEY": "Your Zhipu API key",
    "OPENAI_MODEL": "glm-4.7-flash"
  }
}
```

**Custom Q&A**

```json
{
  "service": "自定义",
  "envs": {
    "CUSTOM_HOST": "https://example.com/v1",
    "CUSTOM_KEY": "Your API key",
    "CUSTOM_MODEL": "Model name"
  }
}
```

> It is recommended to edit the configuration file with Notepad/VSCode, etc. Note that JSON format should not have comments; all comments are for reference only.


Optional Translation Engines:

- Bing Translation (Default)

Select Bing to translate without an API key. In the current source build, each job starts Bing requests one paragraph at a time, at least one second apart. Cached paragraphs skip the wait. For Bing and Google, Test connection translates a built-in sample in the selected language pair without reading the PDF. If Bing returns HTTP 403, try again later and resume after a successful test.

- Google Translate

Selecting Google as the translation engine requires no additional parameters.

- Silicon-based Translation

In Engine configuration, select SiliconFlow (硅基流动, config value `silicon`) and enter your own [SiliconFlow](https://cloud.siliconflow.cn/i/bjDoFhPf) [API key](https://docs.siliconflow.cn/docs/userguide/quickstart). For a new translation setup, FreePDF fills in `tencent/Hunyuan-MT-7B`. SiliconFlow currently lists [free input and output](https://www.siliconflow.cn/pricing) for this translation model. [Account verification and rate limits](https://docs.siliconflow.cn/docs/userguide/faqs/rate-limit-and-upgradation) apply.

- Ollama Translation

Choose Ollama as the translation engine. First, deploy a local chat model using Ollama and configure the Ollama address and specific chat model.

- Custom Translation

Select Custom (`自定义`) for OpenAI-compatible services. For [Zhipu GLM-4.7-Flash](https://docs.bigmodel.cn/cn/guide/models/free/glm-4.7-flash), enter `https://open.bigmodel.cn/api/paas/v4/` as the [base URL](https://docs.bigmodel.cn/cn/guide/develop/openai/introduction), `glm-4.7-flash` as the model, and your own Zhipu API key.

Supports mutual translation between five languages: Chinese, English, Japanese, Korean, and Traditional Chinese.

The question-answering engine supports Silicon-based streaming (online), Ollama (local), and other custom methods compliant with the `OpenAi API`.

## ❓ Frequently Asked Questions

1. Does it support image-based PDFs, such as scanned documents?

**Answer:** No. Essentially, it uses `pdf2zh` to detect text block content and then translates and replaces it. Image-based PDFs cannot be directly replaced, which would result in overlapping content.

2. When using a large model for translation, some content is not translated?

**Answer:** Large models with low parameter counts often have poor instruction compliance, making them unresponsive to translation and causing this issue. Therefore, when translating large models locally, it's crucial to ensure they have a sufficient parameter size, ideally 7 bytes or more.

3. Why are the contents of the table not translated?

**Answer:** pdf2zh currently does not support translating table content. To translate tables, please check the `dev` branch of this repository and use `pdf2zh_next`. However, due to its slow speed, it hasn't been merged into the main branch.

4. Windows reports “Error opening file for writing” for `C:\Program Files\FreePDF\internal\ucrtbase.dll`.

**Answer:** This is a file-write failure. The filename alone does not establish antivirus interference, insufficient permissions, or runtime corruption. Keep security protection enabled and diagnose first:

   - Save your work and exit FreePDF. Check Task Manager for remaining FreePDF processes or its child processes before retrying installation. If writing still fails, restart Windows and retry to rule out files held open by an old process.
   - Verify that the installer came from [this project's Releases](https://github.com/zstar1003/FreePDF/releases). Record the full error path, whether it occurred during installation, upgrade, or launch, and the Windows and FreePDF versions.
   - Check Windows Security's [Protection history](https://support.microsoft.com/en-us/windows/security/windows-security/protection-history-in-the-windows-security-app) or your security product's logs. If something was blocked, retain the detection name and file path for the maintainer or device administrator to investigate. Do not disable protection, add exclusions, or allow an unknown file.
   - The current installer targets Program Files and already requests administrator privileges through Windows UAC. This does not mean that everyday use of FreePDF requires running as administrator. If installation approval is denied or the device is managed by an organization, contact its administrator rather than changing folder permissions or bypassing security policy.
   - If the problem persists, submit a redacted error screenshot and the environment details above. Application logs may not exist yet if installation failed. Do not download `ucrtbase.dll` from third-party DLL sites or manually overwrite the system copy. UCRT is an operating-system component on Windows 10 and later; see [Microsoft's UCRT deployment guidance](https://learn.microsoft.com/en-us/cpp/windows/universal-crt-deployment?view=msvc-170). A write failure is not the same as a missing runtime; establish the cause first.

For other questions, please submit an issue or contact me directly via WeChat (zstar1003) to report problems.

## 🛠️ How to Contribute

1. Fork this GitHub repository

2. Clone the fork to your local machine:

`git clone git@github.com:<your username>/FreePDF.git`

3. Create your local machine