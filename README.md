# 六爻 · 抛币记

本地 GTK 3 小工具。每次点击模拟三枚独立公平硬币，六次成卦；只记录结果，不自动解释、不联网。

## 使用

从 Cinnamon 菜单「其他 → 六爻 · 抛币记」打开，或运行 `~/.local/bin/liuyao`。

1. 填写问题（可留空），点击「抛三枚硬币」。开始后问题锁定。
2. 共点击六次。第一次为最下方初爻，第六次为最上方上爻。
3. 点击「复制给 AI」，粘贴到自己的 AI 对话中。
4. 点击「新起一卦」开始另一条记录。左侧可查看旧记录，未完成记录可继续。

数字面计 2、另一面计 3；6 老阴变阳，7 少阳，8 少阴，9 老阳变阴。每枚硬币使用操作系统随机源生成。界面显示本卦和变卦线条，不计算卦名、干支、纳甲、世应或六亲。

每次抛币成功写入 SQLite 后才显示结果。起卦时间记录首次点击时的本地时间与 UTC 偏移。已完成记录不可重抛或修改；左侧栏支持删除当前记录或清空全部记录（均需二次确认）。新起一卦不会丢失之前的记录。

## 安装与路径

依赖系统 `/usr/bin/python3`、PyGObject、GTK 3。Linux Mint 已有这些依赖。

```sh
python3 install.py
python3 liuyao.py
```

- 源码：本目录。
- 运行副本：`${XDG_DATA_HOME:-~/.local/share}/liuyao/app/`。
- 记录：`${XDG_DATA_HOME:-~/.local/share}/liuyao/records.sqlite3`。
- 命令：`~/.local/bin/liuyao`。
- 菜单入口：`${XDG_DATA_HOME:-~/.local/share}/applications/liuyao.desktop`，不设置 Categories，归入「其他」。

重复安装只更新程序和入口，保留记录。备份时关闭应用，复制 `records.sqlite3`。起卦问题保存在本机用户数据中；复制后由用户自行选择粘贴到哪个 AI。

## 验证

```sh
python3 -m unittest -v test_core.py
xvfb-run -a python3 test_ui.py
xvfb-run -a python3 test_win_ui.py
```

UI 测试使用临时数据库，覆盖六次点击、完整复制、禁止第七次、历史切换、重启恢复和删除/清空，不写入个人记录。

## Windows 版（`.exe`）

Windows 端入口为 `liuyao_win.py`（Python 标准库 Tkinter，与 Linux 版共用 `core.py`），数据保存在 `%LOCALAPPDATA%\liuyao\records.sqlite3`。

- **GitHub Actions 自动构建**：推送至 `main` 分支或手动触发 `Build Windows EXE` 工作流后，可在 Actions 页面的 `liuyao-windows-exe` Artifact 中下载 `liuyao.exe`；推送 `v*` 标签会自动创建 Release 并附带 `liuyao.exe`。
- **本地 Windows 打包**：在 Windows 上安装 Python 3 后双击运行 `build-win.bat`，产物生成在 `dist\liuyao.exe`。
