#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
赛博模拟吸烟 · 桌面悬浮电子香烟 (Cyber Cigarette)
====================================================

一个纯 Python 标准库实现的桌面解压小玩具：
- 无边框、透明背景、始终置顶的桌面悬浮香烟
- 12 款中国本土经典 + 国际/赛博款品牌，全部通过代码动态绘制
- 完整微交互：吸烟、深吸吐烟圈、捏爆珠、弹烟灰、拖动、挥散烟雾、
  滚轮调角度/缩放、右键菜单、桌面烟灰缸、自动燃尽、今日统计

零外部素材依赖：所有外观（过滤嘴纹理、金边环标、爆珠、烟灰、火星、
烟雾粒子、烟灰缸）均为运行时用 tkinter 绘制。

运行：
    python main.py

依赖：仅 Python 3.8+ 标准库（tkinter）。
    - Windows：随官方 Python 一起安装。
    - Linux：可能需要 `sudo apt install python3-tk`。
    - macOS：系统自带 tkinter（若使用 Homebrew Python 需 `brew install python-tk`）。
"""

import math
import os
import random
import sys
import time
import json
import zlib
from datetime import datetime

import tkinter as tk

# 兼容不同平台导入滚轮 / 声音
try:
    import winsound  # Windows 专用

    def beep(freq=1200, ms=40):
        try:
            winsound.Beep(int(freq), int(ms))
        except Exception:
            pass
except Exception:
    def beep(freq=1200, ms=40):
        pass


# --------------------------------------------------------------------------
# 常量
# --------------------------------------------------------------------------
MAGENTA = '#ff00fe'          # Windows 透明背景专用颜色
FALLBACK_BG = '#1e1f26'      # 透明设置失败时的兜底背景
TICK_MS = 16                 # 约 60 FPS

# 三档烟支几何（未缩放的基础像素尺寸）
GIRTH_WIDTH = {'thick': 16.0, 'medium': 12.5, 'slim': 8.6}
BASE_LENGTH = {'thick': 158.0, 'medium': 158.0, 'slim': 182.0}

STATS_DIR = os.path.join(os.path.expanduser('~'), '.cyber_cigarette')
STATS_FILE = os.path.join(STATS_DIR, 'stats.json')


def _stats_load():
    try:
        with open(STATS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return {}


def _stats_save(data):
    try:
        os.makedirs(STATS_DIR, exist_ok=True)
        with open(STATS_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


# --------------------------------------------------------------------------
# 品牌库 BRANDS（可扩展：新增品牌只需在字典里加一项并登记到 BRAND_ORDER）
# --------------------------------------------------------------------------
# 字段说明：
#   name          : 全称
#   short         : 烟身印字（品牌简称）
#   group         : 分类键（guochan / xizhi / guoji）
#   girth         : thick 粗支 / medium 中支 / slim 细支
#   filter_ratio  : 过滤嘴占整支烟的比例
#   filter_color  : 过滤嘴底色
#   filter_pattern: 过滤嘴纹理（snowflake/cork/gold_specks/sheen/matt/
#                   cloud/wood/titanium）
#   band_colors   : 环标配色（[主色, 辅色/金线]）
#   band_style    : 环标样式（double/band_blue/carved/single_gold/
#                   wide_gold/marlboro/silver/led）
#   paper_color   : 烟纸颜色
#   paper_pattern : 烟纸纹理（ribbed/plain）
#   smoke_color   : 烟雾基础色
#   smoke_aroma   : 爆珠香氛微光色（None 表示无爆珠）
#   ball_color    : 爆珠圆点颜色
#   ember_color   : 火星颜色
#   ember_glow    : 火星光晕颜色
#   text_color    : 烟身印字颜色
#   cyber         : 赛博款机身（整根为金属机身 + LED 呼吸灯环）
#   desc          : 还原说明
# --------------------------------------------------------------------------
BRANDS = {
    'zhonghua': dict(
        name='中华（硬红 · 软中）', short='中华', group='guochan', girth='thick',
        filter_ratio=0.30, filter_color='#e7d2a6', filter_pattern='snowflake',
        band_colors=('#c8161e', '#eec657'), band_style='double',
        paper_color='#fbfaf5', paper_pattern='ribbed',
        smoke_color='#c0c0c0', smoke_aroma=None, ball_color='#e0a53c',
        ember_color='#ff4a20', ember_glow='#ff8a3a', text_color='#8a6d2f',
        cyber=False, desc='经典米黄雪花点滤嘴 + 中国红鎏金双线环标 + 纯白罗纹烟纸',
    ),
    'liqun': dict(
        name='利群（新版 · 阳光）', short='利群', group='guochan', girth='medium',
        filter_ratio=0.32, filter_color='#7a5230', filter_pattern='cork',
        band_colors=('#b03a2e', '#d4af37'), band_style='double',
        paper_color='#f5efe2', paper_pattern='ribbed',
        smoke_color='#c4bfb4', smoke_aroma=None, ball_color='#d4af37',
        ember_color='#ff7a1a', ember_glow='#ffb04a', text_color='#f0e6cf',
        cyber=False, desc='深棕暖黄软木滤嘴 + 红金环标 + 暖白烟身、火星明亮',
    ),
    'furongwang': dict(
        name='芙蓉王（硬黄经典）', short='芙蓉王', group='guochan', girth='medium',
        filter_ratio=0.30, filter_color='#e6b23c', filter_pattern='gold_specks',
        band_colors=('#1f3a6e', '#c9a34a'), band_style='band_blue',
        paper_color='#f7f2e7', paper_pattern='ribbed',
        smoke_color='#c6c0b2', smoke_aroma=None, ball_color='#c9a34a',
        ember_color='#ff5a1f', ember_glow='#ff9a3a', text_color='#5a3d10',
        cyber=False, desc='亮金滤嘴带金点 + 皇冠蓝金边环标 + 象牙白烟身',
    ),
    'yuxi': dict(
        name='玉溪（软玉溪）', short='玉溪', group='guochan', girth='medium',
        filter_ratio=0.34, filter_color='#c9a277', filter_pattern='cork',
        band_colors=('#b3202a', '#d9b45a'), band_style='double',
        paper_color='#f6f0e3', paper_pattern='ribbed',
        smoke_color='#c6c2b9', smoke_aroma=None, ball_color='#d9b45a',
        ember_color='#ff6a20', ember_glow='#ffa04a', text_color='#7a4a2a',
        cyber=False, desc='浅棕软木塞滤嘴 + 红金双圈环标 + 柔和乳白烟身',
    ),
    'huanghelou': dict(
        name='黄鹤楼（1916 · 峡谷柔情）', short='黄鹤楼', group='xizhi', girth='medium',
        filter_ratio=0.34, filter_color='#d9c49a', filter_pattern='sheen',
        band_colors=('#8c6d3f', '#b3342c'), band_style='carved',
        paper_color='#f6f0e0', paper_pattern='ribbed',
        smoke_color='#c2b9a6', smoke_aroma='#ffd98a', ball_color='#e0a53c',
        ember_color='#ff5c1f', ember_glow='#ff9a3a', text_color='#6d4a1f',
        cyber=False, desc='香槟金滤嘴 + 暗金朱红雕花环标 + 神农香菊爆珠',
    ),
    'nanjing': dict(
        name='南京（炫赫门 · 细支）', short='炫赫门', group='xizhi', girth='slim',
        filter_ratio=0.34, filter_color='#9fd4c6', filter_pattern='matt',
        band_colors=('#8fd0c0', '#d8b45a'), band_style='single_gold',
        paper_color='#fbfaf7', paper_pattern='plain',
        smoke_color='#cdd7d5', smoke_aroma=None, ball_color='#d8b45a',
        ember_color='#ff8a3a', ember_glow='#ffb46a', text_color='#2f6a5c',
        cyber=False, desc='蒂芙尼绿金边细支滤嘴 + 纤细白烟身、烟雾轻盈',
    ),
    'guiyan': dict(
        name='贵烟（跨越 · 陈皮爆珠细支）', short='跨越', group='xizhi', girth='slim',
        filter_ratio=0.34, filter_color='#2b2b2b', filter_pattern='matt',
        band_colors=('#e8892a', '#d8b45a'), band_style='double',
        paper_color='#f6f1e8', paper_pattern='ribbed',
        smoke_color='#c8c0b0', smoke_aroma='#ffb46a', ball_color='#f2a23a',
        ember_color='#ff6a24', ember_glow='#ff9a4a', text_color='#e8a24a',
        cyber=False, desc='黑色磨砂滤嘴 + 橙金环标 + 陈皮爆珠细支',
    ),
    'yunyan': dict(
        name='云烟（大重九 · 紫云）', short='大重九', group='guochan', girth='thick',
        filter_ratio=0.30, filter_color='#5b4380', filter_pattern='cloud',
        band_colors=('#5b3f7e', '#d8a23a'), band_style='double',
        paper_color='#f6efe6', paper_pattern='ribbed',
        smoke_color='#c2bab0', smoke_aroma=None, ball_color='#d8a23a',
        ember_color='#ff5a20', ember_glow='#ff9a3a', text_color='#efe0c8',
        cyber=False, desc='紫金滤嘴 + 祥云暗纹 + 橙金环标、经典粗支',
    ),
    'baisha': dict(
        name='白沙（和天下 · 尊享）', short='和天下', group='guochan', girth='thick',
        filter_ratio=0.32, filter_color='#4a2f35', filter_pattern='wood',
        band_colors=('#d4a94c', '#8a6a2a'), band_style='wide_gold',
        paper_color='#f1e9d8', paper_pattern='ribbed',
        smoke_color='#c4bcb0', smoke_aroma=None, ball_color='#d4a94c',
        ember_color='#ff6a22', ember_glow='#ffa04a', text_color='#d8b45a',
        cyber=False, desc='深紫檀暗金滤嘴 + 华贵金色宽环标 + 纹理感烟身',
    ),
    'marlboro': dict(
        name='万宝路（Marlboro 经典红）', short='Marlboro', group='guoji', girth='thick',
        filter_ratio=0.34, filter_color='#c9a06a', filter_pattern='cork',
        band_colors=('#c22b2b', '#f2f2f2'), band_style='marlboro',
        paper_color='#faf7f1', paper_pattern='plain',
        smoke_color='#bdbdbd', smoke_aroma=None, ball_color='#c22b2b',
        ember_color='#ff5a1f', ember_glow='#ff9a3a', text_color='#6a3a1a',
        cyber=False, desc='软木塞黄褐滤嘴 + 红白三角几何环标',
    ),
    'blackdevil': dict(
        name='黑魔鬼（Black Devil 奶油/黑巧）', short='BLACK DEVIL', group='guoji', girth='medium',
        filter_ratio=0.34, filter_color='#1c1c1c', filter_pattern='matt',
        band_colors=('#cfcfd4', '#3a3a3f'), band_style='silver',
        paper_color='#232323', paper_pattern='plain',
        smoke_color='#8a8a90', smoke_aroma=None, ball_color='#cfcfd4',
        ember_color='#8b1a1a', ember_glow='#c03030', text_color='#c8c8ce',
        cyber=False, desc='全黑哑光烟身 + 黑色滤嘴 + 亮银金属环标 + 暗红火星',
    ),
    'cyber': dict(
        name='赛博电子烟（霓虹款）', short='CYBER', group='guoji', girth='slim',
        filter_ratio=0.26, filter_color='#8f939c', filter_pattern='titanium',
        band_colors=('#39e0ff', '#b57bff'), band_style='led',
        paper_color='#aeb2bc', paper_pattern='plain',
        smoke_color=None, smoke_aroma=None, ball_color='#39e0ff',
        ember_color='#3ee8ff', ember_glow='#b57bff', text_color='#39e0ff',
        cyber=True, desc='拉丝钛机身 + LED 呼吸灯环 + 霓虹紫青渐变烟雾',
    ),
}

BRAND_ORDER = [
    'zhonghua', 'liqun', 'furongwang', 'yuxi', 'yunyan', 'baisha',
    'nanjing', 'guiyan', 'huanghelou',
    'marlboro', 'blackdevil', 'cyber',
]

GROUP_LABELS = {
    'guochan': '国产经典（中华/利群/芙蓉王/玉溪/云烟/白沙）',
    'xizhi': '国产细支爆珠（南京炫赫门/贵烟跨越/黄鹤楼）',
    'guoji': '国际与赛博款',
}
GROUP_ORDER = ['guochan', 'xizhi', 'guoji']


# --------------------------------------------------------------------------
# 工具函数
# --------------------------------------------------------------------------
def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def lerp(a, b, t):
    return a + (b - a) * t


def mix_color(c1, c2, t):
    """两个 #rrggbb 颜色线性混合，t∈[0,1] 为 c2 占比。"""
    c1 = c1.lstrip('#')
    c2 = c2.lstrip('#')
    r1, g1, b1 = int(c1[0:2], 16), int(c1[2:4], 16), int(c1[4:6], 16)
    r2, g2, b2 = int(c2[0:2], 16), int(c2[2:4], 16), int(c2[4:6], 16)
    r = int(round(lerp(r1, r2, t)))
    g = int(round(lerp(g1, g2, t)))
    b = int(round(lerp(b1, b2, t)))
    return '#%02x%02x%02x' % (clamp(r, 0, 255), clamp(g, 0, 255), clamp(b, 0, 255))


