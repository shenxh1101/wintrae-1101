from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTableWidget, QTableWidgetItem,
    QPushButton, QLineEdit, QComboBox, QLabel, QDialog, QFormLayout,
    QMessageBox, QHeaderView, QGroupBox, QGridLayout, QFrame,
    QAbstractItemView, QDateEdit, QSpinBox, QCheckBox, QFileDialog,
    QProgressBar, QScrollArea, QSizePolicy
)
from PySide6.QtCore import Qt, Signal, QDate
from PySide6.QtGui import QColor, QBrush, QFont, QLinearGradient, QPainter, QPen
from db.database import Database
from datetime import date, timedelta
import csv
import os


class SalesImportDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.db = Database()
        self.setWindowTitle("导入销售数据")
        self.setMinimumSize(500, 400)
        self._init_ui()
    
    def _init_ui(self):
        layout = QVBoxLayout()
        
        file_group = QGroupBox("选择文件")
        file_layout = QHBoxLayout()
        
        self.file_edit = QLineEdit()
        self.file_edit.setPlaceholderText("选择CSV文件...")
        file_layout.addWidget(self.file_edit, 1)
        
        self.browse_btn = QPushButton("浏览...")
        self.browse_btn.clicked.connect(self._browse_file)
        file_layout.addWidget(self.browse_btn)
        
        file_group.setLayout(file_layout)
        layout.addWidget(file_group)
        
        format_group = QGroupBox("文件格式说明")
        format_layout = QVBoxLayout()
        format_label = QLabel(
            "CSV文件格式要求：\n"
            "- 第一行为表头，包含：日期,饮品,杯型,数量,销售额\n"
            "- 日期格式：YYYY-MM-DD\n"
            "- 饮品名称需与系统中配方名称一致\n"
            "- 杯型：小杯/中杯/大杯"
        )
        format_label.setStyleSheet("color: #666; font-size: 12px;")
        format_layout.addWidget(format_label)
        format_group.setLayout(format_layout)
        layout.addWidget(format_group)
        
        preview_group = QGroupBox("数据预览")
        preview_layout = QVBoxLayout()
        
        self.preview_table = QTableWidget()
        self.preview_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        preview_layout.addWidget(self.preview_table)
        
        preview_group.setLayout(preview_layout)
        layout.addWidget(preview_group, 1)
        
        self.import_btn = QPushButton("开始导入")
        self.import_btn.clicked.connect(self._import_data)
        self.import_btn.setEnabled(False)
        layout.addWidget(self.import_btn)
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)
        
        btn_layout = QHBoxLayout()
        self.close_btn = QPushButton("关闭")
        self.close_btn.clicked.connect(self.accept)
        btn_layout.addStretch()
        btn_layout.addWidget(self.close_btn)
        layout.addLayout(btn_layout)
        
        self.setLayout(layout)
        
        self._csv_data = []
    
    def _browse_file(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择CSV文件", "", "CSV文件 (*.csv)"
        )
        if file_path:
            self.file_edit.setText(file_path)
            self._load_preview(file_path)
    
    def _load_preview(self, file_path):
        try:
            with open(file_path, 'r', encoding='utf-8-sig') as f:
                reader = csv.reader(f)
                rows = list(reader)
            
            if not rows:
                QMessageBox.warning(self, "提示", "文件为空")
                return
            
            self._csv_data = rows[1:]
            
            self.preview_table.setColumnCount(len(rows[0]))
            self.preview_table.setHorizontalHeaderLabels(rows[0])
            
            display_rows = min(10, len(self._csv_data))
            self.preview_table.setRowCount(display_rows)
            
            for i in range(display_rows):
                for j, cell in enumerate(self._csv_data[i]):
                    self.preview_table.setItem(i, j, QTableWidgetItem(cell))
            
            self.preview_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
            self.import_btn.setEnabled(True)
            
        except Exception as e:
            QMessageBox.critical(self, "错误", f"读取文件失败: {str(e)}")
    
    def _import_data(self):
        if not self._csv_data:
            return
        
        recipes = self.db.get_all_recipes()
        recipe_map = {r['name']: r['id'] for r in recipes}
        
        cup_sizes = self.db.get_cup_sizes()
        cup_map = {c['name']: c['id'] for c in cup_sizes}
        
        self.progress_bar.setVisible(True)
        self.progress_bar.setMaximum(len(self._csv_data))
        
        success_count = 0
        error_count = 0
        errors = []
        
        for i, row in enumerate(self._csv_data):
            self.progress_bar.setValue(i + 1)
            
            try:
                if len(row) < 4:
                    error_count += 1
                    errors.append(f"第{i+2}行: 数据列数不足")
                    continue
                
                sale_date = row[0].strip()
                recipe_name = row[1].strip()
                cup_name = row[2].strip()
                quantity = int(float(row[3].strip()))
                
                if recipe_name not in recipe_map:
                    error_count += 1
                    errors.append(f"第{i+2}行: 找不到饮品 '{recipe_name}'")
                    continue
                
                if cup_name not in cup_map:
                    error_count += 1
                    errors.append(f"第{i+2}行: 找不到杯型 '{cup_name}'")
                    continue
                
                recipe_id = recipe_map[recipe_name]
                cup_size_id = cup_map[cup_name]
                
                cost = self.db.calculate_recipe_cost(recipe_id, cup_size_id) * quantity
                
                revenue = 0
                if len(row) >= 5 and row[4].strip():
                    revenue = float(row[4].strip())
                else:
                    recipe = self.db.get_recipe(recipe_id)
                    if recipe:
                        cup = self.db.get_cup_size(cup_size_id)
                        if cup:
                            revenue = recipe['base_price'] * cup['multiplier'] * quantity
                
                self.db.add_sales_data(
                    sale_date=sale_date,
                    recipe_id=recipe_id,
                    cup_size_id=cup_size_id,
                    quantity=quantity,
                    revenue=round(revenue, 2),
                    cost=round(cost, 2),
                )
                
                success_count += 1
                
            except Exception as e:
                error_count += 1
                errors.append(f"第{i+2}行: {str(e)}")
        
        QMessageBox.information(
            self, "导入完成",
            f"成功导入: {success_count} 条\n"
            f"失败: {error_count} 条\n"
            + (f"\n错误详情:\n" + "\n".join(errors[:5]) + ("\n..." if len(errors) > 5 else "") if errors else "")
        )


class SalesTrendDialog(QDialog):
    def __init__(self, recipe_id: int, cup_size_id: int, recipe_name: str, 
                 cup_size_name: str, days: int = 14, parent=None):
        super().__init__(parent)
        self.db = Database()
        self.recipe_id = recipe_id
        self.cup_size_id = cup_size_id
        self.recipe_name = recipe_name
        self.cup_size_name = cup_size_name
        self.days = days
        self.setWindowTitle(f"销售趋势 - {recipe_name} ({cup_size_name})")
        self.setMinimumSize(700, 450)
        self._init_ui()
        self._refresh_data()

    def _init_ui(self):
        layout = QVBoxLayout()

        summary_layout = QHBoxLayout()
        self.summary_label = QLabel("")
        self.summary_label.setStyleSheet("font-size: 14px; font-weight: bold;")
        summary_layout.addWidget(self.summary_label)
        summary_layout.addStretch()
        layout.addLayout(summary_layout)

        chart_group = QGroupBox(f"最近 {self.days} 天销售趋势")
        chart_layout = QVBoxLayout()
        self.chart = BarChartWidget()
        chart_layout.addWidget(self.chart)
        chart_group.setLayout(chart_layout)
        layout.addWidget(chart_group, 1)

        table_group = QGroupBox("每日明细")
        table_layout = QVBoxLayout()
        self.detail_table = QTableWidget()
        self.detail_table.setColumnCount(5)
        self.detail_table.setHorizontalHeaderLabels(["日期", "销量(杯)", "销售额(元)", "成本(元)", "毛利(元)"])
        self.detail_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.detail_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.detail_table.setAlternatingRowColors(True)
        table_layout.addWidget(self.detail_table)
        table_group.setLayout(table_layout)
        layout.addWidget(table_group, 1)

        btn_layout = QHBoxLayout()
        close_btn = QPushButton("关闭")
        close_btn.clicked.connect(self.accept)
        btn_layout.addStretch()
        btn_layout.addWidget(close_btn)
        layout.addLayout(btn_layout)

        self.setLayout(layout)

    def _refresh_data(self):
        trend_data = self.db.get_daily_sales_trend(
            self.recipe_id, self.cup_size_id, self.days
        )

        total_qty = sum(d['quantity'] for d in trend_data)
        total_rev = sum(d['revenue'] for d in trend_data)
        total_cost = sum(d['cost'] for d in trend_data)
        total_profit = total_rev - total_cost

        self.summary_label.setText(
            f"统计时段: {self.days}天 | 总销量: {total_qty} 杯 | 总销售额: ¥{total_rev:,.2f} | "
            f"总成本: ¥{total_cost:,.2f} | 总毛利: ¥{total_profit:,.2f}"
        )

        chart_labels = []
        chart_values = []
        for d in trend_data:
            chart_labels.append(d['sale_date'][5:])
            chart_values.append(d['quantity'])
        self.chart.set_data(chart_labels, chart_values, f"{self.recipe_name} 销量")

        self.detail_table.setRowCount(len(trend_data))
        for i, d in enumerate(trend_data):
            profit = d['revenue'] - d['cost']
            self.detail_table.setItem(i, 0, QTableWidgetItem(d['sale_date']))
            self.detail_table.setItem(i, 1, QTableWidgetItem(str(d['quantity'])))
            self.detail_table.setItem(i, 2, QTableWidgetItem(f"¥{d['revenue']:,.2f}"))
            self.detail_table.setItem(i, 3, QTableWidgetItem(f"¥{d['cost']:,.2f}"))
            self.detail_table.setItem(i, 4, QTableWidgetItem(f"¥{profit:,.2f}"))

            if profit < 0:
                for j in range(5):
                    self.detail_table.item(i, j).setForeground(QBrush(QColor("#E53935")))


class StatCard(QFrame):
    def __init__(self, title, value, subtitle="", color="#2196F3", parent=None):
        super().__init__(parent)
        self._title = title
        self._value = value
        self._subtitle = subtitle
        self._color = color
        
        self.setFrameShape(QFrame.StyledPanel)
        self.setStyleSheet(f"""
            StatCard {{
                background: {color};
                border-radius: 8px;
                padding: 16px;
            }}
        """)
        
        layout = QVBoxLayout()
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(4)
        
        self.title_label = QLabel(title)
        self.title_label.setStyleSheet("color: rgba(255,255,255,0.85); font-size: 13px;")
        layout.addWidget(self.title_label)
        
        self.value_label = QLabel(value)
        self.value_label.setStyleSheet("color: white; font-size: 28px; font-weight: bold;")
        layout.addWidget(self.value_label)
        
        self.sub_label = QLabel(subtitle if subtitle else "")
        self.sub_label.setStyleSheet("color: rgba(255,255,255,0.7); font-size: 12px;")
        if not subtitle:
            self.sub_label.setVisible(False)
        layout.addWidget(self.sub_label)
        
        layout.addStretch()
        self.setLayout(layout)
    
    def set_value(self, value):
        self.value_label.setText(value)
    
    def set_subtitle(self, subtitle):
        self.sub_label.setText(subtitle)
        self.sub_label.setVisible(bool(subtitle))


class BarChartWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(200)
        self._data = []
        self._colors = []
        self._labels = []
    
    def set_data(self, labels, values, colors=None):
        self._labels = labels
        self._data = values
        self._colors = colors or ["#2196F3"] * len(values)
        self.update()
    
    def paintEvent(self, event):
        super().paintEvent(event)
        if not self._data:
            return
        
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        width = self.width()
        height = self.height()
        padding = 20
        bar_area_width = width - padding * 2
        bar_area_height = height - padding * 2 - 30
        
        if len(self._data) == 0:
            return
        
        max_val = max(self._data) if self._data else 1
        if max_val == 0:
            max_val = 1
        
        bar_width = bar_area_width / len(self._data) * 0.6
        bar_spacing = bar_area_width / len(self._data) * 0.4
        
        for i, val in enumerate(self._data):
            bar_height = (val / max_val) * bar_area_height
            x = padding + i * (bar_width + bar_spacing) + bar_spacing / 2
            y = height - padding - 30 - bar_height
            
            painter.setBrush(QBrush(QColor(self._colors[i % len(self._colors)])))
            painter.setPen(Qt.NoPen)
            painter.drawRect(int(x), int(y), int(bar_width), int(bar_height))
            
            painter.setPen(QPen(QColor("#333")))
            painter.setOpacity(1.0)
            font = painter.font()
            font.setPointSize(9)
            painter.setFont(font)
            
            label = self._labels[i] if i < len(self._labels) else str(i)
            painter.drawText(
                int(x), int(height - padding - 15),
                int(bar_width), 20,
                Qt.AlignCenter, label
            )
            
            painter.drawText(
                int(x), int(y - 18),
                int(bar_width), 15,
                Qt.AlignCenter, f"{val:.0f}"
            )


