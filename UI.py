from pack import Packer

from PySide6.QtUiTools import QUiLoader

class MainWindow:
    def __init__(self):
        self.window = QUiLoader().load('main.ui')

