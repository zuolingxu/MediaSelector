import os
from PySide6 import QtCore, QtWidgets
from pathlib import Path


class ConfigDialog(QtWidgets.QDialog):
    def __init__(self, parent=None, target_dura: float = 0.0, effect_dura: float = 0.0, root_path: Path = Path(os.getcwd())):
        super().__init__(parent)
        self.setWindowTitle("修改配置")
        self.setModal(True)
        self.resize(420, 180)

        form = QtWidgets.QFormLayout(self)

        self.spin_target = QtWidgets.QDoubleSpinBox(self)
        self.spin_target.setRange(0.0, 10_000_000.0)
        self.spin_target.setDecimals(2)
        self.spin_target.setValue(float(target_dura))

        self.spin_effect = QtWidgets.QDoubleSpinBox(self)
        self.spin_effect.setRange(0.0, 10_000_000.0)
        self.spin_effect.setDecimals(2)
        self.spin_effect.setValue(float(effect_dura))

        self.edit_root = QtWidgets.QLineEdit(self)
        self.edit_root.setText(str(root_path))

        btn_browse = QtWidgets.QPushButton("浏览...", self)
        btn_browse.clicked.connect(self.on_browse)

        root_hbox = QtWidgets.QHBoxLayout()
        root_hbox.addWidget(self.edit_root, 1)
        root_hbox.addWidget(btn_browse, 0)

        form.addRow("视频总时长 (target_dura)：", self.spin_target)
        form.addRow("视频的有效时长 (effect_dura)：", self.spin_effect)
        form.addRow("媒体根目录 (root_path)：", root_hbox)

        btns = QtWidgets.QDialogButtonBox(
            QtWidgets.QDialogButtonBox.StandardButton.Ok | QtWidgets.QDialogButtonBox.StandardButton.Cancel,
            self,
        )
        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)
        form.addRow(btns)

    def on_browse(self):
        path = QtWidgets.QFileDialog.getExistingDirectory(self, "选择媒体根目录", self.edit_root.text() or os.getcwd())
        if path:
            self.edit_root.setText(path)

    def get_values(self):
        return {
            "target_dura": float(self.spin_target.value()),
            "effect_dura": float(self.spin_effect.value()),
            "root_path": self.edit_root.text().strip(),
        }

