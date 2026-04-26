# 视频情报台

一个面向个人使用的 B 站内容分析工具。

它会根据你的问题检索相关视频信息，并输出中文整理结果，适合做：

- 热点扫描
- 播放量榜单整理
- 选题方向研究
- 标题灵感分析
- 竞品内容观察

## 当前版本特点

- 全中文界面与输出
- 默认使用本地 Ollama 模型
- 轻量检索 + 单次生成，响应速度比原始多轮评估流程更快
- 前端基于 Streamlit，适合本地直接运行

## 运行方式

```bash
# 安装依赖
pip install -r requirements.txt

# 安装并准备本地模型
ollama pull gemma3:4b

# 配置环境变量
复制 .env.bak 为 .env

# 在 .env 中填写：
# LLM_PROVIDER='ollama'
# OPENAI_BASE_URL='http://127.0.0.1:11434'
# model='gemma3:4b'

# 启动后端
python app/server.py

# 启动前端
streamlit run app/client.py
```

## Windows 本地启动

项目根目录已提供：

- `Start-BiliAgent.ps1`

它会自动启动后端和前端，并打开本地页面。

## 默认地址

- 前端：`http://localhost:8501`
- 后端文档：`http://localhost:8000/docs`

## 目录说明

- `app/`：前端与服务入口
- `bili_server/`：检索与生成逻辑
- `bilibili_tools/`：B 站数据抓取与整理
- `.streamlit/`：本地界面配置

## 说明

这是一个面向个人使用的本地分析工具版本。
