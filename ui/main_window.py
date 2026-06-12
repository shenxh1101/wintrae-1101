from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QStackedWidget,
    QPushButton, QLabel, QFrame, QButtonGroup, QMessageBox, QApplication
)
from PySide6.QtCore import Qt, QSize, Signal
from PySide6.QtGui import QIcon, QFont, QColor, QPalette, QPixmap, QPainter
from ui.ingredient_window import IngredientWindow
from ui.recipe_window import RecipeWindow
from ui.cost_window import CostWindow
from ui.prep_window import PrepWindow
from ui.dashboard_window import DashboardWindow
from db.database import Database


class NavButton(QPushButton):
    def __init__(self, text, icon_text="", parent=None):
        super().__init__(parent)
        self.icon_text = icon_text
        self.setText(text)
        self.setCheckable(True)
        self.setMinimumHeight(56)
        self.setCursor(Qt.PointingHandCursor)
        self.setStyleSheet("""
            NavButton {
                border: none;
                border-left: 4px solid transparent;
                background-color: transparent;
                color: #607D8B;
                text-align: left;
                padding-left: 20px;
                font-size: 15px;
            }
            NavButton:hover {
                background-color: #ECEFF1;
                color: #37474F;
            }
            NavButton:checked {
                background-color: #E3F2FD;
                color: #1976D2;
                border-left: 4px solid #1976D2;
                font-weight: bold;
            }
        """)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.db = Database()
        self.setWindowTitle("咖啡馆菜单规划与备料系统")
        self.setMinimumSize(1200, 800)
        self.resize(1400, 900)
        
        self._init_ui()
        self._init_windows()
        self._apply_style()
    
    def _init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        sidebar = QFrame()
        sidebar.setFixedWidth(220)
        sidebar.setStyleSheet("background-color: #FAFAFA; border-right: 1px solid #E0E0E0;")
        
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(0, 0, 0, 0)
        sidebar_layout.setSpacing(0)
        
        logo_label = QLabel("☕ 咖啡馆管理")
        logo_label.setStyleSheet("""
            font-size: 20px;
            font-weight: bold;
            color: #5D4037;
            padding: 24px 20px;
            background-color: #FFF8E1;
            border-bottom: 1px solid #E0E0E0;
        """)
        sidebar_layout.addWidget(logo_label)
        
        nav_label = QLabel("功能模块")
        nav_label.setStyleSheet("""
            font-size: 12px;
            color: #90A4AE;
            padding: 16px 20px 8px;
            text-transform: uppercase;
            letter-spacing: 1px;
        """)
        sidebar_layout.addWidget(nav_label)
        
        self.nav_group = QButtonGroup(self)
        self.nav_group.setExclusive(True)
        
        self.btn_dashboard = NavButton("经营看板", "📊")
        self.btn_ingredient = NavButton("原料库", "📦")
        self.btn_recipe = NavButton("配方编辑", "📝")
        self.btn_cost = NavButton("成本测算", "💰")
        self.btn_prep = NavButton("备料清单", "📋")
        
        self.nav_group.addButton(self.btn_dashboard, 0)
        self.nav_group.addButton(self.btn_ingredient, 1)
        self.nav_group.addButton(self.btn_recipe, 2)
        self.nav_group.addButton(self.btn_cost, 3)
        self.nav_group.addButton(self.btn_prep, 4)
        
        sidebar_layout.addWidget(self.btn_dashboard)
        sidebar_layout.addWidget(self.btn_ingredient)
        sidebar_layout.addWidget(self.btn_recipe)
        sidebar_layout.addWidget(self.btn_cost)
        sidebar_layout.addWidget(self.btn_prep)
        
        sidebar_layout.addStretch()
        
        store_name = self.db.get_setting('store_name', '我的咖啡馆')
        store_label = QLabel(f"🏪 {store_name}")
        store_label.setStyleSheet("""
            font-size: 13px;
            color: #78909C;
            padding: 16px 20px;
            border-top: 1px solid #E0E0E0;
        """)
        sidebar_layout.addWidget(store_label)
        
        main_layout.addWidget(sidebar)
        
        content_area = QWidget()
        content_layout = QVBoxLayout(content_area)
        content_layout.setContentsMargins(0, 0, 0, 0)
        
        header = QFrame()
        header.setFixedHeight(56)
        header.setStyleSheet("""
            background-color: white;
            border-bottom: 1px solid #E0E0E0;
        """)
        
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(24, 0, 24, 0)
        
        self.title_label = QLabel("经营看板")
        self.title_label.setStyleSheet("font-size: 18px; font-weight: bold; color: #263238;")
        header_layout.addWidget(self.title_label)
        
        header_layout.addStretch()
        
        self.subtitle_label = QLabel("")
        self.subtitle_label.setStyleSheet("font-size: 13px; color: #78909C;")
        header_layout.addWidget(self.subtitle_label)
        
        content_layout.addWidget(header)
        
        self.stacked_widget = QStackedWidget()
        content_layout.addWidget(self.stacked_widget, 1)
        
        main_layout.addWidget(content_area, 1)
        
        self.nav_group.buttonClicked.connect(self._on_nav_clicked)
        self.btn_dashboard.setChecked(True)
    
    def _init_windows(self):
        self.dashboard_window = DashboardWindow()
        self.ingredient_window = IngredientWindow()
        self.recipe_window = RecipeWindow()
        self.cost_window = CostWindow()
        self.prep_window = PrepWindow()
        
        self.stacked_widget.addWidget(self.dashboard_window)
        self.stacked_widget.addWidget(self.ingredient_window)
        self.stacked_widget.addWidget(self.recipe_window)
        self.stacked_widget.addWidget(self.cost_window)
        self.stacked_widget.addWidget(self.prep_window)
        
        self.ingredient_window.data_changed.connect(self._on_data_changed)
        self.recipe_window.data_changed.connect(self._on_data_changed)
        self.cost_window.data_changed.connect(self._on_data_changed)
        self.prep_window.data_changed.connect(self._on_data_changed)
        self.dashboard_window.data_changed.connect(self._on_data_changed)
    
    def _on_nav_clicked(self, button):
        index = self.nav_group.id(button)
        self.stacked_widget.setCurrentIndex(index)
        
        titles = [
            ("经营看板", "实时掌握经营状况"),
            ("原料库", "管理所有原料和库存"),
            ("配方编辑", "创建和维护饮品配方"),
            ("成本测算", "计算成本和毛利"),
            ("备料清单", "生成备料和采购计划"),
        ]
        
        if 0 <= index < len(titles):
            self.title_label.setText(titles[index][0])
            self.subtitle_label.setText(titles[index][1])
        
        current_widget = self.stacked_widget.currentWidget()
        if hasattr(current_widget, 'refresh'):
            current_widget.refresh()
    
    def _on_data_changed(self):
        pass
    
    def _apply_style(self):
        self.setStyleSheet("""
            QMainWindow {
                background-color: #F5F5F5;
            }
            QTableWidget {
                background-color: white;
                border: 1px solid #E0E0E0;
                border-radius: 4px;
                gridline-color: #EEEEEE;
            }
            QTableWidget::item {
                padding: 6px 4px;
            }
            QHeaderView::section {
                background-color: #FAFAFA;
                padding: 10px 8px;
                border: none;
                border-bottom: 1px solid #E0E0E0;
                font-weight: bold;
                color: #546E7A;
            }
            QPushButton {
                background-color: #1976D2;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                font-size: 13px;
            }
            QPushButton:hover {
                background-color: #1565C0;
            }
            QPushButton:pressed {
                background-color: #0D47A1;
            }
            QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QDateEdit, QTextEdit {
                border: 1px solid #CFD8DC;
                border-radius: 4px;
                padding: 6px 10px;
                background-color: white;
                selection-background-color: #BBDEFB;
            }
            QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus, QDateEdit:focus, QTextEdit:focus {
                border: 1px solid #1976D2;
            }
            QGroupBox {
                border: 1px solid #E0E0E0;
                border-radius: 6px;
                margin-top: 12px;
                padding-top: 16px;
                background-color: white;
                font-weight: bold;
                color: #455A64;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 12px;
                padding: 0 8px;
            }
            QTabWidget::pane {
                border: 1px solid #E0E0E0;
                border-radius: 4px;
                top: -1px;
            }
            QTabBar::tab {
                background-color: #FAFAFA;
                border: 1px solid #E0E0E0;
                border-bottom: none;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
                padding: 8px 20px;
                margin-right: 2px;
                color: #607D8B;
            }
            QTabBar::tab:selected {
                background-color: white;
                color: #1976D2;
                font-weight: bold;
            }
            QListWidget {
                border: 1px solid #E0E0E0;
                border-radius: 4px;
                background-color: white;
            }
            QListWidget::item {
                padding: 8px 12px;
                border-bottom: 1px solid #F5F5F5;
            }
            QListWidget::item:selected {
                background-color: #E3F2FD;
                color: #1565C0;
            }
            QCheckBox {
                spacing: 8px;
            }
            QCheckBox::indicator {
                width: 18px;
                height: 18px;
                border-radius: 3px;
                border: 2px solid #90A4AE;
            }
            QCheckBox::indicator:checked {
                background-color: #1976D2;
                border: 2px solid #1976D2;
            }
            QScrollBar:vertical {
                width: 8px;
                background-color: transparent;
            }
            QScrollBar::handle:vertical {
                background-color: #BDBDBD;
                border-radius: 4px;
                min-height: 30px;
            }
            QScrollBar::handle:vertical:hover {
                background-color: #9E9E9E;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0;
            }
            QScrollBar:horizontal {
                height: 8px;
                background-color: transparent;
            }
            QScrollBar::handle:horizontal {
                background-color: #BDBDBD;
                border-radius: 4px;
                min-width: 30px;
            }
            QScrollBar::handle:horizontal:hover {
                background-color: #9E9E9E;
            }
            QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
                width: 0;
            }
        """)
    
    def closeEvent(self, event):
        self.db.close()
        event.accept()
