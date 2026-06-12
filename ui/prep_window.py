from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTableWidget, QTableWidgetItem,
    QPushButton, QLineEdit, QComboBox, QLabel, QDialog, QFormLayout,
    QDoubleSpinBox, QMessageBox, QHeaderView, QGroupBox, QTabWidget,
    QAbstractItemView, QDateEdit, QSpinBox, QCheckBox, QFileDialog,
    QTextEdit, QListWidget, QListWidgetItem, QInputDialog, QProgressBar
)
from PySide6.QtCore import Qt, Signal, QDate
from PySide6.QtGui import QColor, QBrush, QFont, QTextDocument, QPainter
from PySide6.QtPrintSupport import QPrinter, QPrintDialog
from db.database import Database
from datetime import date, timedelta


class WasteRecordDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.db = Database()
        self.setWindowTitle("记录损耗")
        self.setMinimumWidth(400)
        self._init_ui()
    
    def _init_ui(self):
        layout = QFormLayout()
        
        self.date_edit = QDateEdit()
        self.date_edit.setDate(QDate.currentDate())
        self.date_edit.setCalendarPopup(True)
        layout.addRow("日期:", self.date_edit)
        
        self.ingredient_combo = QComboBox()
        ingredients = self.db.get_all_ingredients()
        for ing in ingredients:
            self.ingredient_combo.addItem(
                f"{ing['name']} (库存: {ing['stock_quantity']:.2f} {ing['unit']})",
                ing['id']
            )
        layout.addRow("原料:", self.ingredient_combo)
        
        self.quantity_spin = QDoubleSpinBox()
        self.quantity_spin.setRange(0, 10000)
        self.quantity_spin.setDecimals(2)
        self.quantity_spin.setSingleStep(1)
        layout.addRow("损耗数量:", self.quantity_spin)
        
        self.reason_combo = QComboBox()
        self.reason_combo.addItems([
            "过期报废", "制作失误", "质量问题", "盘点差异", "其他"
        ])
        self.reason_combo.setEditable(True)
        layout.addRow("损耗原因:", self.reason_combo)
        
        self.remark_edit = QTextEdit()
        self.remark_edit.setMaximumHeight(60)
        layout.addRow("备注:", self.remark_edit)
        
        btn_layout = QHBoxLayout()
        self.ok_btn = QPushButton("确定")
        self.cancel_btn = QPushButton("取消")
        btn_layout.addStretch()
        btn_layout.addWidget(self.ok_btn)
        btn_layout.addWidget(self.cancel_btn)
        
        main_layout = QVBoxLayout()
        main_layout.addLayout(layout)
        main_layout.addLayout(btn_layout)
        self.setLayout(main_layout)
        
        self.ok_btn.clicked.connect(self.accept)
        self.cancel_btn.clicked.connect(self.reject)
    
    def get_data(self):
        return {
            'record_date': self.date_edit.date().toString("yyyy-MM-dd"),
            'ingredient_id': self.ingredient_combo.currentData(),
            'quantity': self.quantity_spin.value(),
            'reason': self.reason_combo.currentText().strip(),
            'remark': self.remark_edit.toPlainText().strip(),
        }


class PurchaseConfirmDialog(QDialog):
    def __init__(self, ingredient_id: int = None, ingredient_name: str = None, 
                 suggested_qty: float = 0, unit: str = "", parent=None):
        super().__init__(parent)
        self.db = Database()
        self.ingredient_id = ingredient_id
        self.setWindowTitle(
            f"采购入库 - {ingredient_name}" if ingredient_name else "采购入库"
        )
        self.setMinimumWidth(420)
        self._init_ui(ingredient_name, suggested_qty, unit)

    def _init_ui(self, ingredient_name, suggested_qty, unit):
        layout = QFormLayout()

        self.date_edit = QDateEdit()
        self.date_edit.setDate(QDate.currentDate())
        self.date_edit.setCalendarPopup(True)
        layout.addRow("采购日期:", self.date_edit)

        if not self.ingredient_id:
            self.ingredient_combo = QComboBox()
            for ing in self.db.get_all_ingredients():
                self.ingredient_combo.addItem(
                    f"{ing['name']} (库存: {ing['stock_quantity']:.2f} {ing['unit']})",
                    ing['id']
                )
            layout.addRow("原料:", self.ingredient_combo)
        else:
            layout.addRow("原料:", QLabel(ingredient_name or ""))

        self.quantity_spin = QDoubleSpinBox()
        self.quantity_spin.setRange(0, 100000)
        self.quantity_spin.setDecimals(2)
        self.quantity_spin.setSingleStep(1)
        self.quantity_spin.setValue(suggested_qty)
        self.quantity_spin.setSuffix(f" {unit}" if unit else "")
        layout.addRow("入库数量:", self.quantity_spin)

        self.unit_price_spin = QDoubleSpinBox()
        self.unit_price_spin.setRange(0, 10000)
        self.unit_price_spin.setDecimals(4)
        self.unit_price_spin.setSuffix(" 元")
        self.unit_price_spin.valueChanged.connect(self._update_total)
        layout.addRow("单价:", self.unit_price_spin)

        self.total_label = QLabel("¥0.00")
        self.total_label.setStyleSheet("font-weight: bold; color: #1976D2; font-size: 14px;")
        layout.addRow("预估总价:", self.total_label)

        self.supplier_edit = QLineEdit()
        self.supplier_edit.setPlaceholderText("可选，供应商名称")
        layout.addRow("供应商:", self.supplier_edit)

        self.remark_edit = QTextEdit()
        self.remark_edit.setMaximumHeight(50)
        self.remark_edit.setPlaceholderText("可选，备注信息")
        layout.addRow("备注:", self.remark_edit)

        btn_layout = QHBoxLayout()
        self.ok_btn = QPushButton("确认入库")
        self.ok_btn.clicked.connect(self._on_ok)
        self.cancel_btn = QPushButton("取消")
        self.cancel_btn.clicked.connect(self.reject)
        btn_layout.addStretch()
        btn_layout.addWidget(self.ok_btn)
        btn_layout.addWidget(self.cancel_btn)

        main_layout = QVBoxLayout()
        main_layout.addLayout(layout)
        main_layout.addLayout(btn_layout)
        self.setLayout(main_layout)

    def _update_total(self):
        total = self.quantity_spin.value() * self.unit_price_spin.value()
        self.total_label.setText(f"¥{total:,.2f}")

    def _on_ok(self):
        if self.quantity_spin.value() <= 0:
            QMessageBox.warning(self, "提示", "请输入大于0的入库数量")
            return
        if self.unit_price_spin.value() <= 0:
            QMessageBox.warning(self, "提示", "请输入单价")
            return
        self.accept()

    def get_data(self):
        ing_id = self.ingredient_id
        if not ing_id and hasattr(self, 'ingredient_combo'):
            ing_id = self.ingredient_combo.currentData()
        return {
            'purchase_date': self.date_edit.date().toString("yyyy-MM-dd"),
            'ingredient_id': ing_id,
            'quantity': self.quantity_spin.value(),
            'unit_price': self.unit_price_spin.value(),
            'supplier': self.supplier_edit.text().strip(),
            'remark': self.remark_edit.toPlainText().strip(),
        }


