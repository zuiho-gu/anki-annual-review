"""Anki 年度学习总结插件（Annual Review）。

安装：把本目录放到 Anki 数据目录的 addons21/ 下，或直接将 .ankiaddon 文件
拖入 Anki 主窗口 / 通过「工具 → 插件 → 从文件安装」。
使用：重启 Anki 后，点击「工具 → 年度学习总结…」，选择年份即可。

只读访问 collection 的 revlog / cards 表，不修改任何卡片、牌组或复习记录。
"""

from aqt import gui_hooks, mw

from . import ui


def _add_action() -> None:
    mw.form.menuTools.addAction(ui.make_menu_action())
    export_action, upload_action = ui.make_sync_actions()
    mw.form.menuTools.addAction(export_action)
    mw.form.menuTools.addAction(upload_action)
    mw.form.menuTools.addAction(ui.make_language_action())


try:
    _add_action()
except AttributeError:
    # 极少数启动顺序下主窗口菜单尚未初始化，延后挂载
    gui_hooks.main_window_did_init.append(_add_action)
