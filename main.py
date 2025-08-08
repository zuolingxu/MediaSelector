from group import organize_files
from pack import Packer
import os

from PySide6.QtUiTools import QUiLoader

class MainWindow:
    def __init__(self):
        self.window = QUiLoader().load('main.ui')

def group():
    os.system("cd profiles")
    organize_files()
    print("文件整理完成！\n\n")
    packer = Packer()
    packer.pack()
    print("资源打包完成！\n\n")

if __name__ == "__main__":
    group()

    # app = QCoreApplication([])
    # app.exec()