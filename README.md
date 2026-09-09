# 全屏桌面时钟（Windows）

一款 Windows 桌面时钟应用，支持全屏显示、正倒计时、文字样式自定义，以及极简圆角功能栏。

## V1.1 界面更新

炭黑底色、轻字重大数字和灰色圆角控件，采用 Apple 风格的克制布局。顶部直接选择时钟、正计时、倒计时；背景、文字、语言、隐藏栏和帮助收进底部「•••」菜单。外观面板支持滚动，Windows 原生高 DPI 渲染避免位图放大模糊。

已有配置会继续保留；点击「••• → 恢复极简外观」应用新设计。用 `py -3 clock_app.py --preview` 可以预览默认外观，不覆盖自己的背景和设置。

计时使用单调时钟；颜色、字号、背景缩放与语言均自动保存。配置保存在程序旁的 `user_state.json`（目录需要可写），并兼容旧配置。

## 验证

在有桌面会话和 Tkinter 的 Windows 环境运行：

```powershell
py -3 -m unittest discover -s tests -v
```

## About

- **当前版本**: V1.1
- **技术栈**: Python 3.12+, Tkinter, Pillow
- **构建**: PyInstaller 单文件 exe
- **许可**: MIT
- **项目地址**: [github.com/CrystalXHorizon/Full-Screen-Clock](https://github.com/CrystalXHorizon/Full-Screen-Clock)

## 功能特性

- 实时时钟显示（`HH:MM:SS`）
- `正计时（Count Up）` 与 `倒计时（Count Down）`
- 手动设置显示时间（`HH:MM:SS`）
- 自定义展示文字（支持多行，回车换行）
- 样式面板：
  - 时间字号滑块 + 数字输入
  - 文字字号滑块 + 数字输入
  - 时间字体选择、粗体、投影
  - 描述文字字体选择、粗体
  - RGB 颜色滑块 + 数字输入
- 背景自定义：
  - 可选择背景图或纯色背景
  - 背景缩放滑块（`20%` ~ `300%`）+ 数字输入
- 底部圆角风格功能栏
- 模式状态显示在时间上方
- 功能栏隐藏/显示：
  - 点击 `隐藏栏` 隐藏
  - 隐藏后保留一个箭头按钮用于恢复
- 中/英文界面切换
- 全屏/窗口切换（按钮自动切换文字）
- 状态持久化（自动保存恢复配置）
- 支持打包单文件 `.exe`

## 项目文件

- `clock_app.py`：主程序源码
- `desktop_ui.py`：Windows DPI 设置与圆角交互控件
- `CHANGELOG.md`：版本记录
- `scripts/build_client.ps1`：打包脚本（客户端输出到 Downloads）

## 运行环境

- Python 3.12+
- Pillow（用于更完整的图片格式支持与高质量缩放）

安装依赖：

```powershell
py -3 -m pip install -r requirements.txt
```

## 源码运行

```powershell
py -3 clock_app.py
```

## 打包 EXE

推荐（输出到 `Downloads`，且不在仓库保留构建垃圾）：

```powershell
.\scripts\build_client.ps1 -Version V1.1
```

## 快捷键

- `H`：帮助
- `B`：选择背景图片
- `C`：选择背景颜色
- `T`：编辑自定义文字
- `L`：选择描述文字颜色
- `F`：打开样式面板
- `M`：切换模式
- `R`：重置计时
- `S`：暂停/继续计时
- `Esc`：退出全屏
- `Q`：退出程序

---

# Desktop Clock (Windows)

A Windows desktop clock app with fullscreen display, timing modes, customizable text styles, and a minimal rounded control bar.

## About

- **Version**: V1.1
- **Stack**: Python 3.12+, Tkinter, Pillow
- **Build**: PyInstaller single-file exe
- **License**: MIT
- **Repository**: [github.com/CrystalXHorizon/Full-Screen-Clock](https://github.com/CrystalXHorizon/Full-Screen-Clock)

## V1.1 update

A charcoal canvas, light-weight adaptive digits and rounded neutral controls inspired by Apple's minimal design. Direct mode selection sits at the top and compact actions at the bottom. The **•••** menu contains background, text, language, help, toolbar visibility and **Restore minimal appearance**. Native Windows DPI awareness prevents bitmap stretching; the appearance panel scrolls and resizes.

Existing preferences are preserved. Run `py -3 clock_app.py --preview` for a fresh, non-persistent preview.

Timers use a monotonic clock. Appearance and language settings are validated and saved atomically to `user_state.json` beside the app; the directory must be writable.

## Features

- Real-time clock display (`HH:MM:SS`)
- `Count Up` and `Count Down` modes
- Set current displayed time manually (`HH:MM:SS`)
- Custom text content (multi-line supported)
- Text style panel:
  - Time font size slider + numeric input
  - Text font size slider + numeric input
  - Time font selection  , bold, shadow
  - Text font selection (9), bold
  - RGB color sliders + numeric inputs
- Background customization:
  - Select image or solid color background
  - Background scale slider (`20%` to `300%`) + numeric input
- Minimal rounded toolbar
- Mode status displayed above the clock
- Toolbar hide/show:
  - Click `隐藏栏` to hide
  - Keep only one arrow button to restore toolbar
- Chinese/English language toggle
- Fullscreen toggle (button text changes with state)
- State persistence (auto-save/restore config)
- Packaged single-file `.exe` support

## Project Files

- `clock_app.py`: main app source code
- `desktop_ui.py`: native DPI setup and reusable rounded controls
- `CHANGELOG.md`: version history
- `scripts/build_client.ps1`: build script (outputs client to Downloads)

## Requirements

- Python 3.12+
- Pillow (for robust image support and scaling)

Install dependencies:

```powershell
py -3 -m pip install -r requirements.txt
```

## Run from Source

```powershell
py -3 clock_app.py
```

## Build EXE

Recommended (outputs to `Downloads` and keeps repo clean):

```powershell
.\scripts\build_client.ps1 -Version V1.1
```

## Shortcuts

- `H`: Help
- `B`: Select background image
- `C`: Select background color
- `T`: Edit custom text
- `L`: Select description text color
- `F`: Open style panel
- `M`: Switch mode
- `R`: Reset timer
- `S`: Pause/Resume timer
- `Esc`: Exit fullscreen
- `Q`: Quit app
