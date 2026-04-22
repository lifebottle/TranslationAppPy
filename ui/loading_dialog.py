from PyQt5.QtWidgets import QDialog, QLabel, QProgressBar, QVBoxLayout
from PyQt5.QtCore import Qt


class LoadingDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Loading...")
        self.setFixedSize(400, 100)
        self.setWindowFlags(Qt.Dialog | Qt.CustomizeWindowHint | Qt.WindowTitleHint)
        self.setModal(True)

        layout = QVBoxLayout(self)
        self.lbl_status = QLabel("Loading project XMLs...")
        self.progress_bar = QProgressBar()
        self.progress_bar.setMinimum(0)
        layout.addWidget(self.lbl_status)
        layout.addWidget(self.progress_bar)

    def set_progress(self, current, total):
        self.progress_bar.setMaximum(total)
        self.progress_bar.setValue(current)
        self.lbl_status.setText(f"Loading XML files... {current}/{total}")
