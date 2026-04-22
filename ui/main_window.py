import os
import re
from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QSplitter, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QComboBox, QListWidget, QListWidgetItem, QTextEdit,
    QLineEdit, QCheckBox, QPushButton, QTabWidget, QMenuBar,
    QMenu, QAction, QMessageBox, QFileDialog, QScrollArea,
    QAbstractItemView, QSizePolicy, QFrame, QSlider, QGroupBox,
    QApplication
)
from PyQt5.QtGui import QColor, QPainter, QFont, QFontMetrics, QPen
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QSize

from translation_lib.translation_project import TranslationProject
from translation_lib.models import XMLEntry, EntryFound
from config import Config, GameConfig
from packing_lib.packing_project import PackingProject
from ui.text_preview import TextPreview
from ui.loading_dialog import LoadingDialog
from ui.setup_dialog import SetupDialog
from ui.hex_to_japanese import HexToJapaneseDialog


VERSION = "1.0.0"

COLOR_BY_STATUS = {
    "To Do": QColor(255, 255, 255),
    "Editing": QColor(162, 255, 255),
    "Proofreading": QColor(255, 102, 255),
    "Problematic": QColor(255, 255, 162),
    "Done": QColor(162, 255, 162),
}

PROJECTS = [
    ("NDX", "Narikiri Dungeon X", "2_translated"),
    ("TOR", "Tales of Rebirth", "2_translated"),
    ("TOH", "Tales of Hearts (DS)", "2_translated"),
    ("RM2", "Tales of the World: Radiant Mythology 2", "2_translated"),
]

MULTIPLE_STATUS = "<Multiple Status>"
MULTIPLE_SELECT = "<Multiple Entries Selected>"

NAMES = ["<Veigue>", "<Mao>", "<Eugene>", "<Annie>", "<Tytree>",
         "<Hilda>", "<Claire>", "<Agarte>", "<Annie (NPC)>", "<Leader>"]


