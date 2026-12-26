"""A compact, live view of real worker events and committed output."""

import math
import time
from pathlib import Path

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import QDialog, QGridLayout, QHBoxLayout, QLabel, QProgressBar, QPushButton, QSizePolicy, QTextBrowser, QVBoxLayout
from utils.translation_logger import get_translation_logger
from ui.theme import style_button


def _failure_hint(state):
    service = state.get("service")
    if state.get("timed_out"):
        alternative = ("Bing（无需密钥）" if service == "silicon"
                       else "硅基流动（需 API Key）")
        hint = ('在“引擎配置”中测试连接，成功后继续翻译。\n'
                f'若仍超时，可改用{alternative}。')
        if state.get("completed"):
            hint += '\n原配置可从断点继续，换引擎会重新翻译。'
        return hint
    if service in ("bing", "google"):
        return '可在“引擎配置”中点击“测试连接”，试译成功后点击“继续翻译”。'
    return '可在“引擎配置”中检查或切换翻译引擎，点击“测试连接”确认可用后重试。'


class TranslationProgressDialog(QDialog):
    def __init__(self, window):
        super().__init__(window, Qt.WindowType.Tool)
        self.setWindowTitle("翻译进度详情")
        self.resize(400, 500)
        self.setMinimumSize(380, 430)
        self.window = window
        self.logger = get_translation_logger()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 18)
        layout.setSpacing(12)
        self.stage = QLabel()
        self.stage.setObjectName("dialogTitle")
        self.stage.setWordWrap(True)
        self.stage.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        layout.addWidget(self.stage)
        self.filename = QLabel()
        self.filename.setObjectName("muted")
        self.filename.setWordWrap(True)
        self.filename.setTextFormat(Qt.TextFormat.PlainText)
        self.filename.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        layout.addWidget(self.filename)
        self.progress = QProgressBar()
        self.progress.setObjectName("translationProgress")
        self.progress.setMinimumHeight(26)
        layout.addWidget(self.progress)
        grid = QGridLayout()
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(8)
        grid.setColumnStretch(1, 1)
        self.values = {}
        for row, (key, caption) in enumerate((("pages", "已保存页面"), ("current", "当前页面"),
                                             ("paragraphs", "段落处理"), ("elapsed", "已用时间"), ("waiting", "距最近进展"))):
            label = QLabel(caption)
            label.setObjectName("muted")
            value = QLabel()
            value.setWordWrap(True)
            value.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
            self.values[key] = value
            grid.addWidget(label, row, 0)
            grid.addWidget(value, row, 1)
        layout.addLayout(grid)
        self.notice = QLabel()
        self.notice.setObjectName("muted")
        self.notice.setWordWrap(True)
        self.notice.setTextFormat(Qt.TextFormat.PlainText)
        self.notice.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        layout.addWidget(self.notice)
        self.failure_hint = QLabel()
        self.failure_hint.setTextFormat(Qt.TextFormat.PlainText)
        self.failure_hint.setWordWrap(True)
        self.failure_hint.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        layout.addWidget(self.failure_hint)
        self.events = QTextBrowser()
        self.events.setMinimumHeight(100)
        self.events.setReadOnly(True)
        layout.addWidget(self.events, 1)
        footer = QHBoxLayout()
        self.stop_button = QPushButton("停止并保留")
        style_button(self.stop_button)
        self.stop_button.clicked.connect(self.stop_translation)
        footer.addWidget(self.stop_button)
        self.resume_button = QPushButton("继续翻译")
        style_button(self.resume_button, primary=True)
        self.resume_button.clicked.connect(self.resume_translation)
        footer.addWidget(self.resume_button)
        self.engine_button = QPushButton("引擎配置")
        style_button(self.engine_button)
        self.engine_button.clicked.connect(self.open_engine_settings)
        footer.addWidget(self.engine_button)
        footer.addStretch()
        self.close_button = QPushButton("关闭")
        style_button(self.close_button)
        self.close_button.clicked.connect(self.close)
        footer.addWidget(self.close_button)
        layout.addLayout(footer)
        self.timer = QTimer(self)
        self.timer.setInterval(500)
        self.timer.timeout.connect(self.refresh)
        self.logger.state_updated.connect(self.refresh)
        self.refresh()

    def refresh(self, state=None):
        state = self.logger.get_state()
        running = state.get("status") == "running"
        completed, total = state.get("completed", 0), state.get("total", 0)
        self.stage.setText(state.get("stage", "尚未开始翻译"))
        self.filename.setText(Path(state.get("file", "")).name or "导入 PDF 后将显示实时进度")
        self.progress.setRange(0, total or 1)
        self.progress.setValue(completed)
        self.progress.setFormat(f"{completed} / {total} 页已保存" if total else "等待文档信息")
        self.values["pages"].setText(f"{completed} / {total}" if total else "—")
        self.values["current"].setText(f"第 {state['page']} 页 / 共 {state.get('document_pages', total)} 页" if state.get("page") else "—")
        self.values["paragraphs"].setText(f"已处理 {state.get('finished', 0)} · 进行中 {state.get('active', 0)}")
        elapsed = int(state.get("elapsed", 0))
        self.values["elapsed"].setText(f"{elapsed // 60} 分 {elapsed % 60:02d} 秒")
        waiting = int(max(0, time.monotonic() - state.get("last_activity", time.monotonic()))) if running else 0
        self.values["waiting"].setText(f"{waiting} 秒" if running else "—")
        message = state.get("message", "")
        notice = message or ("已完成的页面会立即保存并显示。尚未翻译的页面暂时保留原文。" if running else
                             "所有选定页面已完成，可导出 PDF。" if state.get("status") == "completed" else "完成的页面会保留；进度按实际保存的页面计算。")
        if running and state.get("retry_at"):
            remaining = max(0, math.ceil(state["retry_at"] - time.monotonic()))
            countdown = f"{remaining} 秒后自动重试" if remaining else "正在自动重试"
            notice = f"{state['retry_reason']}，{countdown}（{state['retry_number']}/{state['retry_limit']}）。"
        # Keep lengthy service errors in the scrollable event log and tooltip.
        self.notice.setText(notice[:100] + "…" if len(notice) > 100 else notice)
        self.notice.setToolTip(notice)
        failed = state.get("status") in ("partial", "failed") and bool(message) and not message.startswith("翻译已停止")
        if failed:
            self.failure_hint.setText(_failure_hint(state))
        self.failure_hint.setVisible(failed)
        self.engine_button.setVisible(failed)
        lines = [line for line in self.logger.get_all_logs() if any(token in line for token in ("[阶段开始]", "[PROGRESS]", "[ERROR]", "[WARN]"))][-8:]
        text = "\n".join(lines)
        if self.events.toPlainText() != text:
            self.events.setPlainText(text)
            self.events.verticalScrollBar().setValue(self.events.verticalScrollBar().maximum())
        current_file = str(Path(self.window.current_file).resolve()) if self.window.current_file else ""
        same_file = current_file == str(Path(state.get("file", "")).resolve())
        self.stop_button.setVisible(running and same_file and self.window.translation_manager.is_translating())
        self.resume_button.setVisible(state.get("status") in ("partial", "failed"))
        self.resume_button.setEnabled(same_file and not self.window.translation_manager.is_translating())
        layout = self.layout()
        layout.invalidate()
        layout.activate()
        # Account for wrapped labels while keeping the event log scrollable.
        height = layout.totalHeightForWidth(self.width())
        log_extra = max(0, self.events.sizeHint().height() - self.events.minimumHeight())
        self.setMinimumHeight(max(430, height - log_extra))

    def stop_translation(self):
        self.stop_button.setEnabled(False)
        self.window.translation_manager.stop_current_translation()
        self.stop_button.setEnabled(True)
        self.window.progress_bar.hide()
        self.window.progress_percent.hide()
        self.window.status_label.set_status("翻译已停止 · 已完成页面已保留", "warning")
        self.refresh()

    def resume_translation(self):
        if self.window.current_file:
            self.window.start_translation(self.window.current_file)
        self.refresh()

    def open_engine_settings(self):
        self.hide()
        try:
            self.window.open_config()
        finally:
            self.show()
            self.raise_()

    def showEvent(self, event):
        self.refresh()
        self.timer.start()
        super().showEvent(event)

    def hideEvent(self, event):
        self.timer.stop()
        super().hideEvent(event)
