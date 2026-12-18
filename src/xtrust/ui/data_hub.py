from typing import Any
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QPushButton, QLabel, QFileDialog,
                               QTableWidget, QTableWidgetItem, QProgressBar, QHBoxLayout, QFrame, QHeaderView, QTabWidget)
from PySide6.QtCore import QThread, Signal
from xtrust.application.data_hub import profile_file


class ProfileThread(QThread):
    result = Signal(object)
    failed = Signal(str)
    progress = Signal(int)

    def __init__(self, path: str, parent: QWidget):
        super().__init__(parent)
        self.path = path
        self.retain_records = False

    def run(self) -> None:
        try:
            self.result.emit(profile_file(self.path, cancelled=self.isInterruptionRequested,
                                          progress=self.progress.emit, retain_records=self.retain_records))
        except Exception as exc:
            self.failed.emit(str(exc))


class DataHub(QWidget):
    profile_changed = Signal(object)

    def __init__(self) -> None:
        super().__init__()
        self.worker: ProfileThread | None = None
        self.data: dict[str, Any] | None = None
        self.lang = 'en'
        self.setAcceptDrops(True)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        actions = QHBoxLayout()
        self.open = QPushButton()
        self.open.clicked.connect(self.choose)
        self.open.setObjectName("primary")
        actions.addWidget(self.open)
        self.cancel = QPushButton()
        self.cancel.setEnabled(False)
        self.cancel.clicked.connect(self.stop)
        actions.addWidget(self.cancel)
        actions.addStretch()
        layout.addLayout(actions)
        cards = QHBoxLayout()
        self.metrics = []
        for _ in range(4):
            card = QFrame()
            card.setObjectName("surface")
            stack = QVBoxLayout(card)
            label = QLabel()
            label.setObjectName("muted")
            value = QLabel("—")
            value.setObjectName("metric")
            stack.addWidget(label)
            stack.addWidget(value)
            self.metrics.append((label, value))
            cards.addWidget(card, 1)
        layout.addLayout(cards)
        self.summary = QLabel()
        self.summary.setWordWrap(True)
        layout.addWidget(self.summary)
        self.progress = QProgressBar()
        layout.addWidget(self.progress)
        self.quality = QLabel()
        self.quality.setWordWrap(True)
        self.quality.setObjectName("muted")
        layout.addWidget(self.quality)
        self.tabs = QTabWidget()
        self.profile = QTableWidget()
        self.profile.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.profile.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table = QTableWidget()
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.setSortingEnabled(True)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.table.horizontalHeader().setDefaultSectionSize(145)
        self.tabs.addTab(self.table, "Preview")
        self.tabs.addTab(self.profile, "Quality")
        layout.addWidget(self.tabs, 1)
        self.set_language('en')

    def set_language(self, lang: str) -> None:
        self.lang = lang
        labels = ("Satır", "Sütun", "Eksik hücre", "Tekrar") if lang == "tr" else ("Rows", "Columns", "Missing cells", "Duplicates")
        for (label, _), text in zip(self.metrics, labels):
            label.setText(text)
        self.tabs.setTabText(0, "Veri önizleme" if lang == "tr" else "Dataset preview")
        self.tabs.setTabText(1, "Sütun kalitesi" if lang == "tr" else "Column quality")
        self.open.setText('CSV aç / sürükle bırak' if lang == 'tr' else 'Open / drop CSV')
        self.cancel.setText('İptal' if lang == 'tr' else 'Cancel')
        if self.data is not None:
            self.display(self.data)

    def dragEnterEvent(self, event):
        urls = event.mimeData().urls()
        if len(urls) == 1 and urls[0].isLocalFile() and urls[0].toLocalFile().lower().endswith(('.csv', '.tsv')):
            event.acceptProposedAction()

    def dropEvent(self, event):
        urls = event.mimeData().urls()
        if len(urls) == 1 and urls[0].isLocalFile():
            self.load(urls[0].toLocalFile())
            event.acceptProposedAction()

    def stop(self) -> None:
        if self.worker and self.worker.isRunning():
            self.worker.requestInterruption()

    def choose(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, self.open.text(), '', 'CSV (*.csv *.tsv)')
        if path:
            self.load(path)

    def load(self, path: str) -> None:
        if self.worker and self.worker.isRunning():
            return
        if self.worker:
            self.worker.deleteLater()
        self.data = None
        self.profile_changed.emit(None)
        for _, value in self.metrics:
            value.setText("—")
        self.profile.clear()
        self.profile.setRowCount(0)
        self.table.clear()
        self.table.setRowCount(0)
        self.quality.clear()
        self.progress.setValue(0)
        self.open.setEnabled(False)
        self.cancel.setEnabled(True)
        self.summary.setText('Reading / Okunuyor…')
        self.worker = ProfileThread(path, self)
        self.worker.result.connect(self.display)
        self.worker.failed.connect(self.failure)
        self.worker.progress.connect(self.progress.setValue)
        self.worker.finished.connect(self.finished)
        self.worker.start()

    def failure(self, message: str) -> None:
        self.progress.setValue(0)
        self.summary.setText(message)

    def finished(self) -> None:
        self.open.setEnabled(True)
        self.cancel.setEnabled(False)

    def display(self, data: dict[str, Any]) -> None:
        self.data = data
        labels = ('Satır', 'Sütun', 'Tekrar', 'Eksik', 'Keşif') if self.lang == 'tr' else ('Rows', 'Columns', 'Duplicates', 'Missing', 'Exploratory')
        for (_, value), number in zip(self.metrics, (data['rows'], len(data['columns']), sum(data['missing']), data['duplicates'])):
            value.setText(f"{number:,}")
        self.summary.setText(f"{labels[4]}  •  {data['encoding']}  •  {data['bytes']:,} B  •  SHA-256: {data['sha256'][:12]}…")
        self.summary.setToolTip(data['sha256'])
        self.quality.setText(("Önizleme: ilk 100 satıra kadar" if self.lang == 'tr' else "Preview: up to first 100 rows"))
        self.table.setSortingEnabled(False)
        self.table.setColumnCount(len(data['columns']))
        self.table.setHorizontalHeaderLabels(data['columns'])
        self.table.setRowCount(len(data['preview']))
        for i,row in enumerate(data['preview']):
            for j,value in enumerate(row):
                self.table.setItem(i,j,QTableWidgetItem(value))
        self.table.setSortingEnabled(True)
        self.profile.setColumnCount(4)
        self.profile.setHorizontalHeaderLabels(['Sütun','Tip','Eksik','Sonlu olmayan'] if self.lang == 'tr' else ['Column','Type','Missing','Nonfinite'])
        self.profile.setRowCount(len(data['columns']))
        for i,(name,kind,missing,nonfinite) in enumerate(zip(data['columns'],data['types'],data['missing'],data['nonfinite'])):
            self.profile.setItem(i,0,QTableWidgetItem(name))
            self.profile.setItem(i,1,QTableWidgetItem(kind))
            bar = QProgressBar()
            bar.setRange(0,data['rows'])
            bar.setValue(missing)
            bar.setFormat(f"{missing} ({missing/data['rows']:.1%})")
            self.profile.setCellWidget(i,2,bar)
            self.profile.setItem(i,3,QTableWidgetItem(str(nonfinite)))
        self.profile_changed.emit(data)
