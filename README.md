# 六爻 · 抛币记

离线本地六爻抛币记录小工具，支持 **Linux（GTK 3）** 与 **Windows（免安装绿色版）**。  
每次点击使用操作系统密码学随机源模拟三枚公平硬币，六次成卦；只如实记录原始结果与本卦/变卦，不自动解卦、不联网、无账号。

![六爻 · 抛币记界面预览](docs/preview.png)

## 特点

- **真实随机与可追溯**：基于 Python `secrets`（操作系统随机源）生成每枚硬币结果，首次抛币自动记录本地时间与 UTC 时区偏移。
- **宣纸墨色与器物感**：原生绘制三枚青铜方孔钱与本卦/变卦墨线卦画，动爻（6 老阴、9 老阳）以朱砂印记标注。
- **自动持久化**：每次抛币写入本地 SQLite 后才显示结果，关闭重开可继续未完成的卦象；支持左侧查看历史、单条删除与清空全部（均带二次确认）。
- **一键复制给 AI**：成卦后点击「复制给 AI」，自动整理问题、起卦时间、计分规则、六次原始结果与本卦/变卦文本，粘贴到任意 AI 对话即可排盘解读。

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
