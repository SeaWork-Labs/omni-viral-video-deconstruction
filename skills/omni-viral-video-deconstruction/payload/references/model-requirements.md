# 模型视觉能力要求

> 何时读本文件：SKILL.md 工作流视觉预检被拦截，或需要确认当前模型是否支持视觉时。

## 为什么必须支持视觉

本 skill 的核心是「看图」：须读取封面与抽出的帧，依据画面判断脚本类型、段落结构、Hook、产品展示、情绪、CTA。纯文本模型无法读图，拆解报告没有意义。

## 预检守则

先 Read 第一张帧：

- **返回了画面描述** → 支持视觉，继续看帧、领取写作说明书。
- **返回 `does not support images` / `Content filtered` 或无画面描述** → 纯文本模型，**立即停止、不要领 prompt、不要写报告**，提示用户切换到支持视觉的模型。素材已提取，切换后从视觉分析接着走。

## 支持视觉的模型（示例）

**国内常见：** Kimi 视觉版、通义千问 Qwen-VL / Qwen2.5-VL / Qwen3-VL、智谱 GLM-4V / GLM-4.6V / GLM-4.5V、第三方视觉版、第三方混元 vision。

**国际常用：** Claude 4.x、OpenAI GPT-4o、Google Gemini 2.x。

## 不可用的纯文本模型（举例）

DeepSeek-V3 / DeepSeek-R1、GLM / Qwen / Kimi 纯文本版——无法读取图片，会卡在画面分析。
