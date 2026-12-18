"""Presentation-only language and theme definitions."""

from xtrust.domain.state import State

MODULES = (
    ("Data Hub", "Veri Merkezi"),
    ("Data Analysis", "Veri Analizi"),
    ("Intelligent Preprocessing", "Akıllı Ön İşleme"),
    ("Smart Advisor", "Akıllı Danışman"),
    ("ML Model Selection", "ML Model Seçimi"),
    ("Hyperparameter Optimization", "Hiperparametre Optimizasyonu"),
    ("AutoML Engine", "AutoML Motoru"),
    ("Model Arena", "Model Arenası"),
    ("Explainable AI", "Açıklanabilir Yapay Zekâ"),
    ("Robustness Lab", "Dayanıklılık Laboratuvarı"),
    ("Fairness Lab", "Adalet Laboratuvarı"),
    ("Uncertainty Lab", "Belirsizlik Laboratuvarı"),
    ("Experiment Manager", "Deney Yöneticisi"),
    ("Scientific Report Center", "Bilimsel Rapor Merkezi"),
    ("Settings & Diagnostics", "Ayarlar ve Tanılama"),
)
TEXT = {
    "pending": (
        "Data Hub preview candidate; other scientific modules are unavailable.",
        "Veri Merkezi önizleme adayı; diğer bilimsel modüller kullanılamaz.",
    ),
    "advisor": ("Smart Advisor", "Akıllı Danışman"),
    "advice": (
        "Run infrastructure diagnostics. Scientific guidance is not implemented.",
        "Altyapı tanılamasını çalıştırın. Bilimsel danışmanlık henüz geliştirilmedi.",
    ),
    "theme": ("Change theme", "Temayı değiştir"),
    "nav": ("Toggle navigation", "Menüyü aç/kapat"),
    "guided": ("Smart Guided", "Akıllı Rehberli"),
    "auto": ("Automatic", "Otomatik"),
    "expert": ("Expert", "Uzman"),
    "start": ("Run diagnostics", "Tanılamayı çalıştır"),
    "cancel": ("Cancel", "İptal"),
}


def tr(key: str, language: str) -> str:
    if language not in ("en", "tr"):
        raise ValueError("Unsupported language")
    return TEXT[key][int(language == "tr")]


def theme(dark: bool) -> str:
    bg, panel, elevated, accent, fg, secondary = (
        ("#0B1220", "#142134", "#1B2C43", "#5EEAD4", "#F1F5F9", "#B7C6D8")
        if dark
        else ("#F4F7FA", "#FFFFFF", "#E9EFF5", "#087F78", "#10243A", "#42566C")
    )
    return f"""QWidget {{background:{bg};color:{fg};font-family:Segoe UI;font-size:14px;}}
    QFrame#surface,QListWidget,QComboBox,QPushButton {{background:{panel};border:1px solid {elevated};border-radius:8px;padding:8px;}}
    QLabel#heading {{font-size:24px;font-weight:600;}} QLabel#muted {{color:{secondary};}}
    QListWidget::item {{padding:9px;}} QListWidget::item:selected {{background:{elevated};color:{accent};}}
    QPushButton:hover,QPushButton:focus,QComboBox:focus {{border:1px solid {accent};}}
    QLabel#brand {{font-size:27px;font-weight:700;color:{accent};padding:10px;}}
    QLabel#metric {{font-size:30px;font-weight:700;color:{accent};}}
    QLabel#section {{font-size:17px;font-weight:600;}}
    QPushButton#primary {{background:{accent};color:{bg};font-weight:700;padding:10px 22px;}}
    QTableWidget {{background:{panel};alternate-background-color:{elevated};gridline-color:{elevated};border:1px solid {elevated};border-radius:6px;}}
    QHeaderView::section {{background:{elevated};color:{fg};padding:8px;border:0;}}
    QTabBar::tab {{background:{panel};padding:10px 18px;color:{secondary};}}
    QTabBar::tab:selected {{color:{accent};border-bottom:2px solid {accent};}}
    QTabWidget::pane {{border:1px solid {elevated};}}
    QStatusBar {{background:{panel};color:{secondary};}}
    QPushButton:disabled {{color:{secondary};}} QProgressBar {{border:1px solid {elevated};border-radius:5px;text-align:center;}}
    QProgressBar::chunk {{background:{accent};}}"""


STATE_TEXT = dict(
    zip(
        State,
        (
            "ÇALIŞTIRILMADI",
            "HAZIR",
            "ÇALIŞIYOR",
            "TAMAMLANDI",
            "KISMİ",
            "GÜNCELLİĞİNİ YİTİRDİ",
            "İPTAL EDİLDİ",
            "SÜRE SINIRI",
            "BAŞARISIZ",
            "DESTEKLENMİYOR",
        ),
        strict=True,
    )
)
TEXT.update(
    {
        "diagnostics": ("Infrastructure diagnostics", "Altyapı tanılaması"),
        "unavailable": ("CPU / RAM: unavailable", "CPU / RAM: ölçülemiyor"),
        "cancelling": ("Cancellation requested", "İptal istendi"),
    }
)


def state_text(state: State, language: str) -> str:
    if language not in ("en", "tr"):
        raise ValueError("Unsupported language")
    return STATE_TEXT[state] if language == "tr" else state.value