class DashboardWindow(QWidget):
    data_changed = Signal()
    
    def __init__(self):
        super().__init__()
        self.db = Database()
        self._init_ui()
        self._refresh_all()
    
    def _init_ui(self):
        main_layout = QVBoxLayout()
        
        toolbar = QHBoxLayout()
        
        self.period_combo = QComboBox()
        self.period_combo.addItems(["今日", "本周", "本月", "本季度", "自定义"])
        self.period_combo.currentIndexChanged.connect(self._on_period_changed)
        toolbar.addWidget(QLabel("统计周期:"))
        toolbar.addWidget(self.period_combo)
        
        self.start_date = QDateEdit()
        self.start_date.setDate(QDate.currentDate().addDays(-30))
        self.start_date.setCalendarPopup(True)
        self.start_date.dateChanged.connect(self._refresh_all)
        self.start_date.setVisible(False)
        toolbar.addWidget(QLabel("开始:"))
        toolbar.addWidget(self.start_date)
        
        self.end_date = QDateEdit()
        self.end_date.setDate(QDate.currentDate())
        self.end_date.setCalendarPopup(True)
        self.end_date.dateChanged.connect(self._refresh_all)
        self.end_date.setVisible(False)
        toolbar.addWidget(QLabel("结束:"))
        toolbar.addWidget(self.end_date)
        
        toolbar.addStretch()
        
        self.import_sales_btn = QPushButton("导入销售数据")
        self.import_sales_btn.clicked.connect(self._import_sales_data)
        toolbar.addWidget(self.import_sales_btn)
        
        self.refresh_btn = QPushButton("刷新")
        self.refresh_btn.clicked.connect(self._refresh_all)
        toolbar.addWidget(self.refresh_btn)
        
        main_layout.addLayout(toolbar)
        
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        
        content = QWidget()
        content_layout = QVBoxLayout(content)
        
        stats_row = QHBoxLayout()
        
        self.total_revenue_card = StatCard("总销售额", "¥0.00", "较上期", "#4CAF50")
        self.total_orders_card = StatCard("总销量", "0 杯", "较上期", "#2196F3")
        self.total_profit_card = StatCard("毛利润", "¥0.00", "较上期", "#FF9800")
        self.avg_margin_card = StatCard("平均毛利率", "0%", "较上期", "#9C27B0")
        
        stats_row.addWidget(self.total_revenue_card, 1)
        stats_row.addWidget(self.total_orders_card, 1)
        stats_row.addWidget(self.total_profit_card, 1)
        stats_row.addWidget(self.avg_margin_card, 1)
        
        content_layout.addLayout(stats_row)
        
        charts_row = QHBoxLayout()
        
        best_seller_group = QGroupBox("畅销品排行 TOP10")
        best_seller_layout = QVBoxLayout()
        self.best_seller_table = QTableWidget()
        self.best_seller_table.setColumnCount(3)
        self.best_seller_table.setHorizontalHeaderLabels(["排名", "饮品", "销量"])
        self.best_seller_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.best_seller_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.best_seller_table.setAlternatingRowColors(True)
        best_seller_layout.addWidget(self.best_seller_table)
        best_seller_group.setLayout(best_seller_layout)
        charts_row.addWidget(best_seller_group, 1)
        
        sales_trend_group = QGroupBox("销量趋势")
        sales_trend_layout = QVBoxLayout()
        self.sales_chart = BarChartWidget()
        sales_trend_layout.addWidget(self.sales_chart)
        sales_trend_group.setLayout(sales_trend_layout)
        charts_row.addWidget(sales_trend_group, 1)
        
        content_layout.addLayout(charts_row)
        
        compare_row = QHBoxLayout()
        
        compare_group = QGroupBox("🎯 销量预测 vs 实际对比")
        compare_layout = QVBoxLayout()
        
        compare_toolbar = QHBoxLayout()
        self.compare_date = QDateEdit()
        self.compare_date.setDate(QDate.currentDate())
        self.compare_date.setCalendarPopup(True)
        self.compare_date.dateChanged.connect(self._refresh_sales_compare)
        compare_toolbar.addWidget(QLabel("对比日期:"))
        compare_toolbar.addWidget(self.compare_date)
        
        self.compare_cup_filter = QComboBox()
        self.compare_cup_filter.addItem("全部杯型", None)
        for cup in self.db.get_cup_sizes():
            self.compare_cup_filter.addItem(cup['name'], cup['id'])
        self.compare_cup_filter.currentIndexChanged.connect(self._refresh_sales_compare)
        compare_toolbar.addWidget(QLabel("杯型:"))
        compare_toolbar.addWidget(self.compare_cup_filter)
        
        self.only_diff_check = QCheckBox("仅显示有差异")
        self.only_diff_check.stateChanged.connect(self._refresh_sales_compare)
        compare_toolbar.addWidget(self.only_diff_check)
        
        compare_toolbar.addStretch()
        
        self.compare_stats = QLabel("")
        self.compare_stats.setStyleSheet("font-weight: bold; color: #1976D2;")
        compare_toolbar.addWidget(self.compare_stats)
        
        compare_layout.addLayout(compare_toolbar)
        
        self.compare_table = QTableWidget()
        self.compare_table.setColumnCount(8)
        self.compare_table.setHorizontalHeaderLabels([
            "饮品名称", "杯型", "预测销量", "实际销量", "差异数量", "差异百分比", "完成率", "状态"
        ])
        self.compare_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.compare_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.compare_table.setAlternatingRowColors(True)
        compare_layout.addWidget(self.compare_table, 1)
        
        compare_group.setLayout(compare_layout)
        compare_row.addWidget(compare_group)
        
        content_layout.addLayout(compare_row)

        analysis_group = QGroupBox("📊 多维度销售分析")
        analysis_layout = QVBoxLayout()

        analysis_toolbar = QHBoxLayout()

        analysis_toolbar.addWidget(QLabel("日期:"))
        self.analysis_start = QDateEdit()
        self.analysis_start.setDate(QDate.currentDate().addDays(-7))
        self.analysis_start.setCalendarPopup(True)
        self.analysis_start.dateChanged.connect(self._refresh_sales_analysis)
        analysis_toolbar.addWidget(self.analysis_start)
        analysis_toolbar.addWidget(QLabel("至"))
        self.analysis_end = QDateEdit()
        self.analysis_end.setDate(QDate.currentDate())
        self.analysis_end.setCalendarPopup(True)
        self.analysis_end.dateChanged.connect(self._refresh_sales_analysis)
        analysis_toolbar.addWidget(self.analysis_end)

        analysis_toolbar.addSpacing(20)
        analysis_toolbar.addWidget(QLabel("菜单分组:"))
        self.analysis_group = QComboBox()
        self.analysis_group.addItem("全部分组", None)
        for g in self.db.get_menu_groups():
            self.analysis_group.addItem(g['name'], g['id'])
        self.analysis_group.currentIndexChanged.connect(self._refresh_sales_analysis)
        analysis_toolbar.addWidget(self.analysis_group)

        analysis_toolbar.addSpacing(20)
        analysis_toolbar.addWidget(QLabel("杯型:"))
        self.analysis_cup = QComboBox()
        self.analysis_cup.addItem("全部杯型", None)
        for cup in self.db.get_cup_sizes():
            self.analysis_cup.addItem(cup['name'], cup['id'])
        self.analysis_cup.currentIndexChanged.connect(self._refresh_sales_analysis)
        analysis_toolbar.addWidget(self.analysis_cup)

        analysis_toolbar.addStretch()
        self.analysis_stats = QLabel("")
        self.analysis_stats.setStyleSheet("font-weight: bold; color: #1976D2;")
        analysis_toolbar.addWidget(self.analysis_stats)

        analysis_layout.addLayout(analysis_toolbar)

        self.analysis_table = QTableWidget()
        self.analysis_table.setColumnCount(9)
        self.analysis_table.setHorizontalHeaderLabels([
            "饮品名称", "杯型", "销量(杯)", "销售额(元)", "成本(元)", "毛利(元)", "毛利率(%)", "菜单分组", "状态"
        ])
        self.analysis_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.analysis_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.analysis_table.setAlternatingRowColors(True)
        self.analysis_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.analysis_table.doubleClicked.connect(self._on_analysis_row_clicked)
        analysis_layout.addWidget(self.analysis_table, 1)

        tip = QLabel("💡 双击某行查看该饮品最近14天销售趋势")
        tip.setStyleSheet("color: #888; font-size: 11px; padding: 4px;")
        analysis_layout.addWidget(tip)

        analysis_group.setLayout(analysis_layout)
        content_layout.addWidget(analysis_group)

        bottom_row = QHBoxLayout()
        
        stock_group = QGroupBox("库存压力")
        stock_layout = QVBoxLayout()
        self.stock_table = QTableWidget()
        self.stock_table.setColumnCount(4)
        self.stock_table.setHorizontalHeaderLabels(["原料", "当前库存", "最低库存", "状态"])
        self.stock_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.stock_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.stock_table.setAlternatingRowColors(True)
        stock_layout.addWidget(self.stock_table)
        stock_group.setLayout(stock_layout)
        bottom_row.addWidget(stock_group, 1)
        
        price_group = QGroupBox("价格调整建议")
        price_layout = QVBoxLayout()
        self.price_table = QTableWidget()
        self.price_table.setColumnCount(4)
        self.price_table.setHorizontalHeaderLabels(["饮品", "当前售价", "建议售价", "建议"])
        self.price_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.price_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.price_table.setAlternatingRowColors(True)
        price_layout.addWidget(self.price_table)
        price_group.setLayout(price_layout)
        bottom_row.addWidget(price_group, 1)
        
        content_layout.addLayout(bottom_row)
        
        scroll.setWidget(content)
        main_layout.addWidget(scroll, 1)
        
        self.setLayout(main_layout)
    
    def _get_date_range(self):
        period = self.period_combo.currentText()
        today = date.today()
        
        if period == "今日":
            start = today
            end = today
        elif period == "本周":
            start = today - timedelta(days=today.weekday())
            end = today
        elif period == "本月":
            start = today.replace(day=1)
            end = today
        elif period == "本季度":
            quarter = (today.month - 1) // 3
            start = today.replace(month=quarter * 3 + 1, day=1)
            end = today
        else:
            start = self.start_date.date().toPython()
            end = self.end_date.date().toPython()
        
        return start.isoformat(), end.isoformat()
    
    def _on_period_changed(self):
        is_custom = self.period_combo.currentText() == "自定义"
        self.start_date.setVisible(is_custom)
        self.end_date.setVisible(is_custom)
        self._refresh_all()
    
    def _refresh_all(self):
        self._refresh_stats()
        self._refresh_best_sellers()
        self._refresh_sales_trend()
        self._refresh_sales_compare()
        self._refresh_sales_analysis()
        self._refresh_stock_status()
        self._refresh_price_suggestions()
    
    def _refresh_stats(self):
        start_date, end_date = self._get_date_range()
        sales_data = self.db.get_sales_data(start_date, end_date)
        
        total_revenue = sum(s['revenue'] for s in sales_data)
        total_quantity = sum(s['quantity'] for s in sales_data)
        total_cost = sum(s['cost'] for s in sales_data)
        total_profit = total_revenue - total_cost
        avg_margin = (total_profit / total_revenue * 100) if total_revenue > 0 else 0
        
        self.total_revenue_card.set_value(f"¥{total_revenue:,.2f}")
        self.total_orders_card.set_value(f"{total_quantity:,} 杯")
        self.total_profit_card.set_value(f"¥{total_profit:,.2f}")
        self.avg_margin_card.set_value(f"{avg_margin:.1f}%")
    
    def _refresh_best_sellers(self):
        start_date, end_date = self._get_date_range()
        summary = self.db.get_sales_summary(start_date, end_date)
        
        top10 = sorted(summary, key=lambda x: x['total_quantity'], reverse=True)[:10]
        
        self.best_seller_table.setRowCount(len(top10))
        
        for i, item in enumerate(top10):
            self.best_seller_table.setItem(i, 0, QTableWidgetItem(f"#{i+1}"))
            self.best_seller_table.setItem(i, 1, QTableWidgetItem(item['recipe_name']))
            self.best_seller_table.setItem(i, 2, QTableWidgetItem(f"{item['total_quantity']} 杯"))
            
            if i == 0:
                for col in range(3):
                    cell = self.best_seller_table.item(i, col)
                    if cell:
                        cell.setBackground(QBrush(QColor(255, 235, 59, 50)))
    
    def _refresh_sales_trend(self):
        start_date, end_date = self._get_date_range()
        
        start = date.fromisoformat(start_date)
        end = date.fromisoformat(end_date)
        days = (end - start).days + 1
        
        if days > 30:
            days = 30
            start = end - timedelta(days=29)
        
        daily_sales = {}
        for i in range(days):
            d = start + timedelta(days=i)
            daily_sales[d.isoformat()] = 0
        
        sales_data = self.db.get_sales_data(start.isoformat(), end.isoformat())
        for s in sales_data:
            if s['sale_date'] in daily_sales:
                daily_sales[s['sale_date']] += s['quantity']
        
        labels = []
        values = []
        for d in sorted(daily_sales.keys())[-7:]:
            date_obj = date.fromisoformat(d)
            labels.append(f"{date_obj.month}/{date_obj.day}")
            values.append(daily_sales[d])
        
        colors = ["#2196F3", "#4CAF50", "#FF9800", "#9C27B0", "#F44336", "#00BCD4", "#8BC34A"]
        self.sales_chart.set_data(labels, values, colors[:len(values)])
    
    def _refresh_stock_status(self):
        low_stock = self.db.get_low_stock_ingredients()
        all_ings = self.db.get_all_ingredients()
        
        sorted_ings = sorted(all_ings, key=lambda x: x['stock_quantity'] / max(x['min_stock'], 1) if x['min_stock'] > 0 else 999)
        
        display_items = low_stock + [i for i in sorted_ings if i['id'] not in [s['id'] for s in low_stock]][:15]
        display_items = display_items[:15]
        
        self.stock_table.setRowCount(len(display_items))
        
        for row, ing in enumerate(display_items):
            self.stock_table.setItem(row, 0, QTableWidgetItem(ing['name']))
            self.stock_table.setItem(row, 1, QTableWidgetItem(f"{ing['stock_quantity']:.2f} {ing['unit']}"))
            self.stock_table.setItem(row, 2, QTableWidgetItem(f"{ing['min_stock']:.2f} {ing['unit']}"))
            
            if ing['stock_quantity'] <= ing['min_stock'] and ing['min_stock'] > 0:
                status = "⚠️ 库存不足"
                status_color = QColor(200, 50, 50)
                bg_color = QColor(255, 240, 240)
            elif ing['stock_quantity'] <= ing['min_stock'] * 1.5 and ing['min_stock'] > 0:
                status = "⚡ 偏低"
                status_color = QColor(255, 140, 0)
                bg_color = QColor(255, 248, 225)
            else:
                status = "✓ 充足"
                status_color = QColor(50, 150, 50)
                bg_color = QColor(240, 250, 240)
            
            status_item = QTableWidgetItem(status)
            status_item.setForeground(status_color)
            self.stock_table.setItem(row, 3, status_item)
            
            for col in range(4):
                item = self.stock_table.item(row, col)
                if item:
                    item.setBackground(bg_color)
    
    def _refresh_sales_compare(self):
        compare_date = self.compare_date.date().toString("yyyy-MM-dd")
        cup_filter_id = self.compare_cup_filter.currentData()
        only_diff = self.only_diff_check.isChecked()
        
        cup_sizes = self.db.get_cup_sizes()
        cup_map = {c['id']: c['name'] for c in cup_sizes}
        
        forecasts = self.db.get_sales_forecast(compare_date)
        actual_sales = self.db.get_sales_data(compare_date, compare_date)
        
        data_map = {}
        recipe_names = {}
        cup_names_map = {}
        
        for f in forecasts:
            if cup_filter_id is not None and f['cup_size_id'] != cup_filter_id:
                continue
            key = (f['recipe_id'], f['cup_size_id'])
            if key not in data_map:
                data_map[key] = {'forecast': 0, 'actual': 0}
            data_map[key]['forecast'] += f['quantity']
            recipe_names[f['recipe_id']] = f['recipe_name']
            cup_names_map[f['cup_size_id']] = f['cup_size_name']
        
        for s in actual_sales:
            if cup_filter_id is not None and s['cup_size_id'] != cup_filter_id:
                continue
            key = (s['recipe_id'], s['cup_size_id'])
            if key not in data_map:
                data_map[key] = {'forecast': 0, 'actual': 0}
            data_map[key]['actual'] += s['quantity']
            recipe_names[s['recipe_id']] = s['recipe_name']
            cup_names_map[s['cup_size_id']] = s['cup_size_name']
        
        rows = []
        total_forecast = 0
        total_actual = 0
        
        for key, val in data_map.items():
            rid, cid = key
            forecast = val['forecast']
            actual = val['actual']
            diff = actual - forecast
            
            if only_diff and diff == 0:
                continue
            
            rows.append({
                'recipe_id': rid,
                'cup_id': cid,
                'recipe_name': recipe_names.get(rid, f'配方#{rid}'),
                'cup_name': cup_names_map.get(cid, cup_map.get(cid, f'杯型#{cid}')),
                'forecast': forecast,
                'actual': actual,
                'diff': diff,
            })
            total_forecast += forecast
            total_actual += actual
        
        rows.sort(key=lambda x: abs(x['diff']), reverse=True)
        
        self.compare_table.setRowCount(len(rows))
        
        for row, item in enumerate(rows):
            self.compare_table.setItem(row, 0, QTableWidgetItem(item['recipe_name']))
            self.compare_table.setItem(row, 1, QTableWidgetItem(item['cup_name']))
            
            forecast_item = QTableWidgetItem(f"{item['forecast']} 杯")
            forecast_item.setTextAlignment(Qt.AlignCenter)
            self.compare_table.setItem(row, 2, forecast_item)
            
            actual_item = QTableWidgetItem(f"{item['actual']} 杯")
            actual_item.setTextAlignment(Qt.AlignCenter)
            self.compare_table.setItem(row, 3, actual_item)
            
            diff = item['diff']
            if diff > 0:
                diff_text = f"+{diff}"
                diff_color = QColor(50, 150, 50)
                diff_bg = QColor(240, 250, 240)
            elif diff < 0:
                diff_text = f"{diff}"
                diff_color = QColor(200, 50, 50)
                diff_bg = QColor(255, 240, 240)
            else:
                diff_text = "0"
                diff_color = QColor(100, 100, 100)
                diff_bg = QColor(245, 245, 245)
            
            diff_item = QTableWidgetItem(diff_text)
            diff_item.setForeground(diff_color)
            diff_item.setTextAlignment(Qt.AlignCenter)
            diff_item.setBackground(diff_bg)
            self.compare_table.setItem(row, 4, diff_item)
            
            if item['forecast'] > 0:
                diff_pct = (diff / item['forecast']) * 100
                pct_text = f"{'+' if diff_pct > 0 else ''}{diff_pct:.1f}%"
            elif item['actual'] > 0:
                pct_text = "+∞%"
                diff_color = QColor(50, 150, 50)
            else:
                pct_text = "0%"
            
            pct_item = QTableWidgetItem(pct_text)
            pct_item.setForeground(diff_color)
            pct_item.setTextAlignment(Qt.AlignCenter)
            pct_item.setBackground(diff_bg)
            self.compare_table.setItem(row, 5, pct_item)
            
            if item['forecast'] > 0:
                rate = (item['actual'] / item['forecast']) * 100
                rate_text = f"{rate:.1f}%"
            elif item['actual'] > 0:
                rate_text = "超卖"
            else:
                rate_text = "-"
            
            rate_item = QTableWidgetItem(rate_text)
            rate_item.setTextAlignment(Qt.AlignCenter)
            self.compare_table.setItem(row, 6, rate_item)
            
            if diff > 0:
                status = "🎉 超预期" if diff >= item['forecast'] * 0.2 else "✅ 超卖"
                status_color = QColor(50, 150, 50)
            elif diff < 0:
                miss_rate = abs(diff) / max(item['forecast'], 1)
                if miss_rate >= 0.5:
                    status = "⚠️ 严重未达标"
                elif miss_rate >= 0.2:
                    status = "📉 未达标"
                else:
                    status = "📊 接近目标"
                status_color = QColor(200, 50, 50)
            else:
                if item['forecast'] == 0 and item['actual'] == 0:
                    status = "—"
                    status_color = QColor(150, 150, 150)
                else:
                    status = "✅ 精准达成"
                    status_color = QColor(50, 150, 50)
            
            status_item = QTableWidgetItem(status)
            status_item.setForeground(status_color)
            status_item.setTextAlignment(Qt.AlignCenter)
            font = status_item.font()
            font.setBold(True)
            status_item.setFont(font)
            self.compare_table.setItem(row, 7, status_item)
            
            for col in range(8):
                cell = self.compare_table.item(row, col)
                if cell and col not in [4, 5]:
                    cell.setBackground(diff_bg)
        
        total_diff = total_actual - total_forecast
        if total_forecast > 0:
            total_pct = (total_diff / total_forecast) * 100
            pct_info = f" (完成率 {total_actual/total_forecast*100:.1f}%)"
        else:
            pct_info = ""
        
        self.compare_stats.setText(
            f"总计: 预测 {total_forecast} 杯 | 实际 {total_actual} 杯 | "
            f"差 {'+' if total_diff > 0 else ''}{total_diff} 杯{pct_info}"
        )
    
    def _refresh_price_suggestions(self):
        recipes = self.db.get_all_recipes()
        target_margin = float(self.db.get_setting('target_margin', '0.65'))
        low_threshold = float(self.db.get_setting('low_margin_threshold', '0.50'))
        default_cup_id = int(self.db.get_setting('default_cup_size_id', '2'))
        
        suggestions = []
        for recipe in recipes:
            cost = self.db.calculate_recipe_cost(recipe['id'], default_cup_id)
            price = recipe['base_price']
            profit = price - cost
            margin = (profit / price) if price > 0 else 0
            suggested_price = round(cost / (1 - target_margin), 2) if target_margin < 1 else cost
            
            price_diff = suggested_price - price
            diff_percent = (price_diff / price * 100) if price > 0 else 0
            
            if margin < low_threshold or abs(diff_percent) > 5:
                suggestions.append({
                    'name': recipe['name'],
                    'current_price': price,
                    'suggested_price': suggested_price,
                    'margin': margin,
                    'diff_percent': diff_percent,
                })
        
        suggestions.sort(key=lambda x: x['diff_percent'], reverse=True)
        suggestions = suggestions[:10]
        
        self.price_table.setRowCount(len(suggestions))
        
        for row, s in enumerate(suggestions):
            self.price_table.setItem(row, 0, QTableWidgetItem(s['name']))
            self.price_table.setItem(row, 1, QTableWidgetItem(f"¥{s['current_price']:.2f}"))
            self.price_table.setItem(row, 2, QTableWidgetItem(f"¥{s['suggested_price']:.2f}"))
            
            if s['diff_percent'] > 0:
                advice = f"↑ 建议涨价 {s['diff_percent']:.1f}%"
                color = QColor(200, 50, 50)
                bg = QColor(255, 240, 240)
            elif s['diff_percent'] < -5:
                advice = f"↓ 可降价 {abs(s['diff_percent']):.1f}%"
                color = QColor(50, 150, 50)
                bg = QColor(240, 250, 240)
            else:
                advice = "价格合理"
                color = QColor(100, 100, 100)
                bg = QColor(245, 245, 245)
            
            advice_item = QTableWidgetItem(advice)
            advice_item.setForeground(color)
            self.price_table.setItem(row, 3, advice_item)
            
            for col in range(4):
                item = self.price_table.item(row, col)
                if item:
                    item.setBackground(bg)

    def _refresh_sales_analysis(self):
        start_date = self.analysis_start.date().toPython().isoformat()
        end_date = self.analysis_end.date().toPython().isoformat()
        group_id = self.analysis_group.currentData()
        cup_size_id = self.analysis_cup.currentData()

        analysis_data = self.db.get_sales_analysis(start_date, end_date, group_id, cup_size_id)

        self.analysis_table.setRowCount(len(analysis_data))

        total_qty = 0
        total_rev = 0.0
        total_cost = 0.0
        low_margin_count = 0
        loss_count = 0
        low_threshold = float(self.db.get_setting('low_margin_threshold', '0.50'))

        for row, item in enumerate(analysis_data):
            total_qty += item['total_quantity']
            total_rev += item['total_revenue']
            total_cost += item['total_cost']

            status = "正常"
            status_color = QColor("#4CAF50")
            bg_color = QColor(245, 250, 245)

            margin = item['profit_margin']
            if margin < 0:
                status = "亏损"
                status_color = QColor("#E53935")
                bg_color = QColor(255, 235, 235)
                loss_count += 1
            elif margin < low_threshold * 100:
                status = "低毛利"
                status_color = QColor("#FF9800")
                bg_color = QColor(255, 248, 230)
                low_margin_count += 1

            cup_text = f"{item['cup_size_name']} ({item['volume_ml']}ml)"

            self.analysis_table.setItem(row, 0, QTableWidgetItem(item['recipe_name']))
            self.analysis_table.setItem(row, 1, QTableWidgetItem(cup_text))
            self.analysis_table.setItem(row, 2, QTableWidgetItem(f"{item['total_quantity']:,}"))
            self.analysis_table.setItem(row, 3, QTableWidgetItem(f"¥{item['total_revenue']:,.2f}"))
            self.analysis_table.setItem(row, 4, QTableWidgetItem(f"¥{item['total_cost']:,.2f}"))
            self.analysis_table.setItem(row, 5, QTableWidgetItem(f"¥{item['total_profit']:,.2f}"))
            self.analysis_table.setItem(row, 6, QTableWidgetItem(f"{item['profit_margin']:.1f}%"))
            self.analysis_table.setItem(row, 7, QTableWidgetItem(item['group_name'] or "-"))

            status_item = QTableWidgetItem(status)
            status_item.setForeground(status_color)
            self.analysis_table.setItem(row, 8, status_item)

            for col in range(9):
                cell_item = self.analysis_table.item(row, col)
                if cell_item:
                    cell_item.setBackground(bg_color)

            self.analysis_table.item(row, 0).setData(Qt.UserRole, (
                item['recipe_id'],
                item['cup_size_id'],
                item['recipe_name'],
                item['cup_size_name']
            ))

        total_profit = total_rev - total_cost
        avg_margin = (total_profit / total_rev * 100) if total_rev > 0 else 0
        self.analysis_stats.setText(
            f"合计: {len(analysis_data)} 款饮品 | 总销量: {total_qty:,} 杯 | "
            f"总销售额: ¥{total_rev:,.2f} | 总毛利: ¥{total_profit:,.2f} | "
            f"平均毛利: {avg_margin:.1f}% | 低毛利: {low_margin_count} 款 | 亏损: {loss_count} 款"
        )

    def _on_analysis_row_clicked(self, index):
        row = index.row()
        item = self.analysis_table.item(row, 0)
        if not item:
            return
        data = item.data(Qt.UserRole)
        if not data:
            return
        recipe_id, cup_size_id, recipe_name, cup_size_name = data
        dlg = SalesTrendDialog(recipe_id, cup_size_id, recipe_name, cup_size_name, 14, self)
        dlg.exec()

    def _import_sales_data(self):
        dialog = SalesImportDialog(self)
        if dialog.exec() == QDialog.Accepted:
            self._refresh_all()
            self.data_changed.emit()
    
    def refresh(self):
        self._refresh_all()
