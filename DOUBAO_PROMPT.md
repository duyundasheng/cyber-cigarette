# 豆包部署指令词（DOUBAO PROMPT）

把下面这段「指令词」**原样复制**，发送给豆包（对方电脑需使用具备本机执行能力的豆包，如豆包桌面版/电脑助手），豆包就会自动完成「下载源码 → 装好 Python 环境 → 运行 → 建桌面快捷方式」。

仓库地址：`https://github.com/duyundasheng/cyber-cigarette`

---

## 📋 指令词（复制以下内容）

```
请帮我在本机完成「赛博模拟吸烟（Cyber Cigarette）」桌面小工具的部署与运行，全部由你自动完成，尽量不打断我。

【第 1 步 · 获取代码】
从 GitHub 仓库 https://github.com/duyundasheng/cyber-cigarette 获取源码：
- 优先执行 git clone；
- 若系统没有 git，则下载该仓库的 zip 压缩包并解压到本机目录。

【第 2 步 · 准备 Python 运行环境（3.8+，含 tkinter）】
- 先执行 python --version（或 python3 --version）检测是否已安装。
- 若未安装：
  · Windows：用国内镜像下载并静默安装，例如
    https://registry.npmmirror.com/-/binary/python/3.12.7/python-3.12.7-amd64.exe
    静默参数：/quiet InstallAllUsers=0 PrependPath=1 Include_tcltk=1
  · macOS：brew install python-tk（或使用系统自带 Python）
  · Linux：sudo apt install -y python3-tk
- 安装后再次运行 python --version 确认成功。

【第 3 步 · 安装依赖】
本项目零第三方依赖，仅使用 Python 标准库 tkinter，无需执行 pip install。

【第 4 步 · 启动】
进入项目目录，执行 python main.py（或 python3 main.py）。
成功标志：桌面出现一根无边框、置顶、透明背景的香烟，可鼠标交互。

【第 5 步 · 创建桌面快捷方式】
在桌面创建一个快捷方式或启动脚本，指向 main.py，让用户以后双击即可启动。

【第 6 步 · 汇报】
完成后告诉我：Python 版本、程序是否成功启动、快捷方式位置。
```

---

## 📤 如何把本仓库放进你的 GitHub（二选一）

### 方式 A：网页上传（最简单，零命令）

1. 打开 github.com → 登录 → 右上角 `+` → **New repository**。
2. 仓库名填 `cyber-cigarette`，选 **Public**，**不要**勾选 README，点 **Create repository**。
3. 进入新建的仓库页，点 **uploading an existing file**（或 "上传文件"）。
4. 把 `D:\模型连接\cyber-cigarette\` 里的所有文件拖进去，点 **Commit changes**。

完成！仓库地址就是 `https://github.com/duyundasheng/cyber-cigarette`。

### 方式 B：git 命令行（本地已初始化好，直接 push）

```bash
cd "D:\模型连接\cyber-cigarette"
git remote add origin https://github.com/duyundasheng/cyber-cigarette.git
git push -u origin main
```

> 若提示登录：输入你的 GitHub 账号 + **Personal Access Token**（Settings → Developer
> settings → Personal access tokens → 勾选 repo 权限生成），密码处粘贴 token 即可。

---

## 🚀 一键运行（给自己用）

```bash
python main.py          # Windows
python3 main.py         # macOS / Linux
```

或双击仓库内的 `run.bat`（Windows）/ `run.sh`（macOS/Linux）。
