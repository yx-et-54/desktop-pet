"""桌宠：一个常驻桌面的透明小窗口，双击说话，调用任意 OpenAI 兼容接口。

用法：
    1. 复制 config.example.json 为 config.json，填好 base_url / model / api_key
    2. 双击 pet.exe（或 python pet.py）运行
    3. 双击角色输入问题，回答显示在上方气泡里
    4. 右键可退出
"""

import json
import sys
import threading
from pathlib import Path

import requests
from PyQt5.QtCore import Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QBrush, QColor, QFont, QLinearGradient, QPainter, QPen, QPixmap
from PyQt5.QtWidgets import QAction, QApplication, QInputDialog, QLineEdit, QMenu, QWidget

W, H = 210, 250


def app_dir():
    """打包成 exe 后取 exe 所在目录，否则取脚本目录。"""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


CFG_PATH = app_dir() / "config.json"


class Pet(QWidget):
    reply_ready = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.resize(W, H)

        self.msg = ""
        self.busy = False
        self.blink = False
        self.drag_offset = None
        self.cfg = self.load_cfg()

        img = app_dir() / "pet.png"
        self.pet_img = QPixmap(str(img)) if img.exists() else None

        self.reply_ready.connect(self.on_reply)

        timer = QTimer(self)
        timer.timeout.connect(self.toggle_blink)
        timer.start(3800)

        self.move_to_corner()

    # ---------- 配置 ----------
    def load_cfg(self):
        if not CFG_PATH.exists():
            self.msg = "缺少 config.json"
            return None
        try:
            cfg = json.loads(CFG_PATH.read_text(encoding="utf-8"))
            if not cfg.get("api_key") or not cfg.get("base_url") or not cfg.get("model"):
                self.msg = "config.json 少了必填项"
                return None
            return cfg
        except Exception as e:
            self.msg = "配置读取失败：" + str(e)[:40]
            return None

    def move_to_corner(self):
        screen = QApplication.primaryScreen().availableGeometry()
        self.move(screen.right() - W - 40, screen.bottom() - H - 40)

    # ---------- 绘制 ----------
    def toggle_blink(self):
        self.blink = not self.blink
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        # 气泡
        if self.msg:
            bubble = self.rect().adjusted(8, 8, -8, -120)
            p.setPen(QPen(QColor(210, 216, 224), 1))
            p.setBrush(QBrush(QColor(255, 255, 255, 240)))
            p.drawRoundedRect(bubble, 12, 12)

            p.setFont(QFont("Microsoft YaHei", 9))
            p.setPen(QColor(31, 35, 40))
            p.drawText(bubble.adjusted(10, 8, -10, -8), Qt.TextWordWrap | Qt.AlignLeft | Qt.AlignTop, self.msg)

        body = self.rect().adjusted(30, 120, -30, -10)
        if self.pet_img is not None:
            scaled = self.pet_img.scaled(body.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
            x = body.left() + (body.width() - scaled.width()) // 2
            y = body.top() + (body.height() - scaled.height()) // 2
            p.drawPixmap(x, y, scaled)
            return

        # 默认角色：一个圆滚滚的小家伙
        grad = QLinearGradient(body.left(), body.top(), body.right(), body.bottom())
        grad.setColorAt(0.0, QColor(126, 200, 255))
        grad.setColorAt(1.0, QColor(74, 144, 226))
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(grad))
        p.drawEllipse(body)

        # 高光
        p.setBrush(QBrush(QColor(255, 255, 255, 60)))
        p.drawEllipse(body.left() + 18, body.top() + 12, body.width() // 3, body.height() // 4)

        cx = body.center().x()
        cy = body.center().y()
        eye_y = cy - 8

        if self.blink:
            p.setPen(QPen(QColor(31, 35, 40), 3))
            p.drawLine(cx - 26, eye_y, cx - 10, eye_y)
            p.drawLine(cx + 10, eye_y, cx + 26, eye_y)
        else:
            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(QColor(31, 35, 40)))
            p.drawEllipse(cx - 24, eye_y - 7, 14, 14)
            p.drawEllipse(cx + 10, eye_y - 7, 14, 14)
            p.setBrush(QBrush(QColor(255, 255, 255)))
            p.drawEllipse(cx - 21, eye_y - 4, 5, 5)
            p.drawEllipse(cx + 13, eye_y - 4, 5, 5)

        # 腮红
        p.setBrush(QBrush(QColor(255, 150, 150, 90)))
        p.drawEllipse(cx - 40, eye_y + 12, 16, 9)
        p.drawEllipse(cx + 24, eye_y + 12, 16, 9)

        # 嘴巴
        p.setPen(QPen(QColor(31, 35, 40), 2))
        p.setBrush(Qt.NoBrush)
        p.drawArc(cx - 9, cy + 8, 18, 14, 200 * 16, 140 * 16)

    # ---------- 交互 ----------
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.drag_offset = event.globalPos() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if self.drag_offset is not None and event.buttons() & Qt.LeftButton:
            self.move(event.globalPos() - self.drag_offset)
            event.accept()

    def mouseReleaseEvent(self, event):
        self.drag_offset = None

    def mouseDoubleClickEvent(self, event):
        self.ask()

    def contextMenuEvent(self, event):
        menu = QMenu(self)
        talk = QAction("说句话", self)
        talk.triggered.connect(self.ask)
        menu.addAction(talk)
        menu.addSeparator()
        quit_action = QAction("退出", self)
        quit_action.triggered.connect(QApplication.quit)
        menu.addAction(quit_action)
        menu.exec_(event.globalPos())

    # ---------- 对话 ----------
    def ask(self):
        if self.cfg is None:
            self.msg = "先配置 config.json"
            self.update()
            return
        if self.busy:
            return
        text, ok = QInputDialog.getText(self, "和我说话", "你想说什么：", QLineEdit.Normal, "")
        if not ok or not text.strip():
            return
        self.msg = "想想…"
        self.busy = True
        self.update()
        threading.Thread(target=self.worker, args=(text.strip(),), daemon=True).start()

    def worker(self, question):
        try:
            url = self.cfg["base_url"].rstrip("/") + "/chat/completions"
            payload = {
                "model": self.cfg["model"],
                "messages": [
                    {"role": "system", "content": "你是一只桌面小宠物，用中文回答，口语化，尽量控制在 40 个字以内。"},
                    {"role": "user", "content": question},
                ],
                "temperature": 0.8,
                "max_tokens": 200,
            }
            headers = {
                "Content-Type": "application/json",
                "Authorization": "Bearer " + self.cfg["api_key"],
            }
            resp = requests.post(url, json=payload, headers=headers, timeout=60)
            if resp.status_code != 200:
                self.reply_ready.emit("接口返回 %d" % resp.status_code)
                return
            data = resp.json()
            answer = data["choices"][0]["message"]["content"].strip()
            self.reply_ready.emit(answer[:120])
        except Exception as e:
            self.reply_ready.emit("出错了：" + str(e)[:50])

    def on_reply(self, text):
        self.msg = text
        self.busy = False
        self.update()


def main():
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(True)
    pet = Pet()
    pet.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()