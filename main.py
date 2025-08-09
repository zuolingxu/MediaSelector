import os
import sys
import shutil
import glob
from collections import deque
from typing import Deque, List, Optional, Tuple
import cv2
print("OpenCV version:", cv2.__version__)  # 确认 OpenCV 是否正确导入

from pack import Packer
from PySide6 import QtCore, QtGui, QtWidgets, QtMultimedia, QtMultimediaWidgets
from PySide6.QtGui import QAction, QShortcut

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp"}
VIDEO_EXTS = {".mp4", ".avi", ".mov", ".mkv", ".wmv", ".flv"}

def is_image(path: str) -> bool:
    return os.path.splitext(path)[1].lower() in IMAGE_EXTS


def is_video(path: str) -> bool:
    return os.path.splitext(path)[1].lower() in VIDEO_EXTS


def ensure_dir(path: str):
    os.makedirs(path, exist_ok=True)


def unique_path(dst: str) -> str:
    if not os.path.exists(dst):
        return dst
    base, ext = os.path.splitext(dst)
    i = 1
    while True:
        candidate = f"{base}_{i}{ext}"
        if not os.path.exists(candidate):
            return candidate
        i += 1


class MainWindow(QtWidgets.QMainWindow):
    def __init__(self, packer: Packer, parent=None):
        super().__init__(parent)
        self.ratio = QtWidgets.QApplication.primaryScreen().devicePixelRatio()
        self.setWindowTitle("Dataset Packer Tool")
        self.resize(1000, 600)

        self.packer = packer
        self.op_stack: Deque[Tuple[str, str]] = deque(maxlen=50)  # (src_before, dst_after)
        self.queue: Deque[str] = deque()
        self.total_count: int = 0  # 总数量
        self.current_path: Optional[str] = None
        self.current_is_video: bool = False
        self.is_closing = False  # 添加关闭标志

        # 中央布局：左侧媒体展示，右侧分类按钮
        central = QtWidgets.QWidget(self)
        self.setCentralWidget(central)
        hbox = QtWidgets.QHBoxLayout(central)

        # 左侧媒体展示区
        self.image_label = QtWidgets.QLabel("", self)
        self.image_label.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        self.image_label.setStyleSheet("background: #111; color: #aaa;")
        self.image_label.setText("Loading...")
        # self.image_label.setSizePolicy(QtWidgets.QSizePolicy.Policy.Minimum, QtWidgets.QSizePolicy.Policy.Minimum)
        # self.image_label.setMinimumSize(1080, 640)
        self.image_pixmap: Optional[QtGui.QPixmap] = None

        self.video_widget = QtMultimediaWidgets.QVideoWidget(self)
        self.media_player = QtMultimedia.QMediaPlayer(self)
        self.audio_output = QtMultimedia.QAudioOutput(self)
        self.media_player.setAudioOutput(self.audio_output)
        self.media_player.setVideoOutput(self.video_widget)

        self.stack = QtWidgets.QStackedWidget(self)
        self.stack.addWidget(self.image_label)   # index 0
        self.stack.addWidget(self.video_widget)  # index 1

        hbox.addWidget(self.stack, 1)

        # 右侧按钮列
        right_panel = QtWidgets.QWidget(self)
        right_vbox = QtWidgets.QVBoxLayout(right_panel)
        right_vbox.setContentsMargins(6, 6, 6, 6)
        right_vbox.setSpacing(6)
        self.class_buttons: List[QtWidgets.QPushButton] = []
        for i in range(8):
            btn = QtWidgets.QPushButton(self)
            btn.setEnabled(False)
            btn.clicked.connect(self._make_classify_handler(i))
            btn.setStyleSheet("background-color: #444; color: white; padding: 5px;")
            self.class_buttons.append(btn)
            right_vbox.addWidget(btn)

        # 添加撤销按钮
        self.undo_button = QtWidgets.QPushButton("9：撤销上次分类", self)
        self.undo_button.clicked.connect(self.on_undo)
        self.undo_button.setStyleSheet("background-color: #1976d2; color: white; padding: 5px;")
        right_vbox.addWidget(self.undo_button)

        # 添加删除按钮
        self.delete_button = QtWidgets.QPushButton("0：删除文件", self)
        self.delete_button.clicked.connect(self.delete_current)
        self.delete_button.setStyleSheet("background-color: #d32f2f; color: white; padding: 5px;")
        right_vbox.addWidget(self.delete_button)
        
        # 添加spacer
        right_vbox.addStretch(1)
        
        # 添加数量统计标签
        self.count_label = QtWidgets.QLabel("Current: 0 \nTotal: 0", self)
        self.count_label.setAlignment(QtCore.Qt.AlignmentFlag.AlignLeft)
        self.count_label.setStyleSheet("font-size: 14px; color: white; padding: 8px; background-color: #333;")
        right_vbox.addWidget(self.count_label)
        
        hbox.addWidget(right_panel, 0)

        # 菜单栏
        self._build_menu()

        # 初始化按钮标题
        self.refresh_class_buttons()

        # 首次加载媒体队列
        self.refresh_queue()
        self.show_next()

    # 菜单栏
    def _build_menu(self):
        menubar = self.menuBar()

        menu = menubar.addMenu("操作")

        act_init = QAction("初始化", self)
        act_init.triggered.connect(self.on_initialize)
        menu.addAction(act_init)

        act_pack = QAction("打包", self)
        act_pack.triggered.connect(self.on_pack)
        menu.addAction(act_pack)

        act_undo = QAction("撤销", self)
        act_undo.triggered.connect(self.on_undo)
        menu.addAction(act_undo)

        act_cfg = QAction("修改配置", self)
        act_cfg.triggered.connect(self.on_edit_config)
        menu.addAction(act_cfg)

        act_exit = QAction("退出", self)
        act_exit.triggered.connect(self.close)
        menu.addAction(act_exit)

    # 分类按钮事件工厂
    def _make_classify_handler(self, idx: int):
        def handler():
            self.classify(idx)
        return handler

    # 动态刷新分类按钮文本与可用状态
    def refresh_class_buttons(self):
        classes = getattr(self.packer, "classes", []) or []
        for i in range(8):
            if i < len(classes):
                text = f"{i + 1}：{classes[i]}"
                self.class_buttons[i].setText(text)
                self.class_buttons[i].setEnabled(True)
            else:
                self.class_buttons[i].setText(f"{i + 1}：-")
                self.class_buttons[i].setEnabled(False)

    # 扫描媒体队列
    def refresh_queue(self):
        self.queue.clear()
        profiles = os.path.join(self.packer.root_path, "profiles")
        pic_dir = os.path.join(profiles, "rawPicture")
        vid_dir = os.path.join(profiles, "rawVideo")
        ensure_dir(pic_dir)
        ensure_dir(vid_dir)

        paths: List[str] = []
        for ext in IMAGE_EXTS:
            paths.extend(glob.glob(os.path.join(pic_dir, f"*{ext}")))
        for ext in VIDEO_EXTS:
            paths.extend(glob.glob(os.path.join(vid_dir, f"*{ext}")))

        # 无需特定顺序，简单按名称排序
        paths.sort()
        self.queue.extend(paths)
        self.total_count = len(paths)
        self.update_count_display()

    def update_count_display(self):
        """更新数量显示"""
        if self.current_path is None:
            current = self.total_count
        else:
            current = self.total_count - len(self.queue) - 1
        self.count_label.setText(f"Current: {current}\nTotal: {self.total_count} ")

    # 展示下一个媒体
    def show_next(self):
        self.stop_current_media()

        if not self.queue:
            self.current_path = None
            self.current_is_video = False
            self.image_pixmap = None
            self.image_label.setText("no more files")
            self.stack.setCurrentIndex(0)
            self.update_count_display()
            return

        path = self.queue.popleft()
        self.update_count_display()
        self.display_media(path)

    # 展示指定媒体
    def display_media(self, path: str):
        self.current_path = path
        if is_image(path):
            self.current_is_video = False
            self.image_pixmap = QtGui.QPixmap(path)
            self.image_pixmap.setDevicePixelRatio(self.ratio)  # 设置设备像素比
            self.stack.setCurrentIndex(0)
            # 立即更新图片视图，修复初始显示过小的问题
            QtCore.QTimer.singleShot(0, self.update_image_view)
        elif is_video(path):
            self.current_is_video = True
            url = QtCore.QUrl.fromLocalFile(path)
            self.media_player.setSource(url)
            self.media_player.play()
            self.media_player.setLoops(QtMultimedia.QMediaPlayer.Loops.Infinite)
            self.stack.setCurrentIndex(1)
        else:
            # 不支持的格式，跳过
            self.show_next()

    # 自适应缩放图片
    def resizeEvent(self, event: QtGui.QResizeEvent) -> None:
        super().resizeEvent(event)
        self.update_image_view()

    def update_image_view(self):
        if self.image_pixmap and self.stack.currentIndex() == 0:
            lbl_size = self.image_label.size() * self.ratio  # 使用设备像素比
            if lbl_size.width() > 0 and lbl_size.height() > 0:
                scaled = self.image_pixmap.scaled(
                    lbl_size, QtCore.Qt.AspectRatioMode.KeepAspectRatio, QtCore.Qt.TransformationMode.SmoothTransformation
                )
                self.image_label.setPixmap(scaled)
                self.image_label.setText("")
        elif self.stack.currentIndex() == 0 and not self.image_pixmap:
            # 文本模式
            pass

    # 停止当前媒体（主要是视频以释放文件锁）
    def stop_current_media(self):
        if self.current_is_video and self.media_player:
            try:
                # 停止播放
                self.media_player.stop()
                # 清除媒体源
                self.media_player.setSource(QtCore.QUrl())
                # 强制处理事件循环，确保资源释放
                QtWidgets.QApplication.processEvents()
                # 等待更长时间确保文件句柄释放
                import time
                time.sleep(0.05)
            except Exception as e:
                print(f"停止媒体播放时出错: {e}")

    def restore_media_outputs(self):
        """恢复媒体播放器的输出设置"""
        try:
            if hasattr(self.media_player, 'setAudioOutput'):
                self.media_player.setAudioOutput(self.audio_output)
            self.media_player.setVideoOutput(self.video_widget)
        except Exception as e:
            print(f"恢复媒体输出时出错: {e}")

    # 执行分类移动
    def classify(self, idx: int):
        classes = getattr(self.packer, "classes", []) or []
        if not (0 <= idx < min(8, len(classes))):
            return
        if not self.current_path or not os.path.exists(self.current_path):
            return

        cls_name = classes[idx]
        profiles = os.path.join(self.packer.root_path, "profiles")
        dst_dir = os.path.join(profiles, "classes", cls_name)
        ensure_dir(dst_dir)

        # 先停止播放，释放文件锁
        self.stop_current_media()

        src = self.current_path
        dst = unique_path(os.path.join(dst_dir, os.path.basename(src)))
        try:
            shutil.move(src, dst)
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "移动失败", f"无法移动文件：\n{e}")
            # 出错后尝试继续展示当前
            self.display_media(src)
            return

        # 记录撤销操作
        self.op_stack.append((src, dst))

        # 切换到下一个
        self.show_next()

    # 删除当前媒体文件（修改为移动到temp文件夹）
    def delete_current(self):
        if not self.current_path or not os.path.exists(self.current_path):
            return
        
        # 先停止播放，释放文件锁
        self.stop_current_media()
        
        src = self.current_path
        profiles = os.path.join(self.packer.root_path, "profiles")
        temp_dir = os.path.join(profiles, "deleted")
        
        # 根据文件类型选择目标文件夹
        if is_image(src):
            target_dir = os.path.join(temp_dir, "picture")
        elif is_video(src):
            target_dir = os.path.join(temp_dir, "video")
        else:
            # 未知类型，跳过
            self.show_next()
            return
            
        ensure_dir(target_dir)
        
        dst = unique_path(os.path.join(target_dir, os.path.basename(src)))
        try:
            shutil.move(src, dst)
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "删除失败", f"无法删除文件：\n{e}")
            # 出错后尝试继续展示当前
            self.display_media(src)
            return
        
        # 记录删除操作（保存temp路径用于撤销）
        self.op_stack.append((src, dst))
        
        # 切换到下一个
        self.show_next()

    # 撤销上一次分类
    def on_undo(self):
        if not self.op_stack:
            return
        src, dst = self.op_stack.pop()
        
        # 当前展示的媒体（若有）退回队列前端
        cur = self.current_path
        if cur and os.path.exists(cur):
            self.stop_current_media()
            self.queue.appendleft(cur)

        # 将文件移回原位置
        ensure_dir(os.path.dirname(src))
        try:
            back_dst = unique_path(src)  # 若原名被占用，改名回退
            shutil.move(dst, back_dst)
            src = back_dst
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "撤销失败", f"无法撤销移动：\n{e}")
            # 若失败，尝试继续显示当前
            if self.queue:
                self.show_next()
            else:
                self.display_media(cur) if cur else self.show_next()
            return

        # 恢复展示撤销后的媒体
        self.display_media(src)
        self.update_count_display()

    # 初始化
    def on_initialize(self):
        try:
            self.packer.initialize()
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "初始化失败", str(e))
            return
        self.refresh_queue()
        self.refresh_class_buttons()
        self.show_next()

    # 打包
    def on_pack(self):
        try:
            self.packer.pack()
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "打包失败", str(e))

    # 修改配置
    def on_edit_config(self):
        from config_dialog import ConfigDialog  # 避免循环导入

        dlg = ConfigDialog(
            self,
            target_dura=self.packer.target_dura,
            effect_dura=self.packer.effect_dura,
            root_path=self.packer.root_path,
        )
        if dlg.exec() == QtWidgets.QDialog.DialogCode.Accepted:
            changed = dlg.get_values()
            root_changed = (changed["root_path"] != getattr(self.packer, "root_path", ""))

            from pathlib import Path
            # 应用到 packer
            self.packer.target_dura = changed["target_dura"]
            self.packer.effect_dura = changed["effect_dura"]
            self.packer.root_path = Path(changed["root_path"])
            self.packer.save_config()

            # 尝试保存
            try:
                if hasattr(self.packer, "save_config"):
                    self.packer.save_config()
            except Exception:
                pass

            if root_changed:
                self.refresh_queue()
                self.show_next()

            self.refresh_class_buttons()

    # 数字键快捷分类 1~8, 9, 0
    def keyPressEvent(self, event: QtGui.QKeyEvent) -> None:
        key = event.key()
        # 先停止媒体播放，避免AAC警告
        self.stop_current_media()
        if key == QtCore.Qt.Key.Key_0:
            # 0键删除当前文件
            self.delete_current()
            return
        elif QtCore.Qt.Key.Key_1 <= key <= QtCore.Qt.Key.Key_8:
            idx = key - QtCore.Qt.Key.Key_1
            self.classify(idx)
            return
        elif key == QtCore.Qt.Key.Key_9:
            # 9键撤销
            self.on_undo()
            return
        super().keyPressEvent(event)

    # 关闭时自动打包（不清空temp文件夹）
    def closeEvent(self, event: QtGui.QCloseEvent) -> None:
        if self.is_closing:
            event.accept()
            return

        self.is_closing = True
        # 先停止媒体播放，避免AAC警告
        self.stop_current_media()

        try:
            self.on_pack()
        except Exception as e:
            print(f"打包时发生错误: {e}")

        # 不清空temp文件夹，保留删除的文件
        event.accept()

def main():
    app = QtWidgets.QApplication(sys.argv)
    # 启动即初始化
    packer = Packer()
    try:
        packer.initialize()
    except Exception as e:
        # 不中断应用，仅提示
        QtWidgets.QMessageBox.warning(None, "初始化警告", str(e))

    win = MainWindow(packer)
    win.show()
    ret = app.exec()
    sys.exit(ret)


if __name__ == "__main__":
    main()

