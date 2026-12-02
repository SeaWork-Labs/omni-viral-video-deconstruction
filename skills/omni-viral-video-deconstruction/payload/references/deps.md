# 依赖与安装说明

素材提取阶段不调用远端模型 API、不需要 LLM Key，抽帧在本地完成。写作说明书与报告回传需要访问 Skill Gateway。

## 必需依赖

### ffmpeg + ffprobe

用于元数据探测、抽帧、音频提取。缺失则脚本退出码 8。

- macOS：`brew install ffmpeg`
- Ubuntu/Debian：`sudo apt install ffmpeg`
- Windows：从 https://ffmpeg.org/download.html 下载并加入 PATH

校验：`ffmpeg -version` 与 `ffprobe -version` 均有输出即可。

### 一键自动安装（`--install-ffmpeg`）

探测不到时可加 `--install-ffmpeg`：macOS brew、Linux `sudo -n apt-get install -y ffmpeg`、Windows `winget install -e --id Gyan.FFmpeg`。仅在显式带该参数时安装。

## 可选依赖（台词转写，选装）

未安装不报错，降级为仅画面分析。任选其一：

1. **whisper-cpp**（推荐）：macOS `brew install whisper-cpp`
2. **mlx-whisper**（Apple Silicon）：`pip install -i https://pypi.tuna.tsinghua.edu.cn/simple mlx-whisper`
3. **openai-whisper**：`pip install -i https://pypi.tuna.tsinghua.edu.cn/simple openai-whisper`

用户主动要台词分析时再带 `--install-whisper`。pip 走清华镜像，失败回退阿里。

## 环境变量

- `WHISPER_CPP_MODEL`：whisper-cpp 模型绝对路径（可选）。
- `WHISPER_LANG`：转写语言，中文视频建议 `zh`。
- `QN_SKILL_GATEWAY_URL`：网关 origin，默认 `http://159.75.168.183`。
- `QN_API_KEY`：**必需**，用户账号 API Key（`sk-` 开头）。到 [全能自媒体账号中心](http://159.75.168.183/webapps/quanneng-auth/index.html) 复制。每次开单扣 5 点。

## 隐私

抽帧阶段：视频、画面帧、音频不出本机。向网关领取说明书时只发送时长/分辨率/转写文本/帧时间戳等摘要，不含路径。报告回传只发送 Markdown 正文。
