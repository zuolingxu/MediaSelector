from scripts.group import organize_files
from scripts.packVideo import pack_videos
from scripts.pack import pack
import os

from PySide6.QtCore import QCoreApplication
from PySide6.QtUiTools import QUiLoader

class MainWindow:
    def __init__(self):
        self.window = QUiLoader().load('main.ui')

def group():
    os.system("cd profiles")
    organize_files()
    print("文件整理完成！\n\n")
    pack_videos()
    print("视频打包完成！\n\n")
    pack()

if __name__ == "__main__":
    app = QCoreApplication([])

    app.exec()