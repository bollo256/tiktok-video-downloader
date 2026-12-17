import os
import re
import shutil
import tempfile
import zipfile
from pathlib import Path
from urllib.parse import urlparse

from flask import Flask, request, send_file, render_template_string, jsonify
import yt_dlp

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024

HTML = r"""
<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>TK Video Downloader</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f5f7fb;color:#172033;font-family:Arial,"Microsoft YaHei",sans-serif}
main{max-width:760px;margin:6vh auto;padding:20px}.card{background:white;border:1px solid #e6eaf1;border-radius:20px;padding:28px;box-shadow:0 12px 40px #1720330c}
h1{margin:0 0 8px;font-size:30px}.sub{color:#687386;margin:0 0 25px}
label{font-weight:600;display:block;margin:18px 0 9px}
textarea{width:100%;min-height:170px;padding:15px;border:1px solid #d8deea;border-radius:12px;font-size:14px;resize:vertical;outline:none}
textarea:focus{border-color:#4263eb}button{width:100%;border:0;border-radius:12px;padding:15px;background:#2457e6;color:white;font-size:16px;font-weight:700;cursor:pointer;margin-top:16px}
button:disabled{opacity:.55;cursor:wait}.hint{font-size:12px;color:#778196;line-height:1.7;margin-top:12px}
#status{white-space:pre-wrap;margin-top:18px;padding:13px;border-radius:10px;background:#f3f5fa;display:none;font-size:14px;line-height:1.6}
.pill{display:inline-block;background:#edf2ff;color:#3155c8;padding:5px 9px;border-radius:20px;font-size:12px;margin:0 5px 14px 0}
footer{text-align:center;color:#8992a3;font-size:12px;margin:18px}
</style></head>
<body><main><section class="card">
<span class="pill">网页工具</span><span class="pill">支持批量链接</span>
<h1>TK Video Downloader</h1>
<p class="sub">粘贴视频链接，解析并打包下载。</p>
<form id="form">
<label for="urls">TikTok 视频链接（每行一个，最多 5 个）</label>
<textarea id="urls" name="urls" placeholder="https://www.tiktok.com/@用户名/video/视频ID&#10;https://www.tiktok.com/@用户名/video/视频ID" required></textarea>
<button id="submit" type="submit">解析并下载</button>
</form>
<div id="status"></div>
<p class="hint">请仅处理你本人拥有或已获授权的视频。是否能获取无水印文件取决于平台实际提供的媒体版本；本工具不会保证所有视频都存在无水印源文件。</p>
</section><footer>TK Video Downloader · 请遵守 TikTok 条款及当地法律</footer></main>
<script>
const form=document.getElementById('form'),btn=document.getElementById('submit'),statusBox=document.getElementById('status');
form.addEventListener('submit',async e=>{
 e.preventDefault(); const urls=document.getElementById('urls').value.trim();
 btn.disabled=true;btn.textContent='正在解析，请稍候…';statusBox.style.display='block';statusBox.textContent='正在处理链接。视频较大时可能需要几分钟，请不要关闭页面。';
 try{
  const res=await fetch('/download',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({urls})});
  if(!res.ok){let msg='处理失败';try{const d=await res.json();msg=d.error||msg;}catch(_){}throw new Error(msg);}
  const blob=await res.blob();const a=document.createElement('a');const u=URL.createObjectURL(blob);a.href=u;a.download='tiktok_videos.zip';document.body.appendChild(a);a.click();a.remove();URL.revokeObjectURL(u);
  statusBox.textContent='处理完成，压缩包已开始下载。';
 }catch(err){statusBox.textContent='未能完成：'+err.message;}
 finally{btn.disabled=false;btn.textContent='解析并下载';}
});
</script></body></html>
"""

def valid_tiktok_url(value):
    try:
        p = urlparse(value.strip())
        host = (p.hostname or "").lower()
        return p.scheme in ("http", "https") and (
            host == "tiktok.com" or host.endswith(".tiktok.com")
        )
    except Exception:
        return False

@app.get("/")
def index():
    return render_template_string(HTML)

@app.post("/download")
def download():
    data = request.get_json(silent=True) or {}
    raw = data.get("urls", "")
    urls = [x.strip() for x in re.split(r"[\r\n]+", raw) if x.strip()]
    # Remove duplicates while preserving order.
    urls = list(dict.fromkeys(urls))
    if not urls:
        return jsonify(error="请先粘贴至少一个 TikTok 链接。"), 400
    if len(urls) > 5:
        return jsonify(error="单次最多处理 5 个链接，请分批提交。"), 400
    bad = [u for u in urls if not valid_tiktok_url(u)]
    if bad:
        return jsonify(error="检测到非 TikTok 域名链接，请检查后重试。"), 400

    workdir = tempfile.mkdtemp(prefix="tkdl_")
    try:
        output_dir = Path(workdir) / "videos"
        output_dir.mkdir()
        errors = []
        downloaded = 0
        for i, url in enumerate(urls, 1):
            opts = {
                "outtmpl": str(output_dir / f"{i:02d}_%(title).100B_%(id)s.%(ext)s"),
                "format": "best",
                "noplaylist": True,
                "quiet": True,
                "no_warnings": True,
                "retries": 2,
                "socket_timeout": 25,
                "restrictfilenames": True,
                "merge_output_format": "mp4",
            }
            try:
                with yt_dlp.YoutubeDL(opts) as ydl:
                    ydl.download([url])
                downloaded += 1
            except Exception as exc:
                errors.append(f"第 {i} 个链接处理失败：{str(exc)[:220]}")

        videos = [p for p in output_dir.iterdir() if p.is_file() and p.stat().st_size > 0]
        if not videos:
            detail = "\n".join(errors) or "平台没有返回可下载的视频文件。"
            return jsonify(error="没有成功下载任何视频。\n" + detail), 422

        zip_path = Path(workdir) / "tiktok_videos.zip"
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
            for video in videos:
                zf.write(video, arcname=video.name)
            if errors:
                zf.writestr("处理说明.txt", "\n".join(errors))
        response = send_file(zip_path, as_attachment=True, download_name="tiktok_videos.zip", mimetype="application/zip")
        # Flask sends the file before cleanup; schedule cleanup after response close.
        response.call_on_close(lambda: shutil.rmtree(workdir, ignore_errors=True))
        return response
    except Exception as exc:
        shutil.rmtree(workdir, ignore_errors=True)
        return jsonify(error=f"服务器处理异常：{str(exc)[:250]}"), 500

@app.get("/health")
def health():
    return {"status": "ok"}

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "10000")))