class LabelPrintDialog(QDialog):
    def __init__(self, parent=None, prep_items=None, context="prep"):
        super().__init__(parent)
        self.prep_items = prep_items or []
        self.context = context
        self.db = Database()
        self.setWindowTitle("标签打印")
        self.setMinimumSize(700, 550)
        self._init_ui()
        self._generate_labels()
    
    def _init_ui(self):
        layout = QVBoxLayout()
        
        settings_layout = QHBoxLayout()
        
        self.label_type_combo = QComboBox()
        self.label_type_combo.addItems(["备料标签", "饮品标签", "原料标签"])
        self.label_type_combo.currentIndexChanged.connect(self._generate_labels)
        settings_layout.addWidget(QLabel("标签类型:"))
        settings_layout.addWidget(self.label_type_combo)
        
        self.columns_spin = QSpinBox()
        self.columns_spin.setRange(1, 5)
        self.columns_spin.setValue(2)
        self.columns_spin.valueChanged.connect(self._generate_labels)
        settings_layout.addWidget(QLabel("列数:"))
        settings_layout.addWidget(self.columns_spin)
        
        self.cup_size_filter = QComboBox()
        self.cup_size_filter.addItem("全部杯型", None)
        for cup in self.db.get_cup_sizes():
            self.cup_size_filter.addItem(cup['name'], cup['id'])
        self.cup_size_filter.currentIndexChanged.connect(self._generate_labels)
        settings_layout.addWidget(QLabel("杯型筛选:"))
        settings_layout.addWidget(self.cup_size_filter)
        
        settings_layout.addStretch()
        
        self.print_btn = QPushButton("打印...")
        self.print_btn.clicked.connect(self._print)
        settings_layout.addWidget(self.print_btn)
        
        layout.addLayout(settings_layout)
        
        self.stats_label = QLabel("")
        self.stats_label.setStyleSheet("color: #666; font-size: 12px; padding: 4px;")
        layout.addWidget(self.stats_label)
        
        self.preview_text = QTextEdit()
        self.preview_text.setReadOnly(True)
        layout.addWidget(self.preview_text, 1)
        
        btn_layout = QHBoxLayout()
        self.close_btn = QPushButton("关闭")
        self.close_btn.clicked.connect(self.accept)
        btn_layout.addStretch()
        btn_layout.addWidget(self.close_btn)
        layout.addLayout(btn_layout)
        
        self.setLayout(layout)
    
    def _get_prep_data(self):
        if self.prep_items:
            return self.prep_items
        
        items = []
        for row in range(self.parent().prep_table.rowCount()):
            name_item = self.parent().prep_table.item(row, 0)
            unit_item = self.parent().prep_table.item(row, 2)
            qty_item = self.parent().prep_table.item(row, 3)
            if name_item and qty_item:
                try:
                    qty = float(qty_item.text())
                except:
                    qty = 0
                items.append({
                    'name': name_item.text(),
                    'quantity': qty,
                    'unit': unit_item.text() if unit_item else '',
                })
        return items
    
    def _get_beverage_data(self):
        recipes = self.db.get_all_recipes(active_only=True)
        cup_sizes = self.db.get_cup_sizes()
        cup_filter_id = self.cup_size_filter.currentData()
        
        items = []
        for recipe in recipes:
            base_price = recipe['base_price']
            
            for cup in cup_sizes:
                if cup_filter_id is not None and cup['id'] != cup_filter_id:
                    continue
                
                price = round(base_price * cup['multiplier'], 2)
                
                if price <= 0:
                    continue
                if not cup['name']:
                    continue
                
                items.append({
                    'name': recipe['name'],
                    'cup_size': cup['name'],
                    'price': price,
                    'volume': cup['volume_ml'],
                })
        return items
    
    def _get_ingredient_data(self):
        ingredients = self.db.get_all_ingredients()
        
        items = []
        for ing in ingredients:
            spec = ing.get('spec', '') or ''
            spec_cost = ing.get('spec_cost', 0) or 0
            cost_price = ing.get('cost_price', 0) or 0
            stock = ing.get('stock_quantity', 0)
            unit = ing.get('unit', '')
            
            has_valid_spec = bool(spec) or (ing.get('spec_amount', 0) > 0)
            has_valid_cost = spec_cost > 0 or cost_price > 0
            
            if not has_valid_spec:
                continue
            if not has_valid_cost:
                continue
            
            display_spec = spec
            if not display_spec and ing.get('spec_amount', 0) > 0:
                display_spec = f"{ing['spec_amount']:.2f}{unit}/包装"
            
            display_cost = f"¥{spec_cost:.2f}/包装" if spec_cost > 0 else f"¥{cost_price:.4f}/{unit}"
            
            items.append({
                'name': ing['name'],
                'spec': display_spec,
                'cost': display_cost,
                'stock': stock,
                'unit': unit,
            })
        return items
    
    def _generate_labels(self):
        label_type = self.label_type_combo.currentText()
        columns = self.columns_spin.value()
        
        if label_type == "备料标签":
            items = self._get_prep_data()
            data_type = "备料标签"
        elif label_type == "饮品标签":
            items = self._get_beverage_data()
            data_type = "饮品标签"
        else:
            items = self._get_ingredient_data()
            data_type = "原料标签"
        
        self.stats_label.setText(f"当前显示: {data_type}，共 {len(items)} 个标签 (已自动过滤空杯型/0元/空规格等无效数据)")
        
        html = "<html><body style='font-family: Arial, sans-serif; font-size: 12px;'>"
        html += "<table width='100%' cellpadding='10' cellspacing='5'>"
        
        if not items:
            html += f"<tr><td style='text-align:center;padding:40px;color:#999;'>暂无有效数据的{data_type}可打印</td></tr>"
        else:
            for i in range(0, len(items), columns):
                html += "<tr>"
                for j in range(columns):
                    if i + j < len(items):
                        item = items[i + j]
                        if label_type == "备料标签":
                            qty = item.get('quantity', 0)
                            qty_display = f"{qty:.2f}".rstrip('0').rstrip('.') if qty > 0 else "0"
                            html += f"""
                            <td style="border: 1px solid #333; border-radius: 5px; width: {100/columns}%; vertical-align: top;">
                                <div style="font-weight: bold; font-size: 15px; text-align: center; margin-bottom: 8px; padding-bottom: 6px; border-bottom: 2px solid #5D4037;">
                                    {item['name']}
                                </div>
                                <div style="font-size: 12px; color: #333; margin: 3px 0;">
                                    <span style="color: #666;">备料量:</span> <b>{qty_display} {item.get('unit', '')}</b>
                                </div>
                                <div style="font-size: 11px; color: #666; margin: 3px 0;">
                                    日期: {date.today().isoformat()}
                                </div>
                                <div style="border-top: 1px dashed #999; margin-top: 8px; padding-top: 6px; font-size: 10px; color: #999; text-align: center;">
                                    咖啡馆出品 · 请按标准备料
                                </div>
                            </td>
                            """
                        elif label_type == "饮品标签":
                            price = item.get('price', 0)
                            cup_size = item.get('cup_size', '')
                            volume = item.get('volume', 0)
                            html += f"""
                            <td style="border: 2px solid #1976D2; border-radius: 8px; width: {100/columns}%; vertical-align: top; background: #FAFAFA;">
                                <div style="font-weight: bold; font-size: 18px; text-align: center; padding: 8px 4px; background: #1976D2; color: white; border-radius: 6px 6px 0 0; margin: -1px -1px 6px -1px;">
                                    {item['name']}
                                </div>
                                <div style="font-size: 11px; color: #666; text-align: center; margin: 2px 0;">
                                    {cup_size} {f'({volume}ml)' if volume else ''}
                                </div>
                                <div style="font-size: 22px; text-align: center; color: #c62828; font-weight: bold; margin: 6px 0;">
                                    ¥{price:.2f}
                                </div>
                                <div style="font-size: 10px; color: #999; text-align: center; padding-top: 4px; border-top: 1px dashed #ccc;">
                                    建议冷藏 · 尽快饮用
                                </div>
                            </td>
                            """
                        else:
                            html += f"""
                            <td style="border: 1px solid #333; border-radius: 5px; width: {100/columns}%; vertical-align: top;">
                                <div style="font-weight: bold; font-size: 14px; text-align: center; margin-bottom: 6px; padding-bottom: 4px; border-bottom: 1px solid #ccc;">
                                    {item['name']}
                                </div>
                                <div style="font-size: 11px; color: #333; margin: 2px 0;">
                                    <span style="color: #666;">规格:</span> {item.get('spec', '-')}
                                </div>
                                <div style="font-size: 11px; color: #333; margin: 2px 0;">
                                    <span style="color: #666;">单价:</span> <b style="color: #c62828;">{item.get('cost', '-')}</b>
                                </div>
                                <div style="font-size: 11px; color: #333; margin: 2px 0;">
                                    <span style="color: #666;">库存:</span> {item.get('stock', 0):.2f} {item.get('unit', '')}
                                </div>
                                <div style="font-size: 9px; color: #999; text-align: center; padding-top: 4px; border-top: 1px dashed #ccc; margin-top: 4px;">
                                    进货日期: {date.today().isoformat()}
                                </div>
                            </td>
                            """
                    else:
                        html += "<td style='width: {100/columns}%;'></td>"
                html += "</tr>"
        
        html += "</table></body></html>"
        self.preview_text.setHtml(html)
    
    def _print(self):
        printer = QPrinter(QPrinter.HighResolution)
        dialog = QPrintDialog(printer, self)
        if dialog.exec() == QPrintDialog.Accepted:
            doc = QTextDocument()
            doc.setHtml(self.preview_text.toHtml())
            doc.print_(printer)