def lighten(c, t):
    return mix_color(c, '#ffffff', t)


def darken(c, t):
    return mix_color(c, '#000000', t)


def stable_seed(key):
    """用品牌键生成稳定的随机种子（跨进程一致，纹理不闪烁）。"""
    return zlib.crc32(key.encode('utf-8')) & 0xffffffff


# 烟雾淡出分级（stipple 位图模拟半透明）
STIPPLE_FADE = ['gray75', 'gray50', 'gray25', 'gray12']


def stipple_for(fraction):
    """fraction∈[0,1] 剩余生命占比 -> stipple。"""
    if fraction > 0.72:
        return 'gray75'
    if fraction > 0.45:
        return 'gray50'
    if fraction > 0.22:
        return 'gray25'
    return 'gray12'


# --------------------------------------------------------------------------
# 粒子：烟雾 / 烟灰 / 烟圈
# --------------------------------------------------------------------------
class SmokeParticle:
    __slots__ = ('id', 'x', 'y', 'vx', 'vy', 'r', 'age', 'life', 'color')

    def __init__(self, x, y, vx, vy, r, color, life):
        self.id = None
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.r = r
        self.age = 0.0
        self.life = life
        self.color = color

    def update(self, dt):
        self.age += dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.vy -= 18.0 * dt          # 浮力（y 轴向下，故为负）
        self.vx += (random.random() - 0.5) * 40.0 * dt
        self.r += 7.0 * dt            # 缓慢膨胀

    @property
    def alive(self):
        return self.age < self.life


