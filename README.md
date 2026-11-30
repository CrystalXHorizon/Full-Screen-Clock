# Moment · 全屏桌面时钟

深色、安静、清晰的 Windows 桌面时钟。2.0 使用 Qt 重写整个界面：主窗口、侧边设置、时间编辑、颜色编辑和图片选择统一设计，支持高 DPI。

## 使用

2.1 新增番茄钟与悬浮窗：顶部选择「番茄钟」，点击「番茄钟计划」调整专注、短休息、长休息时长及轮数。默认 25 / 5 / 15 分钟，每 4 轮长休息；每段结束后点击「开始下一段」。重置会清空本次完成轮数。

底部「悬浮窗」切换为可拖动、始终置顶的迷你窗口，支持全部计时模式及暂停 / 继续。右上角箭头返回主窗口，计时状态保持不变。

打开 `Moment-2.2.3.exe` 即可使用，无需安装 Python。

- 顶部切换时钟、正计时、倒计时；倒计时提供 5 / 15 / 25 / 45 分钟预设。
- 右上角设置按钮打开「外观 / 背景 / 文字 / 设置」面板，即时预览并自动保存。
- 外观提供字体、大小、颜色、字重、秒数与日期开关。
- 背景支持纯色、图片、缩放和遮暗；文字支持换行及独立字体、大小和颜色。
- 背景图片等比铺满整个窗口。按 F11 或点击「全屏」时，窗口和背景会贴合屏幕四边，图片超出的部分会裁切。
- 支持窗口置顶、专注模式、全屏、中英文和倒计时完成提示音。
- 时钟手动调整后，点击重置按钮恢复系统时间。

| 快捷键 | 操作 |
| --- | --- |
| Space | 开始 / 暂停计时（编辑文字时保持正常输入） |
| Ctrl+R | 重置计时 / 恢复系统时间 |
| Ctrl+, | 个性化面板 |
| Ctrl+F | 专注模式 |
| F11 | 全屏 |
| Esc | 退出专注、收起面板或退出全屏 |

倒计时需保持程序运行。关闭程序不会保留正在运行的计时任务。

## 窗口内同步歌词

在网易云音乐播放歌曲后，点击 Moment 底部「歌词」，即可在主窗口的时间下方展开或收起玻璃歌词面板。悬浮时钟上的音符可返回主窗口并展开歌词。打开「在线匹配」后，Moment 会使用曲目信息优先查询网易云歌词，失败时尝试 LRCLIB。可关闭在线匹配并通过「LRC」导入当前歌曲的本地歌词。原文下方优先显示匹配的译文，否则显示下一句。

播放信息通过 Windows 全局系统媒体传输控件（GSMTC）读取。网易云部分版本需要在播放器设置中开启「SMTC」或「系统媒体控制」。如果显示「估算」，表示播放器只提供曲目与播放状态，未提供进度。打开歌词窗时已播到一半，或拖动了进度条，可点击「校准」填入播放器当前时间。支持完整时间轴的会话可自动跟随拖动。若需要补全网易云的时间轴，可参照 [Lyricify 兼容说明](https://docs.lyricify.app/lyricify-fusion/app-faq/netease-cloud-music/) 和 [InfLink-rs](https://github.com/apoint123/InfLink-rs)。

## 配置

设置保存在 Windows 用户配置目录 `CrystalXHorizon/Moment/preferences.json` 中，写入采用原子替换。首次启动读取程序旁的旧版 `user_state.json`；旧文件保留。旧背景不可读时使用纯色背景。

通过 `Moment-2.2.3.exe --preview` 查看默认设计，预览模式不会写入配置。已有用户可以在「外观」底部点击「恢复默认外观」应用新版默认样式。

## 开发与构建

Windows、Python 3.12：

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt pyinstaller==6.22.2
.\.venv\Scripts\python.exe clock_app.py --preview
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\scripts\build_client.ps1
```

成品生成到 `dist/Moment-2.2.3.exe`。通过 `-Python` 和 `-OutputDirectory` 指定解释器与输出目录。发布标签触发 Windows 构建和测试。

`scripts/render_preview.py` 渲染实际 Qt 控件，输出主窗口及二级界面的检查图片到 `artifacts/preview`。

## 代码结构

- `clock_core.py`：独立计时模型、配置校验与迁移。
- `qt_widgets.py`：统一控件、样式、时间和颜色窗口。
- `qt_clock.py`：时钟绘制、主窗口和个性化面板。
- `clock_app.py`：启动入口。
- `tests/`：计时逻辑及 Qt 交互回归测试。

项目使用 MIT 许可。依赖说明见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。
