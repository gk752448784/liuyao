# 指间 · 推步记

离线本地 **六爻 + 小六壬（九宫 / 六宫） + 大六壬 + 称骨算命** 推演与记录小工具，支持 **Linux（GTK 3）**、**Windows（免安装绿色版）** 与 **Android（离线 APK）**。  
只如实记录原始起卦结果、盘面与骨重明细，不联网、无账号，一键复制给任意 AI 解读。

![六爻界面预览](docs/preview.png)

![小六壬九宫界面预览](docs/preview-xlr.png)

![称骨算命界面预览](docs/preview-cg.png)

![大六壬界面预览](docs/preview-dlr.png)

## 特点

- **四模式同台**：顶部一键切换 **六爻**（三枚硬币六次成卦）、**小六壬**（道家九宫 / 传统六宫，支持时间、报数、随机三种起课）、**称骨**（袁天罡称骨表与 51 条完整评语，公历自动转离线农历）与 **大六壬**（天文黄经中气换月将、四方天地盘、四课、九宗门三传与十二天将）。
- **真实随机与离线农历**：基于 Python `secrets`（操作系统加密随机源）生成随机结果；内置 1900–2100 年离线农历表，时间起课零联网依赖。
- **宣纸墨色与器物感**：原生绘制三枚青铜方孔钱、本卦/变卦墨线卦画与九宫/六宫盘面，动爻与末传以朱砂印记标注。
- **自动持久化**：所有记录统一存入本地 SQLite，左侧栏可随时切换历史、继续未完成六爻、单条删除或清空全部（均带二次确认）。
- **一键复制给 AI**：自动整理问题、起卦时间、宫制/计分规则与完整原始结果，避免流派歧义。

## 使用方法

1. 填写「所问事项」（可留空），点击「抛三枚硬币」。首次抛币后问题锁定，防止中途篡改。
2. 共抛六次：第一次为最下方初爻，第六次为最上方上爻。
3. 六次成卦后，点击「复制给 AI」，粘贴到自己的 AI 对话中。
4. 点击「＋ 新起一卦」开始新记录；左侧栏可切换旧记录、继续未完成记录，或通过底部「删除当前 / 清空全部」清理历史。

> 计分规则：字面（数字面）= 2，背面（另一面）= 3；6 为老阴（动，变阳），7 为少阳，8 为少阴，9 为老阳（动，变阴）。程序不内置卦名、干支、纳甲、世应或六亲推演。

## Windows 绿色版使用与打包

Windows 端入口为 `liuyao_win.py`（Python 标准库 Tkinter，与 Linux 版共用 `core.py`），记录保存在 `%LOCALAPPDATA%\liuyao\records.sqlite3`。采用 `--onedir` 绿色文件夹模式打包，启动更快且相比单文件自解压模式大幅减少杀毒软件误报。

- **直接下载绿色版**：前往仓库 [Actions](https://github.com/gk752448784/liuyao/actions) 页面打开最新的 **Build Windows Portable** 构建，下载底部 `liuyao-windows-portable`，解压整个 `liuyao/` 文件夹后双击其中的 `liuyao.exe` 即可运行（发布 `v*` 标签时亦可在 Releases 页面直接下载）。
- **本地 Windows 打包**：安装 Python 3 后双击运行 `build-win.bat`，产物生成在 `dist\liuyao\liuyao.exe`。

## Android 离线版（`.apk`）

安卓工程位于 `android/`，采用极简原生 Android WebView 封装纯离线宣纸松烟墨竖屏界面（**不申请任何联网权限**，数据保存在本机存储，剪贴板走原生 `ClipboardManager` 桥接）。

- **直接下载 APK**：前往仓库 [Actions](https://github.com/gk752448784/liuyao/actions) 页面打开最新的 **Build Android APK** 构建，下载底部 `tuibuji-android-apk` 解压安装 `tuibuji-android.apk` 即可（支持 Android 7.0+）。
- **免安装体验**：直接用手机或电脑浏览器打开 `android/app/src/main/assets/index.html` 也可离线使用。

## Linux 安装与路径

依赖系统 `/usr/bin/python3`、PyGObject、GTK 3（Linux Mint / Ubuntu 默认已含或可通过 `apt` 安装）。

```sh
python3 install.py
~/.local/bin/liuyao
```

也可直接从 Cinnamon 应用菜单「其他 → 六爻 · 抛币记」打开，或不安装直接运行 `python3 liuyao.py`。

- **运行副本**：`${XDG_DATA_HOME:-~/.local/share}/liuyao/app/`
- **数据文件**：`${XDG_DATA_HOME:-~/.local/share}/liuyao/records.sqlite3`
- **命令入口**：`~/.local/bin/liuyao`
- **桌面入口**：`${XDG_DATA_HOME:-~/.local/share}/applications/liuyao.desktop`

重复执行 `python3 install.py` 只更新程序与入口，保留已有记录；备份时关闭应用后复制 `records.sqlite3` 即可。

## 验证

```sh
python3 -m unittest -v test_core.py
xvfb-run -a python3 test_ui.py
xvfb-run -a python3 test_win_ui.py
```

UI 测试使用临时数据库，覆盖六次抛币、复制剪贴板、禁止第七次、历史切换、重启续抛与删除/清空，不写入个人记录。

## 免责声明

本工具仅用于传统易学与历算文化的个人学习、记录与娱乐参考，不构成任何医疗、财务、法律或重大人生决策建议；请理性看待推演结果，相信科学。

## 社区与致谢

本项目已分享至 [LINUX DO](https://linux.do/) 社区，欢迎交流与反馈。