class AshParticle:
    __slots__ = ('id', 'x', 'y', 'vx', 'vy', 'size', 'age', 'life')

    def __init__(self, x, y, vx, vy, size):
        self.id = None
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.size = size
        self.age = 0.0
        self.life = 3.5

    def update(self, dt):
        self.age += dt
        self.vy += 900.0 * dt        # 重力
        self.vx *= 0.99
        self.x += self.vx * dt
        self.y += self.vy * dt

    @property
    def alive(self):
        return self.age < self.life


class SmokeRing:
    __slots__ = ('id', 'x', 'y', 'r', 'vr', 'vy', 'age', 'life', 'width')

    def __init__(self, x, y, r, vr, vy, life, width):
        self.id = None
        self.x = x
        self.y = y
        self.r = r
        self.vr = vr
        self.vy = vy
        self.age = 0.0
        self.life = life
        self.width = width

    def update(self, dt):
        self.age += dt
        self.r += self.vr * dt
        self.vy -= 6.0 * dt
        self.y += self.vy * dt

    @property
    def alive(self):
        return self.age < self.life


# --------------------------------------------------------------------------
# 桌面烟灰缸窗口
# --------------------------------------------------------------------------
class Ashtray:
    """半透明玻璃烟灰缸：累积烟灰与熄灭的烟头。"""

    def __init__(self, root):
        self.root = root
        self.w = 270
        self.h = 200
        self.pile = 0.0          # 灰堆量（0~1）
        self.butts = []          # 烟头 [(x, y, angle)]
        self.win = tk.Toplevel(root)
        self.win.overrideredirect(True)
        self.win.attributes('-topmost', True)
        self.canvas = tk.Canvas(self.win, width=self.w, height=self.h,
                                highlightthickness=0, bd=0)
        self.canvas.pack()
        self._make_transparent()
        self._place()
        self.redraw()

    def _make_transparent(self):
        try:
            if sys.platform.startswith('win'):
                self.win.attributes('-transparentcolor', MAGENTA)
                self.canvas.configure(bg=MAGENTA)
            elif sys.platform == 'darwin':
                self.win.config(bg='systemTransparent')
                self.canvas.configure(bg='systemTransparent')
                self.win.attributes('-transparent', True)
            else:
                self.win.attributes('-transparent', True)
                self.canvas.configure(bg=MAGENTA)
        except Exception:
            self.canvas.configure(bg=FALLBACK_BG)

    def _place(self):
        sw = self.win.winfo_screenwidth()
        sh = self.win.winfo_screenheight()
        self.win.geometry('%dx%d+%d+%d' % (self.w, self.h, sw - self.w - 30, sh - self.h - 40))

    def add_ash(self, n=1.0):
        self.pile = clamp(self.pile + n * 0.06, 0.0, 1.0)
        self.redraw()

    def add_butt(self):
        rng = random.random
        self.butts.append((rng(), rng(), rng() * 60 - 30))
        if len(self.butts) > 14:
            self.butts.pop(0)
        self.pile = clamp(self.pile + 0.1, 0.0, 1.0)
        self.redraw()

    def redraw(self):
        c = self.canvas
        c.delete('all')
        w, h = self.w, self.h
        cx, cy = w / 2, h / 2
        # 玻璃碗：半透明
        c.create_oval(cx - 112, cy - 66, cx + 112, cy + 78,
                      fill='#d8dce2', outline='#9aa0aa', width=2, stipple='gray50')
        c.create_oval(cx - 104, cy - 60, cx + 104, cy + 70,
                      fill='#eef0f4', outline='#b8bec8', width=1, stipple='gray25')
        # 高光
        c.create_arc(cx - 78, cy - 46, cx - 8, cy + 6, start=110, extent=120,
                     style='arc', outline='#ffffff', width=3)
        # 灰堆（随 pile 增长）
        pile_h = 6 + int(self.pile * 34)
        pile_w = 30 + int(self.pile * 70)
        c.create_oval(cx - pile_w, cy + 46 - pile_h, cx + pile_w, cy + 52,
                      fill='#b7b7bb', outline='#8f8f96', width=1)
        c.create_oval(cx - pile_w * 0.72, cy + 42 - pile_h * 0.7, cx + pile_w * 0.72, cy + 48,
                      fill='#c6c6ca', outline='')
        # 烟头
        for bx, by, ang in self.butts:
            tx = cx - pile_w * 0.8 + bx * pile_w * 1.6
            ty = cy + 48 - pile_h * 0.5 + by * 8
            c.create_oval(tx - 9, ty - 4, tx + 9, ty + 4,
                          fill='#c98a4a', outline='#8a5a28', width=1)
            c.create_oval(tx + 3, ty - 3, tx + 8, ty + 2,
                          fill='#5a3a20', outline='')
        # 字样
        c.create_text(cx, cy + 76, text='CYBER ASHTRAY', fill='#9aa0aa',
                      font=('Consolas', 9), stipple='gray50')