class PrepWindow(QWidget):
    data_changed = Signal()
    
    def __init__(self):
        super().__init__()
        self.db = Database()
        self._init_ui()
        self._load_data()
    
    def _init_ui(self):
        main_layout = QVBoxLayout()
        
        self.tabs = QTabWidget()
        self.tabs.addTab(self._create_forecast_tab(), "销量预测")
        self.tabs.addTab(self._create_prep_tab(), "备料清单")
        self.tabs.addTab(self._create_purchase_tab(), "采购清单")
        self.tabs.addTab(self._create_purchase_records_tab(), "采购记录")
        self.tabs.addTab(self._create_waste_tab(), "损耗记录")
        self.tabs.currentChanged.connect(self._on_tab_changed)
        
        main_layout.addWidget(self.tabs)
        self.setLayout(main_layout)
    
    def _create_forecast_tab(self):
        widget = QWidget()
        layout = QVBoxLayout()
        
        top_layout = QHBoxLayout()
        
        self.forecast_date = QDateEdit()
        self.forecast_date.setDate(QDate.currentDate())
        self.forecast_date.setCalendarPopup(True)
        self.forecast_date.dateChanged.connect(self._load_forecast)
        top_layout.addWidget(QLabel("预测日期:"))
        top_layout.addWidget(self.forecast_date)
        
        self.forecast_group = QComboBox()
        self.forecast_group.currentIndexChanged.connect(self._filter_forecast_recipes)
        top_layout.addWidget(QLabel("分组:"))
        top_layout.addWidget(self.forecast_group)
        
        top_layout.addStretch()
        
        self.copy_prev_btn = QPushButton("复制昨日")
        self.copy_prev_btn.clicked.connect(self._copy_previous_day)
        top_layout.addWidget(self.copy_prev_btn)
        
        self.save_forecast_btn = QPushButton("保存预测")
        self.save_forecast_btn.clicked.connect(self._save_forecast)
        top_layout.addWidget(self.save_forecast_btn)
        
        layout.addLayout(top_layout)
        
        self.forecast_table = QTableWidget()
        self.forecast_table.setColumnCount(6)
        self.forecast_table.setHorizontalHeaderLabels([
            "ID", "饮品名称", "分组", "小杯", "中杯", "大杯"
        ])
        self.forecast_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.forecast_table.setColumnHidden(0, True)
        self.forecast_table.setAlternatingRowColors(True)
        layout.addWidget(self.forecast_table, 1)
        
        summary_layout = QHBoxLayout()
        self.forecast_summary = QLabel("总计: 0 杯")
        summary_layout.addWidget(self.forecast_summary)
        summary_layout.addStretch()
        layout.addLayout(summary_layout)
        
        widget.setLayout(layout)
        return widget
    
    def _create_prep_tab(self):
        widget = QWidget()
        layout = QVBoxLayout()
        
        top_layout = QHBoxLayout()
        
        self.prep_date = QDateEdit()
        self.prep_date.setDate(QDate.currentDate())
        self.prep_date.setCalendarPopup(True)
        self.prep_date.dateChanged.connect(self._calculate_prep)
        top_layout.addWidget(QLabel("备料日期:"))
        top_layout.addWidget(self.prep_date)
        
        top_layout.addStretch()
        
        self.print_label_btn = QPushButton("🖨️ 打印标签")
        self.print_label_btn.clicked.connect(self._print_prep_labels)
        top_layout.addWidget(self.print_label_btn)
        
        self.export_prep_btn = QPushButton("导出清单")
        self.export_prep_btn.clicked.connect(self._export_prep_list)
        top_layout.addWidget(self.export_prep_btn)
        
        layout.addLayout(top_layout)
        
        self.prep_table = QTableWidget()
        self.prep_table.setColumnCount(6)
        self.prep_table.setHorizontalHeaderLabels([
            "原料名称", "分类", "单位", "所需数量", "当前库存", "缺口"
        ])
        self.prep_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.prep_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.prep_table.setAlternatingRowColors(True)
        layout.addWidget(self.prep_table, 1)
        
        summary_layout = QHBoxLayout()
        self.prep_summary = QLabel("共 0 种原料需备料")
        summary_layout.addWidget(self.prep_summary)
        summary_layout.addStretch()
        layout.addLayout(summary_layout)
        
        widget.setLayout(layout)
        return widget
    
    def _create_purchase_tab(self):
        widget = QWidget()
        layout = QVBoxLayout()
        
        top_layout = QHBoxLayout()
        
        self.purchase_date = QDateEdit()
        self.purchase_date.setDate(QDate.currentDate())
        self.purchase_date.setCalendarPopup(True)
        top_layout.addWidget(QLabel("日期:"))
        top_layout.addWidget(self.purchase_date)
        
        self.days_spin = QSpinBox()
        self.days_spin.setRange(1, 30)
        self.days_spin.setValue(3)
        self.days_spin.setSuffix(" 天")
        top_layout.addWidget(QLabel("采购天数:"))
        top_layout.addWidget(self.days_spin)
        
        top_layout.addStretch()
        
        self.calc_purchase_btn = QPushButton("计算采购量")
        self.calc_purchase_btn.clicked.connect(self._calculate_purchase)
        top_layout.addWidget(self.calc_purchase_btn)
        
        self.export_purchase_btn = QPushButton("导出采购单")
        self.export_purchase_btn.clicked.connect(self._export_purchase_list)
        top_layout.addWidget(self.export_purchase_btn)

        self.stockin_selected_btn = QPushButton("✅ 入库选中")
        self.stockin_selected_btn.clicked.connect(self._stockin_selected)
        top_layout.addWidget(self.stockin_selected_btn)

        self.stockin_all_btn = QPushButton("📦 一键入库全部")
        self.stockin_all_btn.clicked.connect(self._stockin_all)
        top_layout.addWidget(self.stockin_all_btn)
        
        layout.addLayout(top_layout)
        
        self.purchase_table = QTableWidget()
        self.purchase_table.setColumnCount(7)
        self.purchase_table.setHorizontalHeaderLabels([
            "原料名称", "分类", "单位", "当前库存", "预计用量", "需采购量", "预估金额"
        ])
        self.purchase_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.purchase_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.purchase_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.purchase_table.setAlternatingRowColors(True)
        layout.addWidget(self.purchase_table, 1)
        
        summary_layout = QHBoxLayout()
        self.purchase_summary = QLabel("预计采购总额: ¥0.00")
        self.purchase_summary.setStyleSheet("font-weight: bold; font-size: 14px;")
        summary_layout.addWidget(self.purchase_summary)
        summary_layout.addStretch()
        layout.addLayout(summary_layout)
        
        widget.setLayout(layout)
        return widget
    
    def _create_waste_tab(self):
        widget = QWidget()
        layout = QVBoxLayout()
        
        top_layout = QHBoxLayout()
        
        self.waste_start = QDateEdit()
        self.waste_start.setDate(QDate.currentDate().addDays(-30))
        self.waste_start.setCalendarPopup(True)
        top_layout.addWidget(QLabel("开始日期:"))
        top_layout.addWidget(self.waste_start)
        
        self.waste_end = QDateEdit()
        self.waste_end.setDate(QDate.currentDate())
        self.waste_end.setCalendarPopup(True)
        top_layout.addWidget(QLabel("结束日期:"))
        top_layout.addWidget(self.waste_end)
        
        top_layout.addStretch()
        
        self.add_waste_btn = QPushButton("记录损耗")
        self.add_waste_btn.clicked.connect(self._add_waste_record)
        top_layout.addWidget(self.add_waste_btn)
        
        self.refresh_waste_btn = QPushButton("刷新")
        self.refresh_waste_btn.clicked.connect(self._load_waste_records)
        top_layout.addWidget(self.refresh_waste_btn)
        
        layout.addLayout(top_layout)
        
        self.waste_table = QTableWidget()
        self.waste_table.setColumnCount(6)
        self.waste_table.setHorizontalHeaderLabels([
            "日期", "原料名称", "数量", "单位", "原因", "备注"
        ])
        self.waste_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.waste_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.waste_table.setAlternatingRowColors(True)
        layout.addWidget(self.waste_table, 1)
        
        summary_layout = QHBoxLayout()
        self.waste_summary = QLabel("共 0 条损耗记录")
        summary_layout.addWidget(self.waste_summary)
        summary_layout.addStretch()
        layout.addLayout(summary_layout)
        
        widget.setLayout(layout)
        return widget
    
    def _load_data(self):
        self._load_groups()
        self._load_forecast()
        self._load_waste_records()
    
    def _load_groups(self):
        groups = self.db.get_menu_groups()
        self.forecast_group.clear()
        self.forecast_group.addItem("全部", None)
        for g in groups:
            self.forecast_group.addItem(g['name'], g['id'])
    
    def _load_forecast(self):
        recipes = self.db.get_all_recipes()
        cup_sizes = self.db.get_cup_sizes()
        forecast_date = self.forecast_date.date().toString("yyyy-MM-dd")
        
        group_id = self.forecast_group.currentData()
        if group_id is not None:
            recipes = [r for r in recipes if r['group_id'] == group_id]
        
        self.forecast_table.setRowCount(len(recipes))
        forecasts = self.db.get_sales_forecast(forecast_date)
        
        forecast_map = {}
        for f in forecasts:
            key = (f['recipe_id'], f['cup_size_id'])
            forecast_map[key] = f['quantity']
        
        for row, recipe in enumerate(recipes):
            self.forecast_table.setItem(row, 0, QTableWidgetItem(str(recipe['id'])))
            self.forecast_table.setItem(row, 1, QTableWidgetItem(recipe['name']))
            self.forecast_table.setItem(row, 2, QTableWidgetItem(recipe.get('group_name') or '未分组'))
            
            for col, cup in enumerate(cup_sizes):
                qty = forecast_map.get((recipe['id'], cup['id']), 0)
                spin = QSpinBox()
                spin.setRange(0, 10000)
                spin.setValue(qty)
                spin.valueChanged.connect(self._update_forecast_summary)
                self.forecast_table.setCellWidget(row, 3 + col, spin)
        
        self._update_forecast_summary()
    
    def _filter_forecast_recipes(self):
        self._load_forecast()
    
    def _update_forecast_summary(self):
        total = 0
        for row in range(self.forecast_table.rowCount()):
            for col in range(3, 6):
                widget = self.forecast_table.cellWidget(row, col)
                if widget and hasattr(widget, 'value'):
                    total += widget.value()
        self.forecast_summary.setText(f"总计: {total} 杯")
    
    def _save_forecast(self):
        forecast_date = self.forecast_date.date().toString("yyyy-MM-dd")
        cup_sizes = self.db.get_cup_sizes()
        
        for row in range(self.forecast_table.rowCount()):
            recipe_id = int(self.forecast_table.item(row, 0).text())
            for col, cup in enumerate(cup_sizes):
                widget = self.forecast_table.cellWidget(row, 3 + col)
                if widget and hasattr(widget, 'value'):
                    qty = widget.value()
                    self.db.set_sales_forecast(forecast_date, recipe_id, cup['id'], qty)
        
        QMessageBox.information(self, "成功", "销量预测已保存")
        self._calculate_prep()
    
    def _copy_previous_day(self):
        prev_date = self.forecast_date.date().addDays(-1).toString("yyyy-MM-dd")
        forecasts = self.db.get_sales_forecast(prev_date)
        
        if not forecasts:
            QMessageBox.information(self, "提示", "前一天没有销量预测数据")
            return
        
        for f in forecasts:
            for row in range(self.forecast_table.rowCount()):
                recipe_id = int(self.forecast_table.item(row, 0).text())
                if recipe_id == f['recipe_id']:
                    cup_sizes = self.db.get_cup_sizes()
                    for col, cup in enumerate(cup_sizes):
                        if cup['id'] == f['cup_size_id']:
                            widget = self.forecast_table.cellWidget(row, 3 + col)
                            if widget and hasattr(widget, 'setValue'):
                                widget.setValue(f['quantity'])
                    break
        
        self._update_forecast_summary()
    
    def _calculate_prep(self):
        forecast_date = self.prep_date.date().toString("yyyy-MM-dd")
        forecasts = self.db.get_sales_forecast(forecast_date)
        
        ingredient_needs = {}
        
        for f in forecasts:
            if f['quantity'] <= 0:
                continue
            
            recipe_ings = self.db.get_recipe_ingredients(f['recipe_id'])
            cup_size = self.db.get_cup_size(f['cup_size_id'])
            if not cup_size:
                continue
            
            multiplier = cup_size['multiplier']
            
            for ing in recipe_ings:
                ing_id = ing['ingredient_id']
                qty_needed = ing['base_quantity'] * multiplier * f['quantity']
                
                if ing_id not in ingredient_needs:
                    ingredient_needs[ing_id] = {
                        'name': ing['ingredient_name'],
                        'category': ing['ingredient_category'],
                        'unit': ing['ingredient_unit'],
                        'needed': 0,
                        'stock': 0,
                        'ingredient_id': ing_id,
                    }
                
                ingredient_needs[ing_id]['needed'] += qty_needed
        
        ingredients = self.db.get_all_ingredients()
        for ing in ingredients:
            if ing['id'] in ingredient_needs:
                ingredient_needs[ing['id']]['stock'] = ing['stock_quantity']
        
        items = sorted(ingredient_needs.values(), key=lambda x: (x['category'], x['name']))
        
        self.prep_table.setRowCount(len(items))
        need_purchase_count = 0
        
        for row, item in enumerate(items):
            self.prep_table.setItem(row, 0, QTableWidgetItem(item['name']))
            self.prep_table.setItem(row, 1, QTableWidgetItem(item['category']))
            self.prep_table.setItem(row, 2, QTableWidgetItem(item['unit']))
            self.prep_table.setItem(row, 3, QTableWidgetItem(f"{item['needed']:.2f}"))
            self.prep_table.setItem(row, 4, QTableWidgetItem(f"{item['stock']:.2f}"))
            
            gap = item['needed'] - item['stock']
            gap_item = QTableWidgetItem(f"{gap:.2f}" if gap > 0 else "充足")
            if gap > 0:
                gap_item.setForeground(QBrush(QColor(200, 50, 50)))
                gap_item.setBackground(QBrush(QColor(255, 240, 240)))
                need_purchase_count += 1
            else:
                gap_item.setForeground(QBrush(QColor(50, 150, 50)))
            self.prep_table.setItem(row, 5, gap_item)
        
        self.prep_summary.setText(f"共 {len(items)} 种原料需备料，{need_purchase_count} 种需采购")
    
    def _calculate_purchase(self):
        start_date = self.purchase_date.date()
        days = self.days_spin.value()
        
        ingredient_needs = {}
        
        for i in range(days):
            forecast_date = start_date.addDays(i).toString("yyyy-MM-dd")
            forecasts = self.db.get_sales_forecast(forecast_date)
            
            for f in forecasts:
                if f['quantity'] <= 0:
                    continue
                
                recipe_ings = self.db.get_recipe_ingredients(f['recipe_id'])
                cup_size = self.db.get_cup_size(f['cup_size_id'])
                if not cup_size:
                    continue
                
                multiplier = cup_size['multiplier']
                
                for ing in recipe_ings:
                    ing_id = ing['ingredient_id']
                    qty_needed = ing['base_quantity'] * multiplier * f['quantity']
                    
                    if ing_id not in ingredient_needs:
                        ingredient_needs[ing_id] = {
                            'name': ing['ingredient_name'],
                            'category': ing['ingredient_category'],
                            'unit': ing['ingredient_unit'],
                            'needed': 0,
                            'stock': 0,
                            'cost_price': ing['ingredient_cost'],
                            'ingredient_id': ing_id,
                        }
                    
                    ingredient_needs[ing_id]['needed'] += qty_needed
        
        ingredients = self.db.get_all_ingredients()
        for ing in ingredients:
            if ing['id'] in ingredient_needs:
                ingredient_needs[ing['id']]['stock'] = ing['stock_quantity']
        
        items = sorted(ingredient_needs.values(), key=lambda x: (x['category'], x['name']))
        
        self.purchase_table.setRowCount(len(items))
        total_cost = 0
        
        for row, item in enumerate(items):
            self.purchase_table.setItem(row, 0, QTableWidgetItem(item['name']))
            self.purchase_table.setItem(row, 1, QTableWidgetItem(item['category']))
            self.purchase_table.setItem(row, 2, QTableWidgetItem(item['unit']))
            self.purchase_table.setItem(row, 3, QTableWidgetItem(f"{item['stock']:.2f}"))
            self.purchase_table.setItem(row, 4, QTableWidgetItem(f"{item['needed']:.2f}"))
            
            purchase_qty = max(0, item['needed'] - item['stock'])
            purchase_item = QTableWidgetItem(f"{purchase_qty:.2f}")
            if purchase_qty > 0:
                purchase_item.setForeground(QBrush(QColor(200, 50, 50)))
                purchase_item.setBackground(QBrush(QColor(255, 240, 240)))
            self.purchase_table.setItem(row, 5, purchase_item)
            
            est_cost = purchase_qty * item['cost_price']
            total_cost += est_cost
            self.purchase_table.setItem(row, 6, QTableWidgetItem(f"¥{est_cost:.2f}"))
        
        self.purchase_summary.setText(f"预计采购总额: ¥{total_cost:.2f}")
    
    def _print_prep_labels(self):
        items = []
        for row in range(self.prep_table.rowCount()):
            item = self.prep_table.item(row, 0)
            if item:
                name = item.text()
                unit = self.prep_table.item(row, 2).text() if self.prep_table.item(row, 2) else ""
                qty_item = self.prep_table.item(row, 3)
                qty = float(qty_item.text()) if qty_item else 0
                items.append({'name': name, 'quantity': qty, 'unit': unit})

        dialog = LabelPrintDialog(self, items)
        dialog.exec()
    
    def _export_prep_list(self):
        file_path, _ = QFileDialog.getSaveFileName(
            self, "导出备料清单", "备料清单.csv", "CSV文件 (*.csv)"
        )
        if not file_path:
            return
        
        try:
            with open(file_path, 'w', encoding='utf-8-sig') as f:
                f.write("原料名称,分类,单位,所需数量,当前库存,缺口\n")
                for row in range(self.prep_table.rowCount()):
                    row_data = []
                    for col in range(6):
                        item = self.prep_table.item(row, col)
                        row_data.append(item.text() if item else '')
                    f.write(','.join(row_data) + '\n')
            
            QMessageBox.information(self, "成功", f"备料清单已导出到:\n{file_path}")
        except Exception as e:
            QMessageBox.critical(self, "错误", f"导出失败: {str(e)}")
    
    def _export_purchase_list(self):
        file_path, _ = QFileDialog.getSaveFileName(
            self, "导出采购清单", "采购清单.csv", "CSV文件 (*.csv)"
        )
        if not file_path:
            return
        
        try:
            with open(file_path, 'w', encoding='utf-8-sig') as f:
                f.write("原料名称,分类,单位,当前库存,预计用量,需采购量,预估金额\n")
                for row in range(self.purchase_table.rowCount()):
                    row_data = []
                    for col in range(7):
                        item = self.purchase_table.item(row, col)
                        row_data.append(item.text() if item else '')
                    f.write(','.join(row_data) + '\n')
                f.write(f"\n总计,,{self.purchase_summary.text()}\n")
            
            QMessageBox.information(self, "成功", f"采购清单已导出到:\n{file_path}")
        except Exception as e:
            QMessageBox.critical(self, "错误", f"导出失败: {str(e)}")
    
    def _add_waste_record(self):
        dialog = WasteRecordDialog(self)
        if dialog.exec() == QDialog.Accepted:
            data = dialog.get_data()
            if data['quantity'] <= 0:
                QMessageBox.warning(self, "提示", "请输入损耗数量")
                return

            ingredient = self.db.get_ingredient(data['ingredient_id'])
            if not ingredient:
                return

            if data['quantity'] > ingredient['stock_quantity']:
                reply = QMessageBox.warning(
                    self, "库存不足",
                    f"当前库存为 {ingredient['stock_quantity']:.2f} {ingredient['unit']}，\n"
                    f"损耗数量 {data['quantity']:.2f} {ingredient['unit']} 超过了当前库存。\n\n"
                    f"是否仍要记录？（库存将扣为负数或0）",
                    QMessageBox.Yes | QMessageBox.No | QMessageBox.Cancel,
                    QMessageBox.No
                )
                if reply != QMessageBox.Yes:
                    return

            self.db.add_waste_record(**data)

            self._load_waste_records()
            self.data_changed.emit()
            QMessageBox.information(self, "成功", "损耗记录已保存，库存已自动扣减")
    
    def _load_waste_records(self):
        start_date = self.waste_start.date().toString("yyyy-MM-dd")
        end_date = self.waste_end.date().toString("yyyy-MM-dd")
        
        records = self.db.get_waste_records(start_date, end_date)
        
        self.waste_table.setRowCount(len(records))
        
        for row, record in enumerate(records):
            self.waste_table.setItem(row, 0, QTableWidgetItem(record['record_date']))
            self.waste_table.setItem(row, 1, QTableWidgetItem(record['ingredient_name']))
            self.waste_table.setItem(row, 2, QTableWidgetItem(f"{record['quantity']:.2f}"))
            self.waste_table.setItem(row, 3, QTableWidgetItem(record['ingredient_unit']))
            self.waste_table.setItem(row, 4, QTableWidgetItem(record['reason'] or ''))
            self.waste_table.setItem(row, 5, QTableWidgetItem(record['remark'] or ''))
        
        self.waste_summary.setText(f"共 {len(records)} 条损耗记录")
    
    def _create_purchase_records_tab(self):
        widget = QWidget()
        layout = QVBoxLayout()

        toolbar = QHBoxLayout()

        toolbar.addWidget(QLabel("状态:"))
        self.purchase_record_status = QComboBox()
        self.purchase_record_status.addItem("全部", None)
        self.purchase_record_status.addItem("待入库", "pending")
        self.purchase_record_status.addItem("已入库", "confirmed")
        self.purchase_record_status.currentIndexChanged.connect(self._load_purchase_records)
        toolbar.addWidget(self.purchase_record_status)

        toolbar.addSpacing(20)
        toolbar.addWidget(QLabel("日期:"))
        self.pr_start_date = QDateEdit()
        self.pr_start_date.setDate(QDate.currentDate().addDays(-30))
        self.pr_start_date.setCalendarPopup(True)
        self.pr_start_date.dateChanged.connect(self._load_purchase_records)
        toolbar.addWidget(self.pr_start_date)
        toolbar.addWidget(QLabel("至"))
        self.pr_end_date = QDateEdit()
        self.pr_end_date.setDate(QDate.currentDate())
        self.pr_end_date.setCalendarPopup(True)
        self.pr_end_date.dateChanged.connect(self._load_purchase_records)
        toolbar.addWidget(self.pr_end_date)

        toolbar.addStretch()
        self.manual_stockin_btn = QPushButton("➕ 手动入库")
        self.manual_stockin_btn.clicked.connect(self._manual_stockin)
        toolbar.addWidget(self.manual_stockin_btn)

        layout.addLayout(toolbar)

        self.purchase_records_table = QTableWidget()
        self.purchase_records_table.setColumnCount(10)
        self.purchase_records_table.setHorizontalHeaderLabels([
            "ID", "采购日期", "原料名称", "数量", "单位", "单价", "总价", "供应商", "状态", "操作"
        ])
        self.purchase_records_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.purchase_records_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.purchase_records_table.setAlternatingRowColors(True)
        self.purchase_records_table.setColumnHidden(0, True)
        self.purchase_records_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        layout.addWidget(self.purchase_records_table, 1)

        summary_layout = QHBoxLayout()
        self.purchase_records_summary = QLabel("")
        self.purchase_records_summary.setStyleSheet("font-weight: bold; color: #1976D2;")
        summary_layout.addWidget(self.purchase_records_summary)
        summary_layout.addStretch()
        layout.addLayout(summary_layout)

        widget.setLayout(layout)
        return widget

    def _stockin_selected(self):
        rows = self.purchase_table.selectionModel().selectedRows()
        if not rows:
            QMessageBox.warning(self, "提示", "请先选择要入库的原料行")
            return

        success = 0
        for index in rows:
            row = index.row()
            ing_name_item = self.purchase_table.item(row, 0)
            qty_item = self.purchase_table.item(row, 5)
            if not ing_name_item or not qty_item:
                continue
            try:
                purchase_qty = float(qty_item.text())
                if purchase_qty <= 0:
                    continue
            except:
                continue

            ing = self.db.get_ingredient_by_name(ing_name_item.text())
            if not ing:
                continue

            dlg = PurchaseConfirmDialog(
                ing['id'], ing['name'], purchase_qty, ing['unit'], self
            )
            if dlg.exec() == QDialog.Accepted:
                data = dlg.get_data()
                pr_id = self.db.add_purchase_record(**data)
                self.db.confirm_purchase(pr_id)
                success += 1

        if success > 0:
            self._calculate_purchase()
            self.data_changed.emit()
            QMessageBox.information(self, "成功", f"已入库 {success} 种原料")

    def _stockin_all(self):
        items_needing = []
        for row in range(self.purchase_table.rowCount()):
            ing_name_item = self.purchase_table.item(row, 0)
            qty_item = self.purchase_table.item(row, 5)
            if not ing_name_item or not qty_item:
                continue
            try:
                purchase_qty = float(qty_item.text())
                if purchase_qty <= 0:
                    continue
            except:
                continue
            ing = self.db.get_ingredient_by_name(ing_name_item.text())
            if ing:
                items_needing.append((ing, purchase_qty))

        if not items_needing:
            QMessageBox.information(self, "提示", "没有需要入库的原料")
            return

        reply = QMessageBox.question(
            self, "确认",
            f"将为 {len(items_needing)} 种原料创建采购单并入库。是否继续？\n"
            + "\n".join([f"- {ing['name']}: {qty:.2f}{ing['unit']}" for ing, qty in items_needing[:5]])
            + ("\n..." if len(items_needing) > 5 else ""),
            QMessageBox.Yes | QMessageBox.No
        )
        if reply != QMessageBox.Yes:
            return

        success = 0
        for ing, qty in items_needing:
            unit_price = ing['cost_price']
            pr_id = self.db.add_purchase_record(
                date.today().isoformat(), ing['id'], qty, unit_price,
                supplier=ing.get('supplier', '') or ''
            )
            self.db.confirm_purchase(pr_id)
            success += 1

        self._calculate_purchase()
        self.data_changed.emit()
        QMessageBox.information(self, "成功", f"已批量入库 {success} 种原料，库存已更新！")

    def _manual_stockin(self):
        dlg = PurchaseConfirmDialog(parent=self)
        if dlg.exec() == QDialog.Accepted:
            data = dlg.get_data()
            pr_id = self.db.add_purchase_record(**data)
            self.db.confirm_purchase(pr_id)
            self._load_purchase_records()
            self.data_changed.emit()
            QMessageBox.information(self, "成功", "原料入库完成！")

    def _load_purchase_records(self):
        status = self.purchase_record_status.currentData()
        start_date = self.pr_start_date.date().toPython().isoformat()
        end_date = self.pr_end_date.date().toPython().isoformat()

        records = self.db.get_purchase_records(status, start_date, end_date)
        self.purchase_records_table.setRowCount(len(records))

        total_pending = 0
        total_confirmed = 0
        total_cost = 0.0

        for row, r in enumerate(records):
            self.purchase_records_table.setItem(row, 0, QTableWidgetItem(str(r['id'])))
            self.purchase_records_table.setItem(row, 1, QTableWidgetItem(r['purchase_date']))
            self.purchase_records_table.setItem(row, 2, QTableWidgetItem(r['ingredient_name']))
            self.purchase_records_table.setItem(row, 3, QTableWidgetItem(f"{r['quantity']:.2f}"))
            self.purchase_records_table.setItem(row, 4, QTableWidgetItem(r['unit']))
            self.purchase_records_table.setItem(row, 5, QTableWidgetItem(f"¥{r['unit_price']:.4f}"))
            self.purchase_records_table.setItem(row, 6, QTableWidgetItem(f"¥{r['total_cost']:.2f}"))
            self.purchase_records_table.setItem(row, 7, QTableWidgetItem(r['supplier'] or ""))

            status_text = "待入库" if r['status'] == 'pending' else "已入库"
            status_color = QColor("#FF9800") if r['status'] == 'pending' else QColor("#4CAF50")
            status_item = QTableWidgetItem(status_text)
            status_item.setForeground(status_color)
            self.purchase_records_table.setItem(row, 8, status_item)

            btn_widget = QWidget()
            btn_layout = QHBoxLayout(btn_widget)
            btn_layout.setContentsMargins(4, 2, 4, 2)

            if r['status'] == 'pending':
                confirm_btn = QPushButton("确认入库")
                confirm_btn.setStyleSheet("QPushButton { padding: 3px 10px; }")
                confirm_btn.clicked.connect(lambda checked, rid=r['id']: self._confirm_purchase_by_id(rid))
                btn_layout.addWidget(confirm_btn)

            btn_layout.addStretch()
            self.purchase_records_table.setCellWidget(row, 9, btn_widget)

            if r['status'] == 'pending':
                total_pending += 1
            else:
                total_confirmed += 1
                total_cost += r['total_cost']

        self.purchase_records_summary.setText(
            f"共 {len(records)} 条 | 待入库: {total_pending} | 已入库: {total_confirmed} | 已入库金额: ¥{total_cost:,.2f}"
        )

    def _confirm_purchase_by_id(self, purchase_id: int):
        if self.db.confirm_purchase(purchase_id):
            self._load_purchase_records()
            self._calculate_purchase()
            self.data_changed.emit()
            QMessageBox.information(self, "成功", "已确认入库！")

    def _on_tab_changed(self, index):
        if index == 1:
            self._calculate_prep()
        elif index == 3:
            self._load_purchase_records()
        elif index == 4:
            self._load_waste_records()
    
    def refresh(self):
        self._load_data()
