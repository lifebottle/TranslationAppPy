import os
from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QGroupBox,
                             QListWidget, QPushButton, QLabel, QMessageBox,
                             QDialogButtonBox)
from PyQt5.QtCore import Qt


class SetupDialog(QDialog):
    def __init__(self, parent, config, packing_assistant):
        super().__init__(parent)
        self.config = config
        self.main_window = parent
        self.packing = packing_assistant
        self.setWindowTitle("Setup")
        self.resize(600, 500)
        self._build_ui()
        self._show_python_lib_options()
        self._show_iso_options()

    def _build_ui(self):
        layout = QVBoxLayout(self)

        # Python installations
        grp_python = QGroupBox("Python Installation")
        py_layout = QVBoxLayout(grp_python)
        self.lb_python = QListWidget()
        self.lb_python.addItems(self.packing.get_python_installations())
        py_layout.addWidget(QLabel("Detected Python executables:"))
        py_layout.addWidget(self.lb_python)
        layout.addWidget(grp_python)

        # Python Lib
        grp_lib = QGroupBox("PythonLib Location")
        lib_layout = QVBoxLayout(grp_lib)
        self.lb_python_lib = QListWidget()
        lib_layout.addWidget(self.lb_python_lib)
        layout.addWidget(grp_lib)

        # ISOs
        grp_iso = QGroupBox("ISO Paths")
        iso_layout = QHBoxLayout(grp_iso)

        ndx_layout = QVBoxLayout()
        ndx_layout.addWidget(QLabel("NDX ISO:"))
        self.lb_ndx_iso = QListWidget()
        ndx_layout.addWidget(self.lb_ndx_iso)

        tor_layout = QVBoxLayout()
        tor_layout.addWidget(QLabel("TOR ISO:"))
        self.lb_tor_iso = QListWidget()
        tor_layout.addWidget(self.lb_tor_iso)

        iso_layout.addLayout(ndx_layout)
        iso_layout.addLayout(tor_layout)
        layout.addWidget(grp_iso)

        # Buttons
        btn_layout = QHBoxLayout()
        btn_save = QPushButton("Save Configuration")
        btn_save.clicked.connect(self._save_configuration)
        btn_install = QPushButton("Install Python Packages")
        btn_install.clicked.connect(self._install_packages)
        btn_layout.addWidget(btn_save)
        btn_layout.addWidget(btn_install)
        layout.addLayout(btn_layout)

    def _show_python_lib_options(self):
        cfg = next((g for g in self.config.games_config_list if g.last_folder_path), None)
        if cfg is None:
            return
        try:
            base = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(cfg.last_folder_path))))
            option = os.path.join(base, "PythonLib")
            if os.path.isdir(option):
                self.lb_python_lib.addItem(option)
        except Exception:
            pass

    def _show_iso_options(self):
        cfg = next((g for g in self.config.games_config_list if g.folder_path), None)
        if cfg is None:
            QMessageBox.information(self, "Info", "Load a game folder first.")
            return
        try:
            base = os.path.dirname(os.path.dirname(os.path.dirname(cfg.folder_path)))
            isos = [f for f in os.listdir(base) if f.lower().endswith(".iso")]
            full = [os.path.join(base, f) for f in isos]
            self.lb_ndx_iso.addItems(full)
            self.lb_tor_iso.addItems(full)
            self.lb_ndx_iso.setCurrentRow(-1)
            self.lb_tor_iso.setCurrentRow(-1)
        except Exception:
            pass

    def _save_python(self):
        if self.lb_python.count() > 0 and self.lb_python.currentItem():
            path = os.path.dirname(self.lb_python.currentItem().text())
            if os.path.isdir(path):
                self.config.python_location = path

    def _save_python_lib(self):
        if self.lb_python_lib.count() > 0 and self.lb_python_lib.currentItem():
            path = self.lb_python_lib.currentItem().text()
            if os.path.isdir(path):
                self.config.python_lib = path

    def _save_isos(self):
        tor_cfg = self.config.get_game_config("TOR")
        if tor_cfg and self.lb_tor_iso.currentItem():
            tor_cfg.iso_path = self.lb_tor_iso.currentItem().text()

        ndx_cfg = self.config.get_game_config("NDX")
        if ndx_cfg and self.lb_ndx_iso.currentItem():
            ndx_cfg.iso_path = self.lb_ndx_iso.currentItem().text()

    def _save_configuration(self):
        self._save_python()
        self._save_python_lib()
        self._save_isos()
        self.config.read_config_text()
        self.main_window.update_options_visibility()

    def _install_packages(self):
        if self.config.python_lib and self.config.python_location:
            self.packing.install_requirements(self.config.python_location, self.config.python_lib)
        else:
            QMessageBox.warning(self, "Missing Config",
                                "Save Python location and PythonLib location first.")