# --------------------------------------------------------------------------
# 主应用
# --------------------------------------------------------------------------
class CyberCigApp:
    def __init__(self, root):
        self.root = root
        self.canvas_w = 940
        self.canvas_h = 760
        self.canvas = tk.Canvas(root, width=self.canvas_w, height=self.canvas_h,
                                highlightthickness=0, bd=0)
        self.canvas.pack()

        # 状态
        self.brand_key = 'zhonghua'
        self.remaining = 1.0        # 剩余烟纸比例
        self.ash_len = 0.0          # 烟灰长度（基础像素，未缩放）
        self.angle = 0.0            # 倾斜角度
        self.scale = 1.0            # 整体缩放
        self.ember = 0.55           # 火星基础亮度
        self.ember_boost = 0.0      # 吸烟瞬间的脉冲高亮（衰减）
        self.ball_popped = False
        self.ball_anim = 0.0        # 捏爆珠缩放闪光动效
        self.deep_puffing = False
        self.auto_burn = False
        self.show_ashtray = True
        self.burning = True         # 是否还有烟可抽
        self.cx = self.canvas_w / 2
        self.cy = self.canvas_h * 0.72

        # 交互临时状态
        self.pressed = False
        self.dragging = False
        self.press_x = self.press_y = 0
        self.press_root = (0, 0)
        self.win_origin = (0, 0)
        self.on_cig = False
        self.on_ball = False
        self.deep_after = None
        self.click_after = None
        self.just_double = False
        self.last_mouse = None

        # 粒子与对象
        self.smokes = []
        self.ashs = []
        self.rings = []
        self.flick_anim = 0.0        # 弹灰下压动画（1→0 衰减）
        self.flick_off = 0.0         # 弹灰下压瞬时偏移（不累积）
        self.stub_anim = None        # 掐灭动画进度
        self.stub_off = 0.0          # 掐灭下压瞬时偏移（不累积）
        self._breath = 0.0

        # 统计
        self.stats = _stats_load()
        self.today_key = datetime.now().strftime('%Y-%m-%d')
        self.today_count = int(self.stats.get(self.today_key, 0))

        # 窗口形态
        self._setup_window()
        self.ashtray = Ashtray(root)
        if self.show_ashtray:
            self.ashtray.win.deiconify()
        else:
            self.ashtray.win.withdraw()

        # 菜单
        self.menu = None

        # 首次点烟
        self._start_new_cigarette()

        # 事件绑定
        self._bind_events()

        # 主循环
        self._last_tick = time.time()
        self._tick()

    # ------------------------------------------------------------------
    # 窗口
    # ------------------------------------------------------------------
    def _setup_window(self):
        self.root.overrideredirect(True)
        self.root.attributes('-topmost', True)
        transparent = False
        try:
            if sys.platform.startswith('win'):
                self.root.configure(bg=MAGENTA)
                self.root.attributes('-transparentcolor', MAGENTA)
                self.canvas.configure(bg=MAGENTA)
                transparent = True
            elif sys.platform == 'darwin':
                self.root.config(bg='systemTransparent')
                self.canvas.configure(bg='systemTransparent')
                self.root.attributes('-transparent', True)
                transparent = True
            else:
                self.root.attributes('-transparent', True)
                self.canvas.configure(bg=MAGENTA)
                transparent = True
        except Exception:
            transparent = False
        if not transparent:
            self.root.attributes('-alpha', 0.97)
            self.canvas.configure(bg=FALLBACK_BG)
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = (sw - self.canvas_w) // 2
        y = max(0, (sh - self.canvas_h) // 2 + 40)
        self.root.geometry('%dx%d+%d+%d' % (self.canvas_w, self.canvas_h, x, y))

    # ------------------------------------------------------------------
    # 品牌 / 香烟几何
    # ------------------------------------------------------------------
    @property
    def brand(self):
        return BRANDS[self.brand_key]

    def _girth_width(self):
        return GIRTH_WIDTH[self.brand['girth']] * self.scale

    def _base_len(self):
        return BASE_LENGTH[self.brand['girth']]

    def _segments(self):
        """返回本地（未缩放）几何分段，供绘图与命中判断共用。"""
        b = self.brand
        base = self._base_len()
        flen = base * b['filter_ratio']
        fpaper = base * (1.0 - b['filter_ratio'])
        paper = fpaper * clamp(self.remaining, 0.0, 1.0)
        ash = self.ash_len
        total = flen + paper + ash
        left = -total / 2.0
        return flen, paper, ash, total, left

    def _cy_visual(self):
        """视觉中心的 y 坐标（含弹灰/掐灭的瞬态下压偏移）。"""
        return self.cy + self.flick_off + self.stub_off

    def _rotate(self, x, y):
        a = math.radians(self.angle)
        ca, sa = math.cos(a), math.sin(a)
        cyv = self._cy_visual()
        return (self.cx + x * ca - y * sa, cyv + x * sa + y * ca)

    def _local_point(self, px, py):
        """把 canvas 坐标逆变换到香烟本地（缩放后）坐标。"""
        a = math.radians(self.angle)
        ca, sa = math.cos(a), math.sin(a)
        dx = px - self.cx
        dy = py - self._cy_visual()
        lx = dx * ca + dy * sa
        ly = -dx * sa + dy * ca
        return lx, ly

    # ------------------------------------------------------------------
    # 绘图
    # ------------------------------------------------------------------
    def _rect(self, x0, y0, x1, y1, **kw):
        pts = [self._rotate(x0, y0), self._rotate(x1, y0),
               self._rotate(x1, y1), self._rotate(x0, y1)]
        return self.canvas.create_polygon(pts, **kw)

    def _draw_cigarette(self):
        c = self.canvas
        c.delete('cig')
        b = self.brand
        s = self.scale
        flen, paper, ash, total, left = self._segments()
        hw = self._girth_width() / 2.0
        right = left + total
        band_w = flen * 0.30 if flen > 0 else 10 * s
        band_cx = left + flen          # 滤嘴与烟纸交界
        rng = random.Random(stable_seed(self.brand_key))

        def rect(x0, y0, x1, y1, **kw):
            return self._rect(x0, y0, x1, y1, **kw)

        # ---- 烟灰（燃烧端，右）----
        if ash > 0:
            ash_right = right
            ash_left = right - ash
            taper = 0.85
            c.create_polygon(
                [self._rotate(ash_left, -hw), self._rotate(ash_right, -hw * taper),
                 self._rotate(ash_right, hw * taper), self._rotate(ash_left, hw)],
                fill='#c9c9cc', outline='', tags='cig')
            c.create_polygon(
                [self._rotate(ash_left, -hw), self._rotate(ash_right, -hw * taper),
                 self._rotate(ash_right, -hw * taper * 0.4), self._rotate(ash_left, -hw * 0.4)],
                fill='#d6d6da', outline='', tags='cig')
            n = max(1, int(ash / (6 * s)))
            for i in range(1, n + 1):
                fx = ash_left + ash * i / (n + 1)
                c.create_line(self._rotate(fx, -hw * 0.9), self._rotate(fx, hw * 0.9),
                              fill='#9a9aa0', width=max(1, int(s)), tags='cig')

        # ---- 烟纸 ----
        paper_left = left + flen
        paper_right = paper_left + paper
        if paper > 0:
            rect(paper_left, -hw, paper_right, hw, fill=b['paper_color'], outline='', tags='cig')
            if b['paper_pattern'] == 'ribbed':
                step = max(3.0, 5.0 * s)
                x = paper_left + step
                while x < paper_right:
                    c.create_line(self._rotate(x, -hw * 0.92), self._rotate(x, hw * 0.92),
                                  fill=darken(b['paper_color'], 0.06), width=1, tags='cig')
                    x += step

        # ---- 过滤嘴 ----
        rect(left, -hw, left + flen, hw, fill=b['filter_color'], outline='', tags='cig')
        self._draw_filter_texture(left, flen, hw, b, rng)

        # ---- 环标 ----
        self._draw_band(band_cx, band_w, hw, b)

        # ---- 品牌印字 ----
        if b['short'] and abs(self.angle) < 40:
            tx = left + flen * 0.5
            c.create_text(self._rotate(tx, 0), text=b['short'],
                          fill=b['text_color'],
                          font=('Microsoft YaHei', max(6, int(5.2 * s)), 'bold'),
                          angle=-self.angle, tags='cig')

        # ---- 爆珠 ----
        if b['smoke_aroma']:
            self._draw_ball(left, flen, hw, b)

        # ---- 火星 ----
        self._draw_ember(right, hw, b)

    def _draw_filter_texture(self, left, flen, hw, b, rng):
        c = self.canvas
        s = self.scale
        pat = b['filter_pattern']
        base = b['filter_color']
        n = int(flen / (4 * s)) + 1
        if pat == 'snowflake':        # 米黄雪花点
            for _ in range(int(n * 3)):
                x = left + rng.random() * flen
                y = (rng.random() * 2 - 1) * hw * 0.85
                px, py = self._rotate(x, y)
                c.create_oval(px - 0.7 * s, py - 0.7 * s, px + 0.7 * s, py + 0.7 * s,
                              fill='#fff8e8', outline='', tags='cig')
        elif pat == 'cork':           # 软木塞：深色斑点与短纹
            for _ in range(int(n * 3)):
                x = left + rng.random() * flen
                y = (rng.random() * 2 - 1) * hw * 0.8
                r = (0.4 + rng.random() * 0.7) * s
                col = darken(base, 0.18) if rng.random() < 0.5 else lighten(base, 0.12)
                px, py = self._rotate(x, y)
                c.create_oval(px - r, py - r, px + r, py + r, fill=col, outline='', tags='cig')
        elif pat == 'gold_specks':    # 金色微点
            for _ in range(int(n * 4)):
                x = left + rng.random() * flen
                y = (rng.random() * 2 - 1) * hw * 0.85
                r = 0.55 * s
                px, py = self._rotate(x, y)
                c.create_oval(px - r, py - r, px + r, py + r, fill='#f7e6a8', outline='', tags='cig')
        elif pat == 'sheen':          # 香槟金光泽竖纹
            for _ in range(int(n)):
                x = left + rng.random() * flen
                c.create_line(self._rotate(x, -hw * 0.8), self._rotate(x, hw * 0.8),
                              fill=lighten(base, 0.20), width=1, tags='cig')
        elif pat == 'matt':           # 磨砂噪点
            for _ in range(int(n * 4)):
                x = left + rng.random() * flen
                y = (rng.random() * 2 - 1) * hw * 0.9
                col = lighten(base, 0.10) if rng.random() < 0.5 else darken(base, 0.10)
                px, py = self._rotate(x, y)
                c.create_oval(px - 0.5 * s, py - 0.5 * s, px + 0.5 * s, py + 0.5 * s,
                              fill=col, outline='', tags='cig')
        elif pat == 'cloud':          # 祥云暗纹：浅紫点簇
            for _ in range(int(n * 3)):
                cx = left + rng.random() * flen
                cyy = (rng.random() * 2 - 1) * hw * 0.8
                r = (0.7 + rng.random()) * s
                px, py = self._rotate(cx, cyy)
                c.create_oval(px - r, py - r, px + r, py + r,
                              fill=lighten(base, 0.16), outline='', tags='cig')
        elif pat == 'wood':           # 紫檀木竖纹
            for _ in range(int(n)):
                x = left + rng.random() * flen
                c.create_line(self._rotate(x, -hw * 0.9), self._rotate(x, hw * 0.9),
                              fill=darken(base, 0.22), width=1, tags='cig')
        elif pat == 'titanium':       # 拉丝钛横向细线
            y = -hw * 0.7
            while y < hw * 0.7:
                c.create_line(self._rotate(left, y), self._rotate(left + flen, y),
                              fill=lighten(base, 0.12), width=1, tags='cig')
                y += max(2.0, 2.5 * s)

    def _draw_band(self, band_cx, band_w, hw, b):
        c = self.canvas
        s = self.scale
        x0 = band_cx - band_w / 2
        x1 = band_cx + band_w / 2
        c1, c2 = b['band_colors']
        style = b['band_style']
        if style == 'double':         # 主色带 + 上下金线
            self._rect(x0, -hw, x1, hw, fill=c1, outline='', tags='cig')
            gy = hw * 0.62
            c.create_line(self._rotate(x0, -gy), self._rotate(x1, -gy), fill=c2,
                          width=max(1, int(1.6 * s)), tags='cig')
            c.create_line(self._rotate(x0, gy), self._rotate(x1, gy), fill=c2,
                          width=max(1, int(1.6 * s)), tags='cig')
        elif style == 'band_blue':    # 皇冠蓝底 + 金边
            self._rect(x0, -hw, x1, hw, fill=c1, outline='', tags='cig')
            c.create_line(self._rotate(x0, -hw), self._rotate(x1, -hw), fill=c2,
                          width=max(1, int(1.8 * s)), tags='cig')
            c.create_line(self._rotate(x0, hw), self._rotate(x1, hw), fill=c2,
                          width=max(1, int(1.8 * s)), tags='cig')
        elif style == 'carved':       # 暗金底 + 朱红菱形雕花
            self._rect(x0, -hw, x1, hw, fill=c1, outline='', tags='cig')
            gy = hw * 0.55
            c.create_line(self._rotate(x0, -gy), self._rotate(x1, -gy),
                          fill=lighten(c1, 0.3), width=1, tags='cig')
            c.create_line(self._rotate(x0, gy), self._rotate(x1, gy),
                          fill=lighten(c1, 0.3), width=1, tags='cig')
            n = max(1, int(band_w / (8 * s)))
            for i in range(n):
                dx = x0 + band_w * (i + 0.5) / n
                dh = hw * 0.38
                c.create_polygon(
                    [self._rotate(dx, 0), self._rotate(dx + dh * 0.55, -dh * 0.55),
                     self._rotate(dx, -dh * 1.1), self._rotate(dx - dh * 0.55, -dh * 0.55)],
                    fill=c2, outline='', tags='cig')
        elif style == 'single_gold':  # 淡青绿底 + 双金线
            self._rect(x0, -hw, x1, hw, fill=c1, outline='', tags='cig')
            c.create_line(self._rotate(x0, -hw * 0.5), self._rotate(x1, -hw * 0.5),
                          fill=c2, width=max(1, int(1.5 * s)), tags='cig')
            c.create_line(self._rotate(x0, hw * 0.5), self._rotate(x1, hw * 0.5),
                          fill=c2, width=max(1, int(1.5 * s)), tags='cig')
        elif style == 'wide_gold':    # 华贵金色宽环标
            self._rect(x0, -hw, x1, hw, fill=c1, outline='', tags='cig')
            c.create_line(self._rotate(x0, -hw * 0.55), self._rotate(x1, -hw * 0.55),
                          fill=lighten(c1, 0.4), width=max(1, int(1.2 * s)), tags='cig')
            c.create_line(self._rotate(x0, hw * 0.55), self._rotate(x1, hw * 0.55),
                          fill=darken(c1, 0.3), width=max(1, int(1.2 * s)), tags='cig')
        elif style == 'marlboro':     # 红底 + 白色三角几何
            self._rect(x0, -hw, x1, hw, fill=c1, outline='', tags='cig')
            tri = min(band_w * 0.5, hw * 1.4)
            for tx in (band_cx - band_w * 0.16, band_cx + band_w * 0.16):
                c.create_polygon(
                    [self._rotate(tx, -hw * 0.8), self._rotate(tx + tri * 0.5, hw * 0.15),
                     self._rotate(tx - tri * 0.5, hw * 0.15)],
                    fill=c2, outline='', tags='cig')
        elif style == 'silver':       # 亮银金属环标
            self._rect(x0, -hw, x1, hw, fill=c1, outline='', tags='cig')
            c.create_line(self._rotate(x0, -hw * 0.4), self._rotate(x1, -hw * 0.4),
                          fill='#ffffff', width=1, tags='cig')
            c.create_line(self._rotate(x0, hw * 0.4), self._rotate(x1, hw * 0.4),
                          fill='#7a7a80', width=1, tags='cig')
        elif style == 'led':          # LED 呼吸灯环（赛博款）
            self._draw_led_band(band_cx, band_w, hw)

    def _draw_led_band(self, band_cx, band_w, hw):
        c = self.canvas
        cyc = self._breath  # 0~1 呼吸
        col = mix_color(self.brand['band_colors'][0], self.brand['band_colors'][1], cyc)
        x0 = band_cx - band_w / 2
        x1 = band_cx + band_w / 2
        self._rect(x0, -hw, x1, hw, fill='#6b6f78', outline='', tags='cig')
        px, py = self._rotate(band_cx, 0)
        for r, cc, st in ((hw * 2.2, col, 'gray25'), (hw * 1.5, col, 'gray50'),
                          (hw * 1.05, col, 'gray75'), (hw * 0.7, lighten(col, 0.4), '')):
            kw = dict(fill=cc, outline='', tags='cig')
            if st:
                kw['stipple'] = st
            c.create_oval(px - r, py - r, px + r, py + r, **kw)
        c.create_line(self._rotate(x0, 0), self._rotate(x1, 0), fill='#2a2d33', width=1, tags='cig')

    def _draw_ball(self, left, flen, hw, b):
        c = self.canvas
        bx = left + flen * 0.62
        r = max(2.0, hw * 0.34 * (1.0 + self.ball_anim * 1.6))
        px, py = self._rotate(bx, 0)
        col = lighten(b['ball_color'], 0.35) if self.ball_popped else b['ball_color']
        if self.ball_popped:
            c.create_oval(px - r * 1.9, py - r * 1.9, px + r * 1.9, py + r * 1.9,
                          fill=b['smoke_aroma'] or b['ball_color'], outline='',
                          stipple='gray25', tags='cig')
        c.create_oval(px - r, py - r, px + r, py + r, fill=col, outline='#ffffff',
                      width=1, tags='cig')

    def _draw_ember(self, right, hw, b):
        c = self.canvas
        s = self.scale
        e = clamp(self.ember * (0.5 + 0.5 * self.ember_boost), 0.0, 1.0)
        ex, ey = self._rotate(right, 0)
        if not self.burning:
            c.create_oval(ex - hw * 0.5, ey - hw * 0.5, ex + hw * 0.5, ey + hw * 0.5,
                          fill='#3a3a3a', outline='', tags='cig')
            return
        layers = [
            (hw * 2.7, b['ember_glow'], 'gray25'),
            (hw * 1.8, b['ember_color'], 'gray50'),
            (hw * 1.1, mix_color(b['ember_color'], '#ffffff', 0.55), 'gray75'),
            (hw * 0.55, '#fff6dc', ''),
        ]
        for r, cc, st in layers:
            rr = r * (0.5 + 0.5 * e)
            kw = dict(fill=cc, outline='', tags='cig')
            if st:
                kw['stipple'] = st
            c.create_oval(ex - rr, ey - rr, ex + rr, ey + rr, **kw)
        if b['cyber']:
            for i in range(4):
                rr = hw * (0.4 + i * 0.5)
                c.create_oval(ex - rr, ey - rr, ex + rr, ey + rr,
                              outline=mix_color(b['ember_color'], b['ember_glow'], i / 4),
                              width=1, tags='cig')

    # ------------------------------------------------------------------
    # 粒子渲染
    # ------------------------------------------------------------------
    def _spawn_smoke(self, count, dense=False, pos=None):
        b = self.brand
        flen, paper, ash, total, left = self._segments()
        right = left + total
        hw = self._girth_width() / 2.0
        ox, oy = pos if pos else self._rotate(right, -hw * 0.3)
        for _ in range(count):
            ang = random.uniform(math.pi * 1.25, math.pi * 1.75)  # 大致向上（225°~315°）
            spd = random.uniform(30, 70) if not dense else random.uniform(45, 110)
            vx = math.cos(ang) * spd + random.uniform(-14, 14)
            vy = math.sin(ang) * spd - random.uniform(10, 40)
            r = random.uniform(3, 7) * self.scale
            life = random.uniform(1.4, 2.6)
            if b['cyber']:
                t = random.random()
                color = mix_color('#b57bff', '#39e0ff', t)
            elif b['smoke_aroma'] and self.ball_popped:
                t = random.random()
                color = mix_color(b['smoke_color'], b['smoke_aroma'], 0.25 + 0.45 * t)
            else:
                color = mix_color(b['smoke_color'], '#ffffff', random.uniform(0.0, 0.12))
            p = SmokeParticle(ox + random.uniform(-3, 3), oy + random.uniform(-3, 3),
                              vx, vy, r, color, life)
            p.id = self.canvas.create_oval(ox - r, oy - r, ox + r, oy + r,
                                           fill=color, outline='', stipple='gray75')
            self.smokes.append(p)

    def _spawn_ash(self, count):
        flen, paper, ash, total, left = self._segments()
        hw = self._girth_width() / 2.0
        for i in range(count):
            fx = left + total - self.ash_len * (i + 0.5) / count
            ox, oy = self._rotate(fx, hw * 0.8)
            p = AshParticle(ox, oy, random.uniform(-40, 40), random.uniform(-30, 10),
                            random.uniform(2, 4.5) * self.scale)
            p.id = self.canvas.create_oval(ox - p.size, oy - p.size, ox + p.size, oy + p.size,
                                           fill='#bdbdc2', outline='')
            self.ashs.append(p)

    def _spawn_ring(self):
        flen, paper, ash, total, left = self._segments()
        right = left + total
        ox, oy = self._rotate(right, -self._girth_width())
        r = SmokeRing(ox, oy, 6 * self.scale, random.uniform(16, 26) * self.scale,
                      random.uniform(-26, -16), random.uniform(1.2, 1.8), max(2, int(3 * self.scale)))
        r.id = self.canvas.create_oval(ox - r.r, oy - r.r, ox + r.r, oy + r.r,
                                       outline='#d8d8dc', width=r.width, stipple='gray50')
        self.rings.append(r)

    def _update_particles(self, dt):
        for p in self.smokes[:]:
            p.update(dt)
            if not p.alive:
                self.canvas.delete(p.id)
                self.smokes.remove(p)
                continue
            self.canvas.coords(p.id, p.x - p.r, p.y - p.r, p.x + p.r, p.y + p.r)
            self.canvas.itemconfig(p.id, stipple=stipple_for(1.0 - p.age / p.life))
        for p in self.ashs[:]:
            p.update(dt)
            bottom = self.canvas_h - 20
            if p.y >= bottom or not p.alive:
                if p.y >= bottom:
                    self.ashtray.add_ash(0.4)
                self.canvas.delete(p.id)
                self.ashs.remove(p)
                continue
            self.canvas.coords(p.id, p.x - p.size, p.y - p.size, p.x + p.size, p.y + p.size)
        for r in self.rings[:]:
            r.update(dt)
            if not r.alive:
                self.canvas.delete(r.id)
                self.rings.remove(r)
                continue
            frac = 1.0 - r.age / r.life
            self.canvas.coords(r.id, r.x - r.r, r.y - r.r, r.x + r.r, r.y + r.r)
            self.canvas.itemconfig(r.id, stipple=stipple_for(frac),
                                   width=max(1, int(r.width * frac)))
        if self.flick_anim > 0:
            self.flick_anim = max(0.0, self.flick_anim - dt * 3.0)
        if self.ball_anim > 0:
            self.ball_anim = max(0.0, self.ball_anim - dt * 4.0)
        if self.ember_boost > 0:
            self.ember_boost = max(0.0, self.ember_boost - dt * 3.2)

    # ------------------------------------------------------------------
    # 行为
    # ------------------------------------------------------------------
    def _start_new_cigarette(self, count_puff=True):
        self.remaining = 1.0
        self.ash_len = 0.0
        self.ball_popped = False
        self.ball_anim = 0.0
        self.burning = True
        self.ember = random.uniform(0.5, 0.7)
        self.ember_boost = 1.0
        self.deep_puffing = False
        if count_puff:
            self.today_count += 1
            self.stats[self.today_key] = self.today_count
            _stats_save(self.stats)
        beep(980, 30)

    def take_puff(self):
        """单击吸一口。"""
        if not self.burning or self.dragging:
            return
        self.ember_boost = 1.0
        self.remaining = clamp(self.remaining - 0.045, 0.0, 1.0)
        self.ash_len += 5.0 * self.scale
        self._spawn_smoke(random.randint(8, 14))
        beep(1400, 25)
        if self.remaining <= 0.001:
            self._burn_out()

    def _begin_deep_puff(self):
        self.deep_puffing = True
        beep(1100, 30)

    def _end_deep_puff(self):
        if not self.deep_puffing:
            return
        self.deep_puffing = False
        self.ember_boost = 1.0
        self.remaining = clamp(self.remaining - 0.09, 0.0, 1.0)
        self._spawn_smoke(random.randint(26, 40), dense=True)
        if random.random() < 0.3:
            self._spawn_ring()
        beep(900, 40)
        if self.remaining <= 0.001:
            self._burn_out()

    def _deep_tick(self, dt):
        if not self.deep_puffing:
            return
        self.ember_boost = 0.6 + 0.4 * math.sin(time.time() * 22)
        self.ash_len += 10.0 * self.scale * dt
        self.remaining = clamp(self.remaining - 0.06 * dt, 0.0, 1.0)
        if random.random() < 0.5:
            self._spawn_smoke(1)
        if self.remaining <= 0.001:
            self._burn_out()

    def flick_ash(self):
        """双击弹烟灰：下压动画 + 烟灰段断裂下落。"""
        if self.ash_len <= 1:
            beep(700, 20)
            return
        self.flick_anim = 1.0
        n = int(clamp(self.ash_len / 3.0, 4, 26))
        self._spawn_ash(n)
        self.ash_len = 0.0
        beep(620, 35)

    def pop_ball(self):
        """捏爆珠。"""
        if self.ball_popped:
            return
        b = self.brand
        if not b['smoke_aroma']:
            return
        self.ball_popped = True
        self.ball_anim = 1.0
        beep(1800, 45)
        beep(2400, 30)

    def _burn_out(self):
        """燃尽：火星熄灭，冒最后一缕烟，随后自动点新烟。"""
        if not self.burning:
            return
        self.burning = False
        self.remaining = 0.0
        self._spawn_smoke(random.randint(4, 7))
        self.root.after(1600, self._start_new_cigarette)

    def stub_out(self):
        """掐灭重来：向烟灰缸按压熄灭的动效。"""
        if self.stub_anim is not None:
            return
        self.deep_puffing = False
        self.burning = False
        self._spawn_smoke(3)
        self.stub_anim = 0.0
        self._animate_stub()

    def _animate_stub(self):
        if self.stub_anim is None:
            return
        self.stub_anim += 0.06
        self.stub_off = math.sin(min(self.stub_anim, 1.0) * math.pi) * 30.0
        self.ember = max(0.0, self.ember - 0.1)
        if self.stub_anim < 1.0:
            self.root.after(24, self._animate_stub)
        else:
            self.ashtray.add_butt()
            self.stub_off = 0.0
            self.stub_anim = None
            self._start_new_cigarette()

    def switch_brand(self, key):
        if key == self.brand_key:
            return
        self.brand_key = key
        self._start_new_cigarette(count_puff=True)
        beep(760, 40)

    def toggle_ashtray(self):
        self.show_ashtray = not self.show_ashtray
        if self.show_ashtray:
            self.ashtray.win.deiconify()
        else:
            self.ashtray.win.withdraw()

    def toggle_auto_burn(self):
        self.auto_burn = not self.auto_burn

    # ------------------------------------------------------------------
    # 事件
    # ------------------------------------------------------------------
    def _bind_events(self):
        c = self.canvas
        c.bind('<Button-1>', self.on_press)
        c.bind('<B1-Motion>', self.on_drag)
        c.bind('<ButtonRelease-1>', self.on_release)
        c.bind('<Double-Button-1>', self.on_double)
        c.bind('<Motion>', self.on_motion)
        c.bind('<Button-3>', self.on_menu)
        c.bind('<MouseWheel>', self.on_wheel)
        c.bind('<Button-4>', lambda e: self.on_wheel(e, delta=120))
        c.bind('<Button-5>', lambda e: self.on_wheel(e, delta=-120))

    def _hit_test(self, event):
        lx, ly = self._local_point(event.x, event.y)
        flen, paper, ash, total, left = self._segments()
        hw = self._girth_width() / 2.0
        on_cig = (left <= lx <= left + total) and (-hw - 3 <= ly <= hw + 3)
        on_ball = False
        b = self.brand
        if b['smoke_aroma']:
            bx = left + flen * 0.62
            by = 0
            r = max(2.0, hw * 0.34) + 6
            on_ball = (lx - bx) ** 2 + (ly - by) ** 2 <= r * r
        return on_cig, on_ball

    def on_press(self, event):
        self.pressed = True
        self.dragging = False
        self.just_double = False
        self.press_x, self.press_y = event.x, event.y
        self.press_root = (event.x_root, event.y_root)
        self.win_origin = (self.root.winfo_x(), self.root.winfo_y())
        self.on_cig, self.on_ball = self._hit_test(event)
        if self.deep_after:
            self.root.after_cancel(self.deep_after)
        self.deep_after = self.root.after(550, self._on_deep_trigger)

    def _on_deep_trigger(self):
        if self.pressed and self.on_cig and not self.dragging:
            self._begin_deep_puff()

    def on_drag(self, event):
        if not self.pressed:
            return
        dx = event.x_root - self.press_root[0]
        dy = event.y_root - self.press_root[1]
        if not self.dragging and (dx * dx + dy * dy) > 36:
            self.dragging = True
            if self.click_after:
                self.root.after_cancel(self.click_after)
                self.click_after = None
            if self.deep_after:
                self.root.after_cancel(self.deep_after)
                self.deep_after = None
        if self.dragging:
            nx = self.win_origin[0] + dx
            ny = self.win_origin[1] + dy
            self.root.geometry('+%d+%d' % (nx, ny))

    def on_release(self, event):
        if not self.pressed:
            return
        self.pressed = False
        if self.deep_after:
            self.root.after_cancel(self.deep_after)
            self.deep_after = None
        if self.dragging:
            self.dragging = False
            return
        if self.just_double:
            self.just_double = False
            return
        if self.deep_puffing:
            self._end_deep_puff()
            return
        if not self.on_cig:
            return
        if self.on_ball and not self.ball_popped:
            self.pop_ball()
            return
        if self.click_after:
            self.root.after_cancel(self.click_after)
        self.click_after = self.root.after(260, self._do_click)

    def _do_click(self):
        self.click_after = None
        self.take_puff()

    def on_double(self, event):
        self.just_double = True
        if self.click_after:
            self.root.after_cancel(self.click_after)
            self.click_after = None
        on_cig, on_ball = self._hit_test(event)
        if on_cig:
            self.flick_ash()

    def on_motion(self, event):
        """鼠标划过烟雾：给附近粒子施加横向风力。"""
        if self.pressed or self.dragging:
            return
        if self.last_mouse is None:
            self.last_mouse = (event.x, event.y)
            return
        lx, ly = self.last_mouse
        dx = event.x - lx
        dy = event.y - ly
        self.last_mouse = (event.x, event.y)
        if dx * dx + dy * dy < 1:
            return
        force = clamp(math.hypot(dx, dy) * 4.0, 0, 160)
        for p in self.smokes:
            ddx = p.x - event.x
            ddy = p.y - event.y
            dist2 = ddx * ddx + ddy * ddy
            if dist2 < 70 * 70:
                d = math.sqrt(dist2) + 1.0
                influence = force / d
                p.vx += (dx / (abs(dx) + 1)) * influence * 0.6
                p.vy += (dy / (abs(dy) + 1)) * influence * 0.3

    def on_wheel(self, event, delta=None):
        if delta is None:
            delta = event.delta
        ctrl = bool(event.state & 0x0004)   # Control 键
        step = 1 if delta > 0 else -1
        if ctrl:
            self.scale = clamp(self.scale * (1.08 if step > 0 else 0.925), 0.45, 2.2)
        else:
            self.angle = clamp(self.angle + step * 3, -60, 60)

    # ------------------------------------------------------------------
    # 菜单
    # ------------------------------------------------------------------
    def _build_menu(self):
        m = tk.Menu(self.root, tearoff=0)
        brand_menu = tk.Menu(m, tearoff=0)
        for g in GROUP_ORDER:
            sub = tk.Menu(brand_menu, tearoff=0)
            for key in BRAND_ORDER:
                if BRANDS[key]['group'] != g:
                    continue
                label = BRANDS[key]['name']
                if key == self.brand_key:
                    label = '✔ ' + label
                sub.add_command(label=label,
                                command=lambda k=key: self.switch_brand(k))
            brand_menu.add_cascade(label=GROUP_LABELS[g], menu=sub)
        m.add_cascade(label='切换香烟品牌', menu=brand_menu)
        m.add_separator()
        m.add_command(label='点一根新的', command=lambda: self._start_new_cigarette())
        m.add_command(label='掐灭重来', command=self.stub_out)
        m.add_separator()
        m.add_checkbutton(label='显示桌面烟灰缸', command=self.toggle_ashtray,
                          variable=tk.BooleanVar(value=self.show_ashtray))
        m.add_checkbutton(label='自动燃尽（无人也慢慢燃）', command=self.toggle_auto_burn,
                          variable=tk.BooleanVar(value=self.auto_burn))
        m.add_separator()
        m.add_command(label='今日赛博抽烟统计：已抽 %d 根' % self.today_count,
                      state='disabled')
        m.add_command(label='关于品牌库：%d 款' % len(BRANDS), state='disabled')
        m.add_separator()
        m.add_command(label='退出程序', command=self.quit)
        return m

    def on_menu(self, event):
        self.menu = self._build_menu()
        try:
            self.menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.menu.grab_release()

    # ------------------------------------------------------------------
    # 主循环
    # ------------------------------------------------------------------
    def _tick(self):
        now = time.time()
        dt = min(0.05, now - self._last_tick)
        self._last_tick = now

        self._breath = 0.5 + 0.5 * math.sin(now * 2.2)
        if self.burning and not self.deep_puffing:
            self.ember = clamp(0.5 + 0.08 * math.sin(now * 3.1) + 0.04 * math.sin(now * 7.3),
                               0.2, 1.0)

        if self.deep_puffing:
            self._deep_tick(dt)

        if self.auto_burn and self.burning and not self.deep_puffing:
            self.ash_len += 3.0 * self.scale * dt
            self.remaining = clamp(self.remaining - 0.012 * dt, 0.0, 1.0)
            if random.random() < 0.12:
                self._spawn_smoke(1)
            if self.ash_len > 40 * self.scale:
                n = int(clamp(self.ash_len / 3.0, 4, 20))
                self._spawn_ash(n)
                self.ashtray.add_ash(1.0)
                self.ash_len = 0.0
            if self.remaining <= 0.001:
                self._burn_out()

        self.flick_off = math.sin(self.flick_anim * math.pi) * 1.6 if self.flick_anim > 0 else 0.0

        self._update_particles(dt)
        self._draw_cigarette()
        self.root.after(TICK_MS, self._tick)

    def quit(self):
        _stats_save(self.stats)
        try:
            self.ashtray.win.destroy()
        except Exception:
            pass
        self.root.destroy()


def main():
    root = tk.Tk()
    root.title('Cyber Cigarette')
    try:
        app = CyberCigApp(root)
    except Exception as e:
        try:
            import traceback
            traceback.print_exc()
        except Exception:
            pass
        try:
            root.destroy()
        except Exception:
            pass
        print('启动失败：', e)
        sys.exit(1)
    root.mainloop()


if __name__ == '__main__':
    main()
