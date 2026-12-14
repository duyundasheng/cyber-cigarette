# 豆包部署指令词（DOUBAO PROMPT）

本项目已配置 GitHub Actions 自动打包成 Windows exe（绿色免安装，下载即双击运行，无需装环境）。

exe 下载地址：`https://github.com/duyundasheng/cyber-cigarette/releases`

---

## 📋 指令词（简短版，复制发送给豆包）

```
帮我安装并运行「赛博模拟吸烟」桌面小工具：
1. 打开 https://github.com/duyundasheng/cyber-cigarette/releases 下载最新的 exe；
2. 双击运行该 exe（绿色免安装，无需装环境）；
3. 在桌面创建一个快捷方式，方便以后启动。
```

---

## 📤 如何生成 exe（首次需要你操作一次）

1. 确认本仓库已包含 `.github/workflows/build.yml`（打包配置，已写好）。
2. 打开 GitHub 仓库 → **Actions** 页 → 左侧选 **Build Windows EXE** → 右侧 **Run workflow** → 确认运行。
3. 等几分钟，打包完成后会自动发布到 **Releases**（tag `v1.0.0`），里面就有 `CyberCigarette.exe`。
4. 之后别人就能从 Releases 页下载 exe 了。

> 打包失败的排查：进入仓库 **Actions** 页查看运行日志，把红色报错发出来即可。

---

## 🖥️ 本地开发运行（给自己用）

需要 Python 3.8+（含 tkinter）：

```bash
python main.py          # Windows
python3 main.py         # macOS / Linux
```

或双击 `run.bat`（Windows）/ `run.sh`（macOS/Linux）。
