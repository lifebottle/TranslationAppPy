from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel,
                             QLineEdit, QComboBox, QPushButton)


class HexToJapaneseDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Hex to Japanese")
        self.resize(400, 250)
        layout = QVBoxLayout(self)

        row1 = QHBoxLayout()
        row1.addWidget(QLabel("Game:"))
        self.cb_game = QComboBox()
        self.cb_game.addItems(["NDX", "TOR", "TOH", "RM2"])
        row1.addWidget(self.cb_game)
        layout.addLayout(row1)

        row2 = QHBoxLayout()
        row2.addWidget(QLabel("Hex to Convert:"))
        self.tb_hex = QLineEdit()
        row2.addWidget(self.tb_hex)
        layout.addLayout(row2)

        row3 = QHBoxLayout()
        row3.addWidget(QLabel("Start Offset:"))
        self.tb_offset = QLineEdit()
        row3.addWidget(self.tb_offset)
        layout.addLayout(row3)

        row4 = QHBoxLayout()
        row4.addWidget(QLabel("File Origin:"))
        self.tb_file = QLineEdit()
        row4.addWidget(self.tb_file)
        layout.addLayout(row4)

        row5 = QHBoxLayout()
        row5.addWidget(QLabel("Result:"))
        self.tb_result = QLineEdit()
        self.tb_result.setReadOnly(True)
        row5.addWidget(self.tb_result)
        layout.addLayout(row5)

        btn = QPushButton("Convert")
        btn.clicked.connect(self._convert)
        layout.addWidget(btn)

    def _convert(self):
        # Not implemented in original either
        pass