class GuideLineOverlay(QWidget):
    """1px vertical guide line overlaid on the English textbox viewport."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self._x = -1
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WA_NoSystemBackground)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setVisible(False)

    def set_x(self, x):
        if x != self._x:
            self._x = x
            self.update()

    def paintEvent(self, event):
        if self._x < 0:
            return
        painter = QPainter(self)
        painter.setPen(QPen(QColor(180, 60, 60, 220), 1))
        painter.drawLine(self._x, 0, self._x, self.height())
        painter.end()


class EntryListWidget(QListWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setUniformItemSizes(False)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self._entries = []
        self._language = "English (if available)"
        self._is_search = False
        self._search_text = ""
        self._search_results = []
        self._project = None

    def set_entries(self, entries, language="English (if available)"):
        self._entries = entries
        self._is_search = False
        self._language = language
        self.clear()
        for entry in entries:
            item = QListWidgetItem()
            item.setSizeHint(QSize(200, self._calc_height(entry, language)))
            self.addItem(item)

    def set_search_results(self, results, language="English (if available)", search_text="", project=None):
        self._search_results = results
        self._entries = [r.entry for r in results]
        self._is_search = True
        self._language = language
        self._search_text = search_text
        self._project = project
        self.clear()
        for r in results:
            item = QListWidgetItem()
            item.setSizeHint(QSize(200, self._calc_height(r.entry, language, is_search=True)))
            self.addItem(item)

    def _calc_height(self, entry, language, is_search=False):
        text = self._get_text(entry, language)
        lines = re.split(r"\r?\n", text) if text else [""]
        n = len(lines)
        if entry and entry.speaker_id is not None:
            n += 1
        if is_search:
            n += 2
        return max(n * 14 + 6, 28)

    def _get_text(self, entry, language):
        if language == "Japanese":
            return entry.japanese_text or ""
        return entry.english_text if entry.english_text is not None else (entry.japanese_text or "")

    def paintEvent(self, event):
        painter = QPainter(self.viewport())
        try:
            for i in range(self.count()):
                item = self.item(i)
                rect = self.visualItemRect(item)
                if not rect.isValid():
                    continue
                if i < len(self._entries):
                    entry = self._entries[i]
                    ef = self._search_results[i] if self._is_search and i < len(self._search_results) else None
                    self._paint_entry(painter, rect, entry, ef, item.isSelected(), i)
        finally:
            painter.end()

    def _paint_entry(self, painter, rect, entry, entry_found, selected, index):
        status = entry.status if entry and entry.status else "To Do"
        bg_color = QColor(0, 120, 215) if selected else COLOR_BY_STATUS.get(status, QColor(255, 255, 255))
        painter.fillRect(rect, bg_color)

        sep_pen = QPen(QColor(105, 105, 105), 1)
        painter.setPen(sep_pen)
        painter.drawLine(rect.left(), rect.bottom(), rect.right(), rect.bottom())
        painter.drawLine(rect.left(), rect.top(), rect.right(), rect.top())

        normal_font = QFont("Arial", 8)
        bold_font = QFont("Arial", 8, QFont.Bold)
        tag_color = QColor(255, 165, 0) if selected else QColor(0, 0, 255)
        text_color = QColor(255, 255, 255) if selected else QColor(0, 0, 0)

        x, y = rect.left() + 3, rect.top() + 3

        if self._is_search and entry_found is not None:
            try:
                folder_name = entry_found.folder
                file_name = self._project.get_folder_by_name(folder_name).xml_files[entry_found.file_id].name
                section_detail = f"{folder_name} - {file_name} - {entry_found.section} - {entry_found.id}"
            except Exception:
                section_detail = f"{entry_found.folder} - {entry_found.section} - {entry_found.id}"

            painter.fillRect(rect.left(), rect.top(), rect.width(), 19, QColor(211, 211, 211))
            painter.setFont(bold_font)
            painter.setPen(QColor(0, 0, 0))
            painter.drawText(x, y + 12, section_detail)
            y += 19
            painter.setPen(QColor(169, 169, 169))
            painter.drawLine(rect.left(), y, rect.right(), y)
            y += 3

        if entry and entry.speaker_id is not None and entry.speaker_name:
            painter.setFont(bold_font)
            painter.setPen(tag_color)
            painter.drawText(x, y + 12, entry.speaker_name)
            y += 13

        if entry:
            text = self._get_text(entry, self._language) or ""
            self._paint_text(painter, text, x, y, rect, normal_font, bold_font, tag_color, text_color,
                             self._search_text if self._is_search else "")

    def _paint_text(self, painter, text, x, y, rect, normal_font, bold_font, tag_color, text_color, highlight=""):
        lines = re.split(r"\r?\n", text)
        tag_re = re.compile(r'(<[\w/]+:?\w+>)')
        fm_normal = QFontMetrics(normal_font)
        fm_bold = QFontMetrics(bold_font)

        for line in lines:
            cx = x
            parts = [p for p in tag_re.split(line) if p]
            for part in parts:
                if part.startswith('<'):
                    painter.setFont(bold_font)
                    painter.setPen(tag_color)
                    painter.drawText(cx, y + 12, part)
                    cx += fm_bold.horizontalAdvance(part)
                else:
                    if highlight:
                        segments = re.split(f'({re.escape(highlight)})', part, flags=re.IGNORECASE)
                        for seg in segments:
                            if seg.lower() == highlight.lower():
                                painter.setFont(bold_font)
                                painter.setPen(QColor(255, 69, 0))
                                painter.drawText(cx, y + 12, seg)
                                cx += fm_bold.horizontalAdvance(seg)
                            else:
                                painter.setFont(normal_font)
                                painter.setPen(text_color)
                                painter.drawText(cx, y + 12, seg)
                                cx += fm_normal.horizontalAdvance(seg)
                    else:
                        painter.setFont(normal_font)
                        painter.setPen(text_color)
                        painter.drawText(cx, y + 12, part)
                        cx += fm_normal.horizontalAdvance(part)
            y += 13


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.project = None
        self.game_config = None
        self.config = Config()
        self.packing = PackingProject()
        self.current_text_list = []
        self.current_speaker_list = []
        self._slider_base_text = ""  # clean text before any slider line-breaks
        self.list_search = []
        self.other_translations = []
        self.context_translations = []
        self.nb_japanese_duplicate = 0
        self.game_name = None
        self._suppress_events = False
        self._window_base_title = f"Translation App v{VERSION}"

        self.setWindowTitle(self._window_base_title)
        self.resize(1301, 733)

        self._build_menu()
        self._build_ui()
        self._init_status_labels()
        self._set_controls_enabled(False)

        self.config.load()

    # -------------------------------------------------------------------------
    # Menu — matches original: Project | File | Packing | Tools
    # -------------------------------------------------------------------------
    def _build_menu(self):
        menubar = self.menuBar()

        # Project menu
        proj_menu = menubar.addMenu("Project")
        act_open = QAction("Open Folder", self)
        act_open.triggered.connect(self._open_folder_action)
        proj_menu.addAction(act_open)
        proj_menu.addSeparator()
        for short, full, folder in PROJECTS:
            sub = QMenu(short, self)
            act_last = QAction("Open Last Folder", self)
            act_last.setData((short, full, folder))
            act_last.triggered.connect(self._load_last_folder_action)
            act_new = QAction("Open New Folder", self)
            act_new.setData((short, full, folder))
            act_new.triggered.connect(self._load_new_folder_action)
            sub.addAction(act_last)
            sub.addAction(act_new)
            proj_menu.addMenu(sub)

        # File menu
        file_menu = menubar.addMenu("File")
        act_save_file = QAction("Save Current File", self)
        act_save_file.triggered.connect(self._save_current_file)
        file_menu.addAction(act_save_file)
        act_reload_file = QAction("Reload Current File", self)
        act_reload_file.triggered.connect(self._reload_current_file)
        file_menu.addAction(act_reload_file)
        act_save_all = QAction("Save All", self)
        act_save_all.triggered.connect(self._save_all_action)
        file_menu.addAction(act_save_all)
        act_reload_all = QAction("Reload All", self)
        act_reload_all.triggered.connect(self._reload_all_action)
        file_menu.addAction(act_reload_all)
        act_export_csv = QAction("Export file to csv", self)
        act_export_csv.triggered.connect(self._export_csv)
        file_menu.addAction(act_export_csv)
        act_import_csv = QAction("Import from csv", self)
        act_import_csv.triggered.connect(lambda: QMessageBox.information(self, "Info", "Not implemented yet"))
        file_menu.addAction(act_import_csv)
        act_file_done = QAction("Set file as Done", self)
        act_file_done.triggered.connect(self._set_file_as_done)
        file_menu.addAction(act_file_done)
        act_sect_done = QAction("Set section as Done", self)
        act_sect_done.triggered.connect(self._set_section_as_done)
        file_menu.addAction(act_sect_done)

        # Packing menu
        pack_menu = menubar.addMenu("Packing")
        act_setup = QAction("Setup", self)
        act_setup.triggered.connect(self._open_setup)
        pack_menu.addAction(act_setup)

        ndx_sub = QMenu("NDX", self)
        self.act_ndx_extract = QAction("Extract Iso", self)
        self.act_ndx_extract.triggered.connect(self._ndx_extract)
        self.act_ndx_make = QAction("Make Iso", self)
        ndx_sub.addAction(self.act_ndx_extract)
        ndx_sub.addAction(self.act_ndx_make)
        pack_menu.addMenu(ndx_sub)

        tor_sub = QMenu("TOR", self)
        self.act_tor_extract = QAction("Extract Iso", self)
        self.act_tor_extract.triggered.connect(self._tor_extract)
        self.act_tor_make = QAction("Make Iso", self)
        tor_sub.addAction(self.act_tor_extract)
        tor_sub.addAction(self.act_tor_make)
        pack_menu.addMenu(tor_sub)

        # Tools menu
        tools_menu = menubar.addMenu("Tools")
        act_hex = QAction("Hex to Japanese", self)
        act_hex.triggered.connect(self._open_hex_dialog)
        tools_menu.addAction(act_hex)
        act_search_jap = QAction("Search files for Japanese", self)
        tools_menu.addAction(act_search_jap)

    # -------------------------------------------------------------------------
    # UI — three-column layout matching original: left | middle | right
    # -------------------------------------------------------------------------
    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root_layout = QHBoxLayout(central)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        splitter = QSplitter(Qt.Horizontal)
        root_layout.addWidget(splitter)

        splitter.addWidget(self._build_left_column())
        splitter.addWidget(self._build_middle_column())
        splitter.addWidget(self._build_right_column())
        splitter.setSizes([314, 393, 594])

    # -------------------------------------------------------------------------
    # LEFT COLUMN
    # Matches: cbFileType | cbFileList, panel1 (filter CBs) | panelNb2 | panelNb1 |
    #          btnRefresh/btnSaveFile/bSaveAll, cbSections, cbLanguage, tcType
    # -------------------------------------------------------------------------
    def _build_left_column(self):
        left = QWidget()
        left.setMinimumWidth(200)
        lay = QVBoxLayout(left)
        lay.setContentsMargins(4, 4, 4, 4)
        lay.setSpacing(4)

        # Row 1: "File Kind" label | "File Name" label
        lbl_row = QHBoxLayout()
        lbl_row.addWidget(QLabel("File Kind"))
        lbl_row.addWidget(QLabel("File Name"))
        lay.addLayout(lbl_row)

        # Row 2: cbFileType | cbFileList
        combo_row = QHBoxLayout()
        self.cb_file_type = QComboBox()
        self.cb_file_type.setFixedWidth(93)
        self.cb_file_type.currentIndexChanged.connect(self._on_file_type_changed)
        combo_row.addWidget(self.cb_file_type)
        self.cb_file_list = QComboBox()
        self.cb_file_list.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.cb_file_list.currentIndexChanged.connect(self._on_file_list_changed)
        combo_row.addWidget(self.cb_file_list)
        lay.addLayout(combo_row)

        # "Status" label above filter/counts row
        lay.addWidget(QLabel("Status"))

        # Row: panel1 (filter checks) | panelNb2 (sect counts) | panelNb1 (file counts) | buttons
        filter_row = QHBoxLayout()
        filter_row.setSpacing(2)

        # panel1 — filter checkboxes stacked vertically
        filter_box = QFrame()
        filter_box.setFrameShape(QFrame.Box)
        filter_box.setStyleSheet("background-color: palette(light);")
        fb_lay = QVBoxLayout(filter_box)
        fb_lay.setContentsMargins(4, 2, 4, 2)
        fb_lay.setSpacing(0)
        self.cb_todo = QCheckBox("To Do"); self.cb_todo.setChecked(True)
        self.cb_editing = QCheckBox("Edited"); self.cb_editing.setChecked(True)
        self.cb_proof = QCheckBox("Proofread"); self.cb_proof.setChecked(True)
        self.cb_problematic = QCheckBox("Problematic"); self.cb_problematic.setChecked(True)
        self.cb_done = QCheckBox("Done"); self.cb_done.setChecked(True)
        for cb in (self.cb_todo, self.cb_editing, self.cb_proof, self.cb_problematic, self.cb_done):
            cb.stateChanged.connect(self._filter_entry_list)
            fb_lay.addWidget(cb)
        filter_row.addWidget(filter_box)

        # panelNb2 — section counts
        sect_box = QFrame()
        sect_box.setFrameShape(QFrame.Box)
        sect_box.setStyleSheet("background-color: palette(light);")
        sb_lay = QVBoxLayout(sect_box)
        sb_lay.setContentsMargins(4, 2, 4, 2)
        sb_lay.setSpacing(0)
        self.l_todo_s = QLabel("")
        self.l_editing_s = QLabel("")
        self.l_proof_s = QLabel("")
        self.l_prob_s = QLabel("")
        self.l_done_s = QLabel("")
        for lbl in (self.l_todo_s, self.l_editing_s, self.l_proof_s, self.l_prob_s, self.l_done_s):
            sb_lay.addWidget(lbl)
        filter_row.addWidget(sect_box)

        # panelNb1 — file counts
        file_box = QFrame()
        file_box.setFrameShape(QFrame.Box)
        file_box.setStyleSheet("background-color: palette(light);")
        fl_lay = QVBoxLayout(file_box)
        fl_lay.setContentsMargins(4, 2, 4, 2)
        fl_lay.setSpacing(0)
        self.l_todo = QLabel("")
        self.l_editing = QLabel("")
        self.l_proof = QLabel("")
        self.l_prob = QLabel("")
        self.l_done = QLabel("")
        for lbl in (self.l_todo, self.l_editing, self.l_proof, self.l_prob, self.l_done):
            fl_lay.addWidget(lbl)
        filter_row.addWidget(file_box)

        # Buttons: Reload File / Save File / Save Changed — stacked
        btn_col = QVBoxLayout()
        btn_col.setSpacing(2)
        self.btn_refresh = QPushButton("Reload File")
        self.btn_refresh.clicked.connect(self._refresh_file)
        self.btn_save_file = QPushButton("Save File")
        self.btn_save_file.clicked.connect(self._save_current_file)
        self.btn_save_all = QPushButton("Save Changed")
        self.btn_save_all.clicked.connect(self._save_all_action)
        btn_col.addWidget(self.btn_refresh)
        btn_col.addWidget(self.btn_save_file)
        btn_col.addWidget(self.btn_save_all)
        btn_col.addStretch()
        filter_row.addLayout(btn_col)

        lay.addLayout(filter_row)

        # Section Filter row
        sect_row = QHBoxLayout()
        sect_row.addWidget(QLabel("Section Filter"))
        self.cb_sections = QComboBox()
        self.cb_sections.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.cb_sections.currentIndexChanged.connect(self._on_section_changed)
        sect_row.addWidget(self.cb_sections)
        lay.addLayout(sect_row)

        # Display Language row
        lang_row = QHBoxLayout()
        lang_row.addWidget(QLabel("Display Language"))
        self.cb_language = QComboBox()
        self.cb_language.addItems(["English (if available)", "Japanese"])
        self.cb_language.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.cb_language.currentIndexChanged.connect(self._on_language_changed)
        lang_row.addWidget(self.cb_language)
        lay.addLayout(lang_row)

        # Tab control: Text | Speaker
        self.tab_widget = QTabWidget()
        self.tab_widget.currentChanged.connect(self._on_tab_changed)

        text_tab = QWidget()
        tt_lay = QVBoxLayout(text_tab)
        tt_lay.setContentsMargins(2, 2, 2, 2)
        self.lb_entries = EntryListWidget()
        self.lb_entries.currentRowChanged.connect(self._on_entry_selected)
        self.lb_entries.itemSelectionChanged.connect(self._on_entry_selection_changed)
        tt_lay.addWidget(self.lb_entries)
        self.tab_widget.addTab(text_tab, "Text")

        spk_tab = QWidget()
        st_lay = QVBoxLayout(spk_tab)
        st_lay.setContentsMargins(2, 2, 2, 2)
        self.lb_speaker = EntryListWidget()
        self.lb_speaker.currentRowChanged.connect(self._on_speaker_selected)
        st_lay.addWidget(self.lb_speaker)
        self.tab_widget.addTab(spk_tab, "Speaker")

        lay.addWidget(self.tab_widget, 1)

        return left

    # -------------------------------------------------------------------------
    # MIDDLE COLUMN
    # Matches: FriendlyName | SectionName, Notes, lErrors, Status+Empty,
    #          Japanese label, Japanese textbox, English label + other-trans labels,
    #          English textbox, "Simple Preview" + "Text Align" + trackBarAlign,
    #          preview container
    # -------------------------------------------------------------------------
    def _build_middle_column(self):
        middle = QWidget()
        middle.setMinimumWidth(300)
        lay = QVBoxLayout(middle)
        lay.setContentsMargins(4, 4, 4, 4)
        lay.setSpacing(4)

        # Row: "File Friendly Name" | "Section Name"
        hdr_row = QHBoxLayout()
        hdr_row.addWidget(QLabel("File Friendly Name"))
        hdr_row.addStretch()
        hdr_row.addWidget(QLabel("Section Name"))
        lay.addLayout(hdr_row)

        # Row: tbFriendlyName | tbSectionName
        fn_row = QHBoxLayout()
        self.tb_friendly_name = QLineEdit()
        self.tb_friendly_name.returnPressed.connect(self._on_friendly_name_enter)
        fn_row.addWidget(self.tb_friendly_name, 3)
        self.tb_section_name = QLineEdit()
        self.tb_section_name.returnPressed.connect(self._on_section_name_enter)
        fn_row.addWidget(self.tb_section_name, 2)
        lay.addLayout(fn_row)

        # Notes label
        lay.addWidget(QLabel("Notes"))

        # tbNoteText (multiline, fixed height)
        self.tb_notes = QTextEdit()
        self.tb_notes.setFixedHeight(54)
        self.tb_notes.textChanged.connect(self._on_notes_changed)
        lay.addWidget(self.tb_notes)

        # lErrors
        self.l_errors = QLabel("")
        self.l_errors.setStyleSheet("color: red;")
        lay.addWidget(self.l_errors)

        # Row: "Status" label | cbStatus | cbEmpty
        status_row = QHBoxLayout()
        status_row.addWidget(QLabel("Status"))
        self.cb_status = QComboBox()
        self.cb_status.addItems(["To Do", "Edited", "Proofread", "Problematic", "Done"])
        self.cb_status.setFixedWidth(130)
        self.cb_status.activated.connect(self._on_status_changed)
        status_row.addWidget(self.cb_status)
        self.cb_empty = QCheckBox("Empty  ")
        self.cb_empty.stateChanged.connect(self._on_empty_changed)
        status_row.addWidget(self.cb_empty)
        status_row.addStretch()
        lay.addLayout(status_row)

        # Japanese label
        self.lbl_japanese = QLabel("Japanese")
        lay.addWidget(self.lbl_japanese)

        # tbJapaneseText (readonly multiline)
        self.tb_japanese = QTextEdit()
        self.tb_japanese.setReadOnly(True)
        self.tb_japanese.setFixedHeight(132)
        lay.addWidget(self.tb_japanese)

        # Row: "English" | lNbOtherTranslations | lLineBreak
        en_lbl_row = QHBoxLayout()
        en_lbl_row.addWidget(QLabel("English"))
        self.l_other_translations = QLabel("")
        self.l_other_translations.setStyleSheet("color: red;")
        self.l_other_translations.mousePressEvent = lambda e: self.right_tabs.setCurrentIndex(1)
        en_lbl_row.addWidget(self.l_other_translations)
        self.l_linebreak = QLabel("")
        self.l_linebreak.setStyleSheet("color: red;")
        en_lbl_row.addWidget(self.l_linebreak)
        lay.addLayout(en_lbl_row)

        # tbEnglishText (multiline)
        self.tb_english = QTextEdit()
        self.tb_english.setFixedHeight(132)
        self.tb_english.textChanged.connect(self._on_english_changed)
        lay.addWidget(self.tb_english)

        # Vertical guide line overlay parented to the textbox viewport
        self._guide_overlay = GuideLineOverlay(self.tb_english.viewport())
        self._guide_overlay.hide()

        # Row: "Simple Preview" | "Text Align" | trackBarAlign
        prev_lbl_row = QHBoxLayout()
        prev_lbl_row.addWidget(QLabel("Simple Preview"))
        prev_lbl_row.addStretch()
        prev_lbl_row.addWidget(QLabel("Text Align"))
        self.track_align = QSlider(Qt.Horizontal)
        self.track_align.setMinimum(1)
        self.track_align.setMaximum(100)
        self.track_align.setValue(100)
        self.track_align.setFixedWidth(140)
        self.track_align.valueChanged.connect(self._on_track_align)
        prev_lbl_row.addWidget(self.track_align)
        lay.addLayout(prev_lbl_row)

        # Preview container (scrollable)
        self.preview_scroll = QScrollArea()
        self.preview_scroll.setWidgetResizable(False)
        self.preview_scroll.setMinimumHeight(100)
        self.text_preview = TextPreview()
        self.preview_scroll.setWidget(self.text_preview)
        lay.addWidget(self.preview_scroll, 1)

        return middle

    # -------------------------------------------------------------------------
    # RIGHT COLUMN
    # tabSearchMass: "Search" tab | "Other Translations" tab
    # Search tab contains: file kind/lang/options, search box, tbMax/tbWrap,
    #                      lEntriesFound, lbSearch
    # -------------------------------------------------------------------------
    def _build_right_column(self):
        right = QWidget()
        lay = QVBoxLayout(right)
        lay.setContentsMargins(4, 4, 4, 4)

        self.right_tabs = QTabWidget()
        self.right_tabs.setEnabled(False)
        lay.addWidget(self.right_tabs)

        # ---- Search tab ----
        search_tab = QWidget()
        st_lay = QVBoxLayout(search_tab)
        st_lay.setContentsMargins(4, 4, 4, 4)

        # Top grid: File Kind / Language / checkboxes / Search button / tbMax+tbWrap
        top_grid = QHBoxLayout()

        left_opts = QVBoxLayout()
        left_opts.addWidget(QLabel("File Kind"))
        self.cb_file_kind_search = QComboBox()
        self.cb_file_kind_search.addItems(["All", "Story", "Skits", "Menu"])
        self.cb_file_kind_search.setFixedWidth(100)
        left_opts.addWidget(self.cb_file_kind_search)
        left_opts.addWidget(QLabel("Language"))
        self.cb_lang_search = QComboBox()
        self.cb_lang_search.addItems(["Japanese", "English"])
        self.cb_lang_search.setCurrentText("Japanese")
        self.cb_lang_search.setFixedWidth(100)
        left_opts.addWidget(self.cb_lang_search)
        left_opts.addStretch()
        top_grid.addLayout(left_opts)

        right_opts = QVBoxLayout()
        self.cb_exact = QCheckBox("Match Entry")
        self.cb_case = QCheckBox("Match Case")
        self.cb_match_whole = QCheckBox("Match Whole")
        right_opts.addWidget(self.cb_exact)
        right_opts.addWidget(self.cb_case)
        right_opts.addWidget(self.cb_match_whole)
        self.btn_search = QPushButton("Search")
        self.btn_search.clicked.connect(self._do_search)
        right_opts.addWidget(self.btn_search)
        top_grid.addLayout(right_opts)


        st_lay.addLayout(top_grid)

        # Text to search
        st_lay.addWidget(QLabel("Text to search"))
        self.tb_search = QTextEdit()
        self.tb_search.setFixedHeight(68)
        st_lay.addWidget(self.tb_search)

        # Entries found label
        self.l_entries_found = QLabel("Entries found")
        st_lay.addWidget(self.l_entries_found)

        # lbSearch (fills remaining space)
        self.lb_search = EntryListWidget()
        self.lb_search.itemClicked.connect(self._on_search_clicked)
        st_lay.addWidget(self.lb_search, 1)

        self.right_tabs.addTab(search_tab, "Search")

        # ---- Other Translations tab ----
        dup_tab = QWidget()
        dup_lay = QVBoxLayout(dup_tab)
        dup_lay.setContentsMargins(4, 4, 4, 4)

        self.lbl_distinct = QLabel("Distinct Translations")
        dup_lay.addWidget(self.lbl_distinct)
        self.lb_distinct = EntryListWidget()
        self.lb_distinct.setFixedHeight(220)
        self.lb_distinct.currentRowChanged.connect(self._on_distinct_selected)
        dup_lay.addWidget(self.lb_distinct)

        dup_lay.addWidget(QLabel("Context"))
        self.lb_context = EntryListWidget()
        dup_lay.addWidget(self.lb_context, 1)

        self.right_tabs.addTab(dup_tab, "Other Translations")

        return right

    # -------------------------------------------------------------------------
    # Helpers
    # -------------------------------------------------------------------------
    def _init_status_labels(self):
        for lbl in (self.l_todo, self.l_editing, self.l_proof, self.l_prob, self.l_done,
                    self.l_todo_s, self.l_editing_s, self.l_proof_s, self.l_prob_s, self.l_done_s):
            lbl.setText("")

    def _set_controls_enabled(self, enabled):
        for w in (self.cb_file_type, self.cb_file_list, self.cb_language, self.cb_status,
                  self.tb_english, self.tb_japanese, self.tb_friendly_name, self.tb_section_name,
                  self.tb_notes, self.lb_entries, self.cb_todo, self.cb_editing, self.cb_proof,
                  self.cb_done, self.cb_problematic, self.cb_empty, self.btn_save_all,
                  self.btn_refresh, self.btn_save_file):
            w.setEnabled(enabled)
        self.right_tabs.setEnabled(enabled)

    def update_options_visibility(self):
        self.act_tor_extract.setEnabled(self.config.is_packing_visibility("TOR"))
        self.act_ndx_extract.setEnabled(self.config.is_packing_visibility("NDX"))

    def _strip_tags(self, text):
        if not text:
            return ""
        output = ""
        tag_re = re.compile(r'(<[\w/]+:?\w+>)')
        parts = [p for p in tag_re.split(text.replace("\r", "").replace("\n", "")) if p]
        for part in parts:
            if part.startswith('<'):
                if part in NAMES:
                    output += part[1:-1]
                elif "unk" in part or "var" in part:
                    output += "***"
                elif part.startswith("<nmb:"):
                    try:
                        output += str(int(part[5:-1], 16))
                    except ValueError:
                        pass
            else:
                output += part
        return output

    def _get_checked_statuses(self):
        result = []
        if self.cb_todo.isChecked(): result.append("To Do")
        if self.cb_editing.isChecked(): result.append("Editing")
        if self.cb_proof.isChecked(): result.append("Proofreading")
        if self.cb_problematic.isChecked(): result.append("Problematic")
        if self.cb_done.isChecked(): result.append("Done")
        return result

    def _get_text_for_entry(self, entry):
        lang = self.cb_language.currentText()
        if lang == "Japanese":
            return entry.japanese_text or ""
        return entry.english_text if entry.english_text is not None else (entry.japanese_text or "")

    # -------------------------------------------------------------------------
    # Loading
    # -------------------------------------------------------------------------
    def _load_last_folder_action(self):
        action = self.sender()
        short, full, folder = action.data()
        prev = self.project
        self._load_last_folder(short)
        if self.project and self.project.current_folder and self.project is not prev:
            self.text_preview.change_image(short)
            self._update_title(full)

    def _load_new_folder_action(self):
        action = self.sender()
        short, full, folder = action.data()
        prev = self.project
        self._load_project_folder(short, folder)
        if self.project and self.project.current_folder and self.project is not prev:
            self.text_preview.change_image(short)
            self._update_title(full)

    def _open_folder_action(self):
        path = self._get_folder_path()
        if path:
            self._try_load_folder(path)
            self._update_title(f"Single folder {os.path.dirname(path)}")

    def _update_title(self, name):
        if self.project and self.project.current_folder and name:
            self.setWindowTitle(f"{self._window_base_title} | {name}")
        else:
            self.setWindowTitle(self._window_base_title)

    def _get_folder_path(self):
        last_path = ""
        if self.config.games_config_list:
            for gc in reversed(self.config.games_config_list):
                if gc.last_folder_path:
                    last_path = gc.last_folder_path
                    break
        path = QFileDialog.getExistingDirectory(self, "Select project folder", last_path)
        return path or ""

    def _load_project_folder(self, game_name, sub_folder):
        base = self._get_folder_path()
        if not base:
            return
        full_path = os.path.join(base, sub_folder)
        loaded = self._try_load_folder(full_path)
        if loaded is None:
            return
        gc = self.config.get_game_config(game_name)
        if gc is None:
            gc = GameConfig(game_name)
            self.config.games_config_list.append(gc)
        gc.folder_path = loaded
        gc.last_folder_path = loaded
        self.config.save()
        self.game_config = gc
        self.update_options_visibility()

    def _load_last_folder(self, game_name):
        gc = self.config.get_game_config(game_name)
        if gc and gc.folder_path:
            self._try_load_folder(gc.folder_path)
            self.game_config = gc
            self.update_options_visibility()
        else:
            QMessageBox.warning(self, "Not found",
                                "Game not in config. Please load a new folder first.")

    def _try_load_folder(self, path):
        if os.path.isdir(path):
            self._load_folder(path)
            return path
        QMessageBox.warning(self, "Invalid path",
                            f"Folder not found:\n{path}")
        return None

    def _load_folder(self, path):
        self._suppress_events = True

        sub_folders = [d for d in os.listdir(path) if os.path.isdir(os.path.join(path, d))]
        self.project = TranslationProject(path, sub_folders)

        dlg = LoadingDialog(self)
        dlg.show()

        def update_progress(current, total):
            dlg.set_progress(current, total)
            QApplication.processEvents()

        self.project.load_xmls(update_progress)
        dlg.close()

        if not self.project.current_folder:
            QMessageBox.warning(self, "Empty folder",
                                "No subfolders with XML files found.")
            self._suppress_events = False
            return

        self.current_text_list = self.project.current_folder.current_file.current_section.entries
        self.current_speaker_list = self.project.current_folder.current_file.speakers or []

        self._suppress_events = False

        folder_names = sorted(self.project.get_folder_names(), reverse=True)
        self.cb_file_type.blockSignals(True)
        self.cb_file_type.clear()
        self.cb_file_type.addItems(folder_names)
        self.cb_file_type.blockSignals(False)

        # Sync current_folder to what cb_file_type actually displays first
        if folder_names:
            self.project.set_current_folder(folder_names[0])

        self.cb_file_kind_search.clear()
        self.cb_file_kind_search.addItem("All")
        self.cb_file_kind_search.addItems(folder_names)

        self._refresh_file_list()
        self._update_displayed_entries()
        self._update_status_data()
        self._set_controls_enabled(True)

    # -------------------------------------------------------------------------
    # Combo box handlers
    # -------------------------------------------------------------------------
    def _on_file_type_changed(self, index):
        if self._suppress_events or self.project is None:
            return
        folder_name = self.cb_file_type.currentText()
        if not folder_name:
            return
        self.project.set_current_folder(folder_name)
        self._refresh_file_list()
        self._refresh_section_list()
        self._update_status_data()

    def _refresh_file_list(self):
        if not self.project or not self.project.current_folder:
            return
        folder_name = self.project.current_folder.name
        file_list = self.project.current_folder.file_list()

        self.cb_file_list.blockSignals(True)
        self.cb_file_list.clear()

        if folder_name.lower() == "menu":
            self.cb_file_list.addItems(file_list)
        elif folder_name == "Skits":
            skit_names = self._get_skit_name_list()
            if len(skit_names) != 1157:
                self.cb_file_list.addItems([f + ".xml" for f in file_list])
            else:
                j = 0
                for i, fname in enumerate(file_list):
                    if (1072 < i < 1082) or (1092 < i < 1099):
                        j += 1
                        self.cb_file_list.addItem(fname + " | NO NAME")
                    else:
                        en = skit_names[i - j].english_text or skit_names[i - j].japanese_text or ""
                        self.cb_file_list.addItem(f"{fname} | {en}")
        else:
            for i, fname in enumerate(file_list):
                fn = self.project.current_folder.xml_files[i].friendly_name or "NO NAME"
                self.cb_file_list.addItem(f"{fname} | {fn}")

        self.cb_file_list.blockSignals(False)
        if self.cb_file_list.count() > 0:
            self.cb_file_list.setCurrentIndex(0)
            self._on_file_list_changed(0)

    def _get_skit_name_list(self):
        try:
            folders = self.project.xml_folders
            if len(folders) > 1:
                slps = next((f for f in folders[1].xml_files if f.name == "SLPS"), None)
                if slps:
                    sect = next((s for s in slps.sections if s.name.startswith("Skit")), None)
                    return sect.entries if sect else []
        except Exception:
            pass
        return []

    def _on_file_list_changed(self, index):
        if self._suppress_events or self.project is None:
            return
        if index < 0:
            return
        self.project.current_folder.set_current_file(index)

        folder_name = self.project.current_folder.name
        if folder_name.lower() == "menu":
            self.tb_friendly_name.setEnabled(False)
            self.tb_friendly_name.setText(self.cb_file_list.currentText())
        else:
            self.tb_friendly_name.setEnabled(True)
            self.tb_friendly_name.setText(self.project.current_folder.current_file.friendly_name or "")

        old_section = self.cb_sections.currentText()
        self._refresh_section_list()
        idx = self.cb_sections.findText(old_section)
        if idx >= 0:
            self.cb_sections.setCurrentIndex(idx)

        self.current_text_list = self.project.current_folder.current_file.current_section.entries
        self.current_speaker_list = self.project.current_folder.current_file.speakers or []
        self._filter_entry_list()

    def _refresh_section_list(self):
        if not self.project or not self.project.current_folder:
            return
        names = self.project.current_folder.current_file.get_section_names()
        self.cb_sections.blockSignals(True)
        self.cb_sections.clear()
        self.cb_sections.addItems(names)
        self.cb_sections.blockSignals(False)
        if self.cb_sections.count() > 0:
            self.cb_sections.setCurrentIndex(0)

    def _on_section_changed(self, index):
        if self._suppress_events or self.project is None:
            return
        name = self.cb_sections.currentText()
        if not name:
            return
        self.project.current_folder.current_file.set_section(name)
        self.tb_section_name.setEnabled(index > 0)
        self.tb_section_name.setText(name)
        self._update_displayed_entries()
        self._update_status_data()

    # -------------------------------------------------------------------------
    # Entry display
    # -------------------------------------------------------------------------
    def _filter_entry_list(self):
        self._update_displayed_entries()
        self._update_status_data()

    def _update_displayed_entries(self):
        if not self.project or not self.project.current_folder:
            return
        statuses = self._get_checked_statuses()
        lang = self.cb_language.currentText()

        if self.tab_widget.currentIndex() == 0:
            all_entries = self.project.current_folder.current_file.current_section.entries
            self.current_text_list = [e for e in all_entries if e.status in statuses]
            old_idx = self.lb_entries.currentRow()
            self.lb_entries.set_entries(self.current_text_list, lang)
            if 0 <= old_idx < self.lb_entries.count():
                self.lb_entries.setCurrentRow(old_idx)
            self._load_entry_data_from_list(self.lb_entries, self.current_text_list)
        else:
            speakers = self.project.current_folder.current_file.speakers or []
            self.current_speaker_list = [e for e in speakers if e.status in statuses]
            old_idx = self.lb_speaker.currentRow()
            self.lb_speaker.set_entries(self.current_speaker_list, lang)
            if 0 <= old_idx < self.lb_speaker.count():
                self.lb_speaker.setCurrentRow(old_idx)
            self._load_entry_data_from_list(self.lb_speaker, self.current_speaker_list)

    def _on_tab_changed(self, index):
        if self.project is None:
            return
        self._update_displayed_entries()
        self._update_status_data()

    def _on_language_changed(self):
        lang = self.cb_language.currentText()
        self.lb_entries.set_entries(self.current_text_list, lang)
        self.lb_speaker.set_entries(self.current_speaker_list, lang)

    # -------------------------------------------------------------------------
    # Entry selection / editing
    # -------------------------------------------------------------------------
    def _on_entry_selected(self, row):
        self._load_entry_data_from_list(self.lb_entries, self.current_text_list)
        self._show_other_translations()

    def _on_entry_selection_changed(self):
        self._load_entry_data_from_list(self.lb_entries, self.current_text_list)
        self._show_other_translations()

    def _on_speaker_selected(self, row):
        self._load_entry_data_from_list(self.lb_speaker, self.current_speaker_list)

    def _load_entry_data_from_list(self, list_widget, entry_list):
        selected = list_widget.selectedIndexes()
        self._suppress_events = True
        self.tb_english.blockSignals(True)

        if len(selected) > 1:
            self.tb_japanese.setPlainText(MULTIPLE_SELECT)
            self.tb_english.setPlainText(MULTIPLE_SELECT)
            self.tb_japanese.setEnabled(False)
            self.tb_english.setEnabled(False)
            rows = sorted(s.row() for s in selected)
            first_status = entry_list[rows[0]].status if rows else "To Do"
            all_same = all(entry_list[r].status == first_status for r in rows)
            if not all_same:
                if self.cb_status.findText(MULTIPLE_STATUS) < 0:
                    self.cb_status.addItem(MULTIPLE_STATUS)
                self.cb_status.setCurrentText(MULTIPLE_STATUS)
            else:
                self.cb_status.setCurrentText(first_status)
        else:
            if self.cb_status.findText(MULTIPLE_STATUS) >= 0:
                self.cb_status.removeItem(self.cb_status.findText(MULTIPLE_STATUS))

            row = list_widget.currentRow()
            if row < 0 or row >= len(entry_list):
                self.tb_japanese.setEnabled(False)
                self.tb_english.setEnabled(False)
                self.cb_status.setEnabled(False)
                self.cb_empty.setEnabled(False)
                self.tb_english.blockSignals(False)
                self._suppress_events = False
                return

            self.tb_japanese.setEnabled(True)
            self.tb_english.setEnabled(True)
            self.cb_status.setEnabled(True)
            self.cb_empty.setEnabled(True)

            entry = entry_list[row]

            self.nb_japanese_duplicate = 0
            if entry.japanese_text and self.project:
                for folder in self.project.xml_folders:
                    te = folder.translations.get(entry.japanese_text)
                    if te:
                        self.nb_japanese_duplicate += te.count
                self.nb_japanese_duplicate -= 1

            if self.nb_japanese_duplicate > 0:
                self.lbl_japanese.setText(f"Japanese ({self.nb_japanese_duplicate} duplicate(s) found)")
            else:
                self.lbl_japanese.setText("Japanese")

            jp = (entry.japanese_text or "").replace("\r", "")
            en = (entry.english_text or "").replace("\r", "")
            self.tb_japanese.setPlainText(jp)
            self.tb_english.setPlainText(en)
            self._slider_base_text = en  # store clean text for slider operations
            self.tb_notes.setPlainText(entry.notes or "")
            self.cb_empty.setChecked(entry.english_text == "")
            self.cb_status.setCurrentText(entry._status or "To Do")

        self.text_preview.re_draw(self.tb_english.toPlainText())
        self._on_track_align(self.track_align.value())
        self.tb_english.blockSignals(False)
        self._suppress_events = False

    # -------------------------------------------------------------------------
    # Text editing
    # -------------------------------------------------------------------------
    def _on_english_changed(self):
        if self._suppress_events:
            return
        text = self.tb_english.toPlainText()
        self._slider_base_text = text  # user typed → update clean base

        if text.count('<') != text.count('>'):
            self.l_errors.setText("Warning: Missing '<' or '>' in tag.")
        else:
            self.l_errors.setText("")

        status = "Edited" if text else "To Do"

        is_speaker = self.tab_widget.currentIndex() == 1
        if is_speaker:
            row = self.lb_speaker.currentRow()
            if 0 <= row < len(self.current_speaker_list):
                entry = self.current_speaker_list[row]
                entry.english_text = None if status == "To Do" else text
                entry.status = status
        else:
            row = self.lb_entries.currentRow()
            if 0 <= row < len(self.current_text_list):
                entry = self.current_text_list[row]
                entry.english_text = None if not text else text
                entry.status = status

        self.cb_status.setCurrentText(status)
        self.text_preview.re_draw(text)
        if self.project and self.project.current_folder:
            self.project.current_folder.current_file.needs_save = True

    def _on_notes_changed(self):
        if self._suppress_events:
            return
        text = self.tb_notes.toPlainText()
        row = self.lb_entries.currentRow()
        if 0 <= row < len(self.current_text_list):
            self.current_text_list[row].notes = text
            if self.project and self.project.current_folder:
                self.project.current_folder.current_file.needs_save = True

    def _on_status_changed(self, index):
        if self._suppress_events:
            return
        status = self.cb_status.currentText()
        if not status or status == MULTIPLE_STATUS:
            return
        if self.cb_status.findText(MULTIPLE_STATUS) >= 0:
            self.cb_status.removeItem(self.cb_status.findText(MULTIPLE_STATUS))

        is_speaker = self.tab_widget.currentIndex() == 1
        lb = self.lb_speaker if is_speaker else self.lb_entries
        entry_list = self.current_speaker_list if is_speaker else self.current_text_list

        for idx in [s.row() for s in lb.selectedIndexes()]:
            if 0 <= idx < len(entry_list):
                entry_list[idx].status = status

        if self.project and self.project.current_folder:
            self.project.current_folder.current_file.needs_save = True
        self._update_status_data()

    def _on_empty_changed(self, state):
        if self._suppress_events:
            return
        is_speaker = self.tab_widget.currentIndex() == 1
        lb = self.lb_speaker if is_speaker else self.lb_entries
        entry_list = self.current_speaker_list if is_speaker else self.current_text_list

        for idx in [s.row() for s in lb.selectedIndexes()]:
            if 0 <= idx < len(entry_list):
                entry = entry_list[idx]
                if state == Qt.Checked:
                    entry.english_text = ""
                    entry.status = "Done"
                    self.cb_status.setCurrentText("Done")
                else:
                    if entry.english_text == "":
                        entry.english_text = None
                        entry.status = "To Do"
                        self.cb_status.setCurrentText("To Do")

        if self.project and self.project.current_folder:
            self.project.current_folder.current_file.needs_save = True

    def _on_friendly_name_enter(self):
        if self.project and self.project.current_folder:
            self.project.current_folder.current_file.friendly_name = self.tb_friendly_name.text()
            self.project.current_folder.current_file.needs_save = True
            self._refresh_file_list()

    def _on_section_name_enter(self):
        if self.project and self.project.current_folder:
            idx = self.cb_sections.currentIndex()
            if idx > 0:
                self.project.current_folder.current_file.sections[idx].name = self.tb_section_name.text()
                self.project.current_folder.current_file.needs_save = True
                self._refresh_section_list()

    def _on_track_align(self, value):
        original = self._slider_base_text
        if not original or value >= self.track_align.maximum():
            self._guide_overlay.setVisible(False)
            if not original:
                return
            # Slider at max: restore original text without line breaks
            self.tb_english.blockSignals(True)
            self.tb_english.setPlainText(original)
            self.tb_english.blockSignals(False)
            self.text_preview.re_draw(original)
            return

        atlas_max = value * 30
        broken = self.text_preview.do_line_break(original, atlas_max)

        # Position guide line at the end of the first broken line, measured in
        # the textbox's own font so the bar lands exactly where text wraps.
        first_line = broken.split('\n')[0] if broken else ""
        fm = QFontMetrics(self.tb_english.font())
        doc_margin = int(self.tb_english.document().documentMargin())
        guide_x = doc_margin + fm.horizontalAdvance(first_line)

        vp = self.tb_english.viewport()
        if 0 < guide_x < vp.width():
            self._guide_overlay.setGeometry(guide_x, 0, 1, vp.height())
            self._guide_overlay.set_x(0)
            self._guide_overlay.setVisible(True)
        else:
            self._guide_overlay.setVisible(False)

        self.tb_english.blockSignals(True)
        self.tb_english.setPlainText(broken)
        self.tb_english.blockSignals(False)
        self.text_preview.re_draw(broken)

    # -------------------------------------------------------------------------
    # Status data
    # -------------------------------------------------------------------------
    def _update_status_data(self):
        if not self.project or not self.project.current_folder:
            return
        sd = self.project.current_folder.current_file.get_status_data()
        self.l_todo.setText(str(sd["To Do"]))
        self.l_editing.setText(str(sd["Edited"]))
        self.l_proof.setText(str(sd["Proofread"]))
        self.l_prob.setText(str(sd["Problematic"]))
        self.l_done.setText(str(sd["Done"]))

        if self.tab_widget.currentIndex() == 1:
            sd2 = self.project.current_folder.current_file.speakers_get_status_data()
        else:
            sd2 = self.project.current_folder.current_file.current_section.get_status_data()
        self.l_todo_s.setText(str(sd2["To Do"]))
        self.l_editing_s.setText(str(sd2["Edited"]))
        self.l_proof_s.setText(str(sd2["Proofread"]))
        self.l_prob_s.setText(str(sd2["Problematic"]))
        self.l_done_s.setText(str(sd2["Done"]))

    # -------------------------------------------------------------------------
    # Save / refresh
    # -------------------------------------------------------------------------
    def _save_all_action(self):
        if not self.project:
            return
        count = 0
        for folder in self.project.xml_folders:
            count += folder.save_changed()
        QMessageBox.information(self, "Saved", f"{count} XML file(s) written to disk.")
        self._update_displayed_entries()
        self._update_status_data()

    def _save_current_file(self):
        if self.project and self.project.current_folder:
            self.project.current_folder.current_file.save_to_disk()
            self._update_displayed_entries()
            self._update_status_data()

    def _reload_current_file(self):
        if self.project and self.project.current_folder:
            self.project.current_folder.current_file.save_to_disk()
            self._update_displayed_entries()
            self._update_status_data()

    def _reload_all_action(self):
        if not self.project:
            return
        sel_type = self.cb_file_type.currentText()
        sel_file_idx = self.cb_file_list.currentIndex()
        sel_section = self.cb_sections.currentText()
        self._load_folder(self.project.project_path)
        if sel_type:
            idx = self.cb_file_type.findText(sel_type)
            if idx >= 0:
                self.cb_file_type.setCurrentIndex(idx)
        if sel_file_idx >= 0:
            self.cb_file_list.setCurrentIndex(sel_file_idx)
        if sel_section:
            idx = self.cb_sections.findText(sel_section)
            if idx >= 0:
                self.cb_sections.setCurrentIndex(idx)
        self._update_displayed_entries()
        self._update_status_data()

    def _refresh_file(self):
        if not self.project or not self.project.current_folder:
            return
        idx = self.cb_file_list.currentIndex()
        self.project.current_folder.xml_files[idx] = \
            self.project.current_folder.load_xml(self.project.current_folder.current_file.file_path)
        self.project.current_folder.current_file = self.project.current_folder.xml_files[idx]
        self.project.current_folder.invalidate_translations()
        self._update_displayed_entries()
        self._update_status_data()

    # -------------------------------------------------------------------------
    # Search
    # -------------------------------------------------------------------------
    def _do_search(self):
        if not self.project:
            return
        text = self.tb_search.toPlainText().replace("\r\n", "\n")
        folder_filter = self.cb_file_kind_search.currentText()
        lang = self.cb_lang_search.currentText()
        exact = self.cb_exact.isChecked()
        case = self.cb_case.isChecked()
        whole = self.cb_match_whole.isChecked()

        self.list_search = self._find_translations(folder_filter, text, lang, exact, case, whole)
        self.l_entries_found.setText(f"Entries Found ({len(self.list_search)} entries)")
        self.lb_search.set_search_results(
            self.list_search, self.cb_language.currentText(), text, self.project
        )

    def _find_translations(self, folder_filter, text, language, match_whole_entry, match_case, match_whole_word):
        results = []
        if folder_filter == "All":
            for folder in self.project.xml_folders:
                results.extend(folder.search_japanese(text, match_whole_entry, match_case, match_whole_word, language))
        else:
            folder = next((f for f in self.project.xml_folders
                           if f.name.lower() == folder_filter.lower()), None)
            if folder:
                results.extend(folder.search_japanese(text, match_whole_entry, match_case, match_whole_word, language))
        return results

    def _on_search_clicked(self, item):
        if not self.list_search:
            return
        row = self.lb_search.currentRow()
        if row < 0 or row >= len(self.list_search):
            return

        for cb in (self.cb_todo, self.cb_editing, self.cb_proof, self.cb_done, self.cb_problematic):
            cb.setChecked(True)

        ef = self.list_search[row]
        idx = self.cb_file_type.findText(ef.folder)
        if idx >= 0:
            self.cb_file_type.setCurrentIndex(idx)
        self.cb_file_list.setCurrentIndex(ef.file_id)

        if ef.section == "Speaker":
            self.tab_widget.setCurrentIndex(1)
            self.lb_speaker.setCurrentRow(ef.id)
        else:
            self.tab_widget.setCurrentIndex(0)
            idx = self.cb_sections.findText("All strings")
            if idx >= 0:
                self.cb_sections.setCurrentIndex(idx)
            entry_idx = next((i for i, e in enumerate(self.current_text_list) if e is ef.entry), -1)
            if entry_idx >= 0:
                self.lb_entries.setCurrentRow(entry_idx)

    def _clear_other_translations(self):
        self.other_translations = []
        self.context_translations = []
        self.lb_distinct.set_search_results([], self.cb_language.currentText(), "", self.project)
        self.lb_context.set_entries([], self.cb_language.currentText())
        self.lbl_distinct.setText("Distinct Translations (0)")
        self.l_other_translations.setText("")
        self.l_linebreak.setText("")
        self.l_other_translations.setStyleSheet("color: green;")
        self.l_linebreak.setStyleSheet("color: green;")

    def _show_other_translations(self):
        if not self.project:
            return
        jp_text = self.tb_japanese.toPlainText()
        if not jp_text:
            self._clear_other_translations()
            return

        en_text = self.tb_english.toPlainText()
        translation = en_text if en_text else jp_text
        translation = translation.replace("\r\n", "\n")
        jp_norm = jp_text.replace("\r\n", "\n")

        found = self._find_translations("All", jp_norm, "Japanese", True, False, False)
        self.other_translations = [
            ef for ef in found
            if (ef.entry.japanese_text or "").replace("\r\n", "\n") == jp_norm
            and (ef.entry.english_text or "").replace("\r\n", "\n") != translation
        ]

        cleaned = en_text.replace("\r\n", "").replace(" ", "")
        diff_lb = [
            ef for ef in found
            if ef.entry.english_text is not None
            and ef.entry.english_text.replace("\n", "").replace(" ", "") == cleaned
            and ef.entry.english_text != translation
        ]
        for ef in diff_lb:
            ef.category = "Linebreak"
        self.other_translations.extend(diff_lb)

        has_others = len(self.other_translations) > 0
        has_lb = len(diff_lb) > 0
        self.l_other_translations.setStyleSheet("color: red;" if has_others else "color: green;")
        self.l_linebreak.setStyleSheet("color: red;" if has_lb else "color: green;")

        if self.nb_japanese_duplicate > 0:
            distinct = len(set(ef.entry.english_text for ef in self.other_translations))
            self.l_other_translations.setText(f"({distinct} other/missing translation(s) found)")
            self.l_linebreak.setText(f"({len(diff_lb)} linebreak(s) different found)")
        else:
            self.l_other_translations.setText("")
            self.l_linebreak.setText("")

        self.lb_distinct.set_search_results(
            self.other_translations, self.cb_language.currentText(), "", self.project
        )
        self.lbl_distinct.setText(f"Distinct Translations ({len(self.other_translations)})")
        self.context_translations = []
        self.lb_context.set_entries([], self.cb_language.currentText())

    def _on_distinct_selected(self, row):
        if row < 0 or row >= len(self.other_translations):
            return
        ef = self.other_translations[row]
        folder_id = self.project.get_folder_id(ef.folder)
        xml_file = self.project.xml_folders[folder_id].xml_files[ef.file_id]
        sect = next((s for s in xml_file.sections if s.name == ef.section), None)
        if sect is None:
            return
        entries = sect.entries
        ids = [ef.id - 1, ef.id, ef.id + 1]
        context = [e for e in entries if e.id in ids]
        self.context_translations = context
        self.lb_context.set_entries(context, self.cb_language.currentText())

    # -------------------------------------------------------------------------
    # Batch operations
    # -------------------------------------------------------------------------
    def _set_file_as_done(self):
        if not self.project or not self.project.current_folder:
            return
        for sect in self.project.current_folder.current_file.sections:
            if sect.name != "All strings":
                for entry in sect.entries:
                    entry.status = "Done"
        self._refresh_file_list()

    def _set_section_as_done(self):
        if not self.project or not self.project.current_folder:
            return
        idx = self.cb_sections.currentIndex()
        if idx == 0:
            return
        for entry in self.project.current_folder.current_file.sections[idx].entries:
            entry.status = "Done"
        self._refresh_file_list()

    # -------------------------------------------------------------------------
    # CSV export
    # -------------------------------------------------------------------------
    def _export_csv(self):
        if not self.project or not self.project.current_folder:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Export CSV", "", "CSV Files (*.csv)")
        if path:
            self.project.current_folder.current_file.save_as_csv(path)
            QMessageBox.information(self, "Exported", "File exported successfully.")

    # -------------------------------------------------------------------------
    # ISO packing
    # -------------------------------------------------------------------------
    def _tor_extract(self):
        QMessageBox.information(self, "TOR", "Extraction of Rebirth's files is in progress.\nYou can still continue other work in the meantime")
        gc = self.config.get_game_config("TOR")
        py_lib = os.path.join(gc.last_folder_path, "..", "..", "..", "PythonLib")
        self.packing.call_python(self.config.python_location, py_lib, "TOR", "unpack",
                                 f'Init --iso "{gc.iso_path}"', "Extraction of the files")

    def _ndx_extract(self):
        QMessageBox.information(self, "NDX", "Extraction of NDX's files is in progress.\nYou can still continue other work in the meantime")
        gc = self.config.get_game_config("NDX")
        py_lib = os.path.join(gc.last_folder_path, "..", "..", "..", "PythonLib")
        self.packing.call_python(self.config.python_location, py_lib, "NDX", "unpack",
                                 f'Init --iso "{gc.iso_path}"', "Extraction of the files")

    # -------------------------------------------------------------------------
    # Dialogs
    # -------------------------------------------------------------------------
    def _open_setup(self):
        dlg = SetupDialog(self, self.config, self.packing)
        dlg.exec_()

    def _open_hex_dialog(self):
        dlg = HexToJapaneseDialog(self)
        dlg.show()

    # -------------------------------------------------------------------------
    # Keyboard shortcuts — Ctrl+Down/Up, Ctrl+L, Ctrl+S, Ctrl+E, Ctrl+C
    # -------------------------------------------------------------------------
    def keyPressEvent(self, event):
        if event.modifiers() & Qt.ControlModifier:
            key = event.key()
            is_speaker = self.tab_widget.currentIndex() == 1
            lb = self.lb_speaker if is_speaker else self.lb_entries

            if key == Qt.Key_Down:
                if event.modifiers() & Qt.AltModifier:
                    if self.cb_file_list.currentIndex() < self.cb_file_list.count() - 1:
                        self.cb_file_list.setCurrentIndex(self.cb_file_list.currentIndex() + 1)
                else:
                    row = lb.currentRow()
                    if row < lb.count() - 1:
                        lb.setCurrentRow(row + 1)
                    self.tb_english.setFocus()
                    cursor = self.tb_english.textCursor()
                    cursor.movePosition(cursor.End)
                    self.tb_english.setTextCursor(cursor)
                event.accept()

            elif key == Qt.Key_Up:
                if event.modifiers() & Qt.AltModifier:
                    if self.cb_file_list.currentIndex() > 0:
                        self.cb_file_list.setCurrentIndex(self.cb_file_list.currentIndex() - 1)
                else:
                    row = lb.currentRow()
                    if row > 0:
                        lb.setCurrentRow(row - 1)
                    self.tb_english.setFocus()
                    cursor = self.tb_english.textCursor()
                    cursor.movePosition(cursor.End)
                    self.tb_english.setTextCursor(cursor)
                event.accept()

            elif key == Qt.Key_L:
                if not self.tb_english.toPlainText().strip():
                    self.tb_english.setPlainText(self.tb_japanese.toPlainText())
                event.accept()

            elif key == Qt.Key_S:
                self.btn_save_all.click()
                event.accept()

            elif key == Qt.Key_E:
                if self.cb_empty.isEnabled():
                    self.cb_empty.setChecked(not self.cb_empty.isChecked())
                event.accept()

            elif key == Qt.Key_C and lb.hasFocus():
                selected_rows = [s.row() for s in lb.selectedIndexes()]
                entry_list = self.current_speaker_list if is_speaker else self.current_text_list
                if len(selected_rows) > 1:
                    texts = [self._strip_tags(entry_list[r].japanese_text or "") for r in selected_rows]
                    QApplication.clipboard().setText("\n".join(texts))
                else:
                    QApplication.clipboard().setText(self._strip_tags(self.tb_japanese.toPlainText()))
                event.accept()
            else:
                super().keyPressEvent(event)
        else:
            super().keyPressEvent(event)
