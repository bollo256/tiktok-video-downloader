# TK Video Downloader（网页部署版）

这是一个浏览器使用的 TikTok 链接批量处理网站。无需在自己的电脑安装 Python；Python 只运行在云端服务上。

## 功能
- 粘贴 TikTok 链接，每行一个
- 单次最多 5 个链接
- 下载结果自动打包为 ZIP
- 失败链接会写入压缩包内的处理说明
- 仅允许 TikTok 域名链接

## 免费部署（GitHub + Render）
1. 在 GitHub 注册/登录，创建一个新仓库，例如 `tiktok-link-downloader`。
2. 将本项目中的全部文件上传到仓库根目录（`app.py`、`requirements.txt`、`render.yaml`、`.gitignore`、`README.md`）。
3. 登录 Render，选择 **New + → Blueprint**，连接刚才的 GitHub 仓库。
4. Render 读取 `render.yaml` 后，按提示创建服务并部署。
5. 部署成功后，Render 会提供一个 `https://....onrender.com` 网站地址，打开即可使用。

## 说明
- Render 免费服务可能休眠，首次打开会等待启动；免费额度、限制和可用性以 Render 当前政策为准。
- 视频下载依赖 yt-dlp 对 TikTok 当前页面结构的支持。TikTok 页面或访问策略变化时，可能需要更新依赖或暂时无法解析。
- 工具只能在平台实际提供可访问媒体文件时下载；不承诺所有视频均有无水印版本。
- 请仅下载本人拥有或已获授权的视频，并遵守平台条款及当地法律。
- 免费服务有运行时长、内存、请求时长和临时存储限制；不适合高并发或超大视频。
