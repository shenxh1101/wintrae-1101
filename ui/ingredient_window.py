from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTableWidget, QTableWidgetItem,
    QPushButton, QLineEdit, QComboBox, QLabel, QDialog, QFormLayout,
    QDoubleSpinBox, QTextEdit, QMessageBox, QHeaderView, QGroupBox,
    QSplitter, QListWidget, QAbstractItemView, QSpinBox
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QBrush
from db.database import Database


class IngredientDialog(QDialog):
    def __init__(self, parent=None, ingredient=None):
        super().__init__(parent)
        self.ingredient = ingredient
        self.setWindowTitle("编辑原料" if ingredient else "添加原料")
        self.setMinimumWidth(450)
        self._init_ui()
        if ingredient:
            self._load_data()
    
    def _init_ui(self):
        layout = QFormLayout()
        
        self.name_edit = QLineEdit()
        layout.addRow("原料名称:", self.name_edit)
        
        self.category_combo = QComboBox()
        self.category_combo.setEditable(True)
        categories = Database().get_ingredient_categories()
        if not categories:
            categories = ['咖啡豆', '牛奶', '糖浆', '茶叶', '其他']
        self.category_combo.addItems(categories)
        layout.addRow("分类:", self.category_combo)
        
        self.unit_edit = QLineEdit()
        self.unit_edit.setPlaceholderText("如: g, ml, 个, 包")
        layout.addRow("计量单位:", self.unit_edit)
        
        self.spec_edit = QLineEdit()
        self.spec_edit.setPlaceholderText("如: 250g/包, 1L/盒")
        layout.addRow("规格名称:", self.spec_edit)
        
        spec_hint = QLabel("(填规格进价后自动折算)")
        spec_hint.setStyleSheet("color: #999; font-size: 11px;")
        spec_layout = QHBoxLayout()
        spec_layout.addWidget(spec_hint)
        spec_layout.addStretch()
        layout.addRow("单位成本:", spec_layout)
        
        self.cost_price_spin = QDoubleSpinBox()
        self.cost_price_spin.setRange(0, 10000)
        self.cost_price_spin.setDecimals(4)
        self.cost_price_spin.setSuffix(" 元")
        layout.addRow("", self.cost_price_spin)
        
        spec_row = QHBoxLayout()
        self.spec_amount_spin = QDoubleSpinBox()
        self.spec_amount_spin.setRange(0, 1000000)
        self.spec_amount_spin.setDecimals(2)
        self.spec_amount_spin.setSuffix("")
        self.spec_amount_spin.valueChanged.connect(self._recalc_cost)
        spec_row.addWidget(self.spec_amount_spin, 1)
        
        unit_label = QLabel("")
        self._unit_disp = unit_label
        spec_row.addWidget(unit_label)
        
        spec_group = QGroupBox("规格折算 (优先使用)")
        spec_group.setStyleSheet("QGroupBox { font-weight: normal; color: #1976D2; }")
        spec_layout = QFormLayout()
        
        spec_amount_row = QHBoxLayout()
        spec_amount_row.addWidget(QLabel("规格数量:"))
        self.spec_amount_spin2 = QDoubleSpinBox()
        self.spec_amount_spin2.setRange(0, 1000000)
        self.spec_amount_spin2.setDecimals(2)
        self.spec_amount_spin2.valueChanged.connect(self._recalc_cost)
        spec_amount_row.addWidget(self.spec_amount_spin2, 1)
        spec_amount_row.addWidget(QLabel(""))
        self._spec_unit_label = QLabel("")
        spec_amount_row.addWidget(self._spec_unit_label)
        spec_layout.addRow(spec_amount_row)
        
        spec_cost_row = QHBoxLayout()
        spec_cost_row.addWidget(QLabel("规格进价:"))
        self.spec_cost_spin = QDoubleSpinBox()
        self.spec_cost_spin.setRange(0, 100000)
        self.spec_cost_spin.setDecimals(2)
        self.spec_cost_spin.setSuffix(" 元")
        self.spec_cost_spin.valueChanged.connect(self._recalc_cost)
        spec_cost_row.addWidget(self.spec_cost_spin, 1)
        spec_layout.addRow(spec_cost_row)
        
        self.auto_calc_label = QLabel("")
        self.auto_calc_label.setStyleSheet("color: #4CAF50; font-weight: bold;")
        spec_layout.addRow(self.auto_calc_label)
        
        spec_group.setLayout(spec_layout)
        layout.addRow(spec_group)
        
        self.unit_edit.textChanged.connect(self._update_unit_labels)
        
        self.stock_spin = QDoubleSpinBox()
        self.stock_spin.setRange(0, 100000)
        self.stock_spin.setDecimals(2)
        layout.addRow("当前库存:", self.stock_spin)
        
        self.min_stock_spin = QDoubleSpinBox()
        self.min_stock_spin.setRange(0, 100000)
        self.min_stock_spin.setDecimals(2)
        layout.addRow("最低库存预警:", self.min_stock_spin)
        
        self.supplier_edit = QLineEdit()
        layout.addRow("供应商:", self.supplier_edit)
        
        self.remark_edit = QTextEdit()
        self.remark_edit.setMaximumHeight(80)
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
        
        self._update_unit_labels()
    
    def _update_unit_labels(self):
        unit = self.unit_edit.text().strip()
        self._spec_unit_label.setText(unit)
        self._unit_disp.setText(unit)
    
    def _recalc_cost(self):
        spec_amount = self.spec_amount_spin2.value()
        spec_cost = self.spec_cost_spin.value()
        
        if spec_amount > 0 and spec_cost > 0:
            unit_cost = spec_cost / spec_amount
            self.cost_price_spin.setValue(round(unit_cost, 4))
            self.auto_calc_label.setText(f"自动折算: ¥{spec_cost:.2f} ÷ {spec_amount:.2f} = ¥{unit_cost:.4f}/单位")
            self.cost_price_spin.setReadOnly(True)
        else:
            self.cost_price_spin.setReadOnly(False)
            self.auto_calc_label.setText("")
    
    def _load_data(self):
        self.name_edit.setText(self.ingredient['name'])
        self.category_combo.setCurrentText(self.ingredient['category'])
        self.unit_edit.setText(self.ingredient['unit'])
        self._update_unit_labels()
        self.spec_edit.setText(self.ingredient['spec'] or '')
        self.spec_amount_spin2.setValue(self.ingredient.get('spec_amount', 0))
        self.spec_cost_spin.setValue(self.ingredient.get('spec_cost', 0))
        self._recalc_cost()
        self.cost_price_spin.setValue(self.ingredient['cost_price'])
        self.stock_spin.setValue(self.ingredient['stock_quantity'])
        self.min_stock_spin.setValue(self.ingredient['min_stock'])
        self.supplier_edit.setText(self.ingredient['supplier'] or '')
        self.remark_edit.setPlainText(self.ingredient['remark'] or '')
    
    def get_data(self):
        return {
            'name': self.name_edit.text().strip(),
            'category': self.category_combo.currentText().strip(),
            'unit': self.unit_edit.text().strip(),
            'spec': self.spec_edit.text().strip(),
            'spec_amount': self.spec_amount_spin2.value(),
            'spec_cost': self.spec_cost_spin.value(),
            'cost_price': self.cost_price_spin.value(),
            'stock_quantity': self.stock_spin.value(),
            'min_stock': self.min_stock_spin.value(),
            'supplier': self.supplier_edit.text().strip(),
            'remark': self.remark_edit.toPlainText().strip(),
        }


class StockTakeDialog(QDialog):
    def __init__(self, ingredient_id: int = None, parent=None):
        super().__init__(parent)
        self.db = Database()
        self.ingredient_id = ingredient_id
        self.setWindowTitle("库存盘点")
        self.setMinimumWidth(550)
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout()

        if self.ingredient_id:
            ing = self.db.get_ingredient(self.ingredient_id)
            if ing:
                info_group = QGroupBox("原料信息")
                info_layout = QFormLayout()
                info_layout.addRow("原料名称:", QLabel(ing['name']))
                info_layout.addRow("分类:", QLabel(ing['category']))
                info_layout.addRow("规格:", QLabel(ing['spec'] or "-"))
                info_layout.addRow("当前系统库存:",
                    QLabel(f"<b>{ing['stock_quantity']:.2f} {ing['unit']}</b>"))
                info_group.setLayout(info_layout)
                layout.addWidget(info_group)

        input_group = QGroupBox("盘点录入")
        input_layout = QFormLayout()

        if not self.ingredient_id:
            self.ingredient_combo = QComboBox()
            for ing in self.db.get_all_ingredients():
                self.ingredient_combo.addItem(
                    f"{ing['name']} (当前库存: {ing['stock_quantity']:.2f}{ing['unit']})",
                    ing['id']
                )
            self.ingredient_combo.currentIndexChanged.connect(self._on_ingredient_changed)
            input_layout.addRow("选择原料:", self.ingredient_combo)

        self.actual_qty_spin = QDoubleSpinBox()
        self.actual_qty_spin.setRange(0, 999999.99)
        self.actual_qty_spin.setDecimals(2)
        self.actual_qty_spin.setSingleStep(1)
        input_layout.addRow("实际盘点数量:", self.actual_qty_spin)

        self.diff_label = QLabel("差异: 等待录入...")
        self.diff_label.setStyleSheet("font-weight: bold;")
        input_layout.addRow("差异数量:", self.diff_label)

        self.diff_amount_label = QLabel("差异金额: 等待录入...")
        input_layout.addRow("差异金额:", self.diff_amount_label)

        if self.ingredient_id:
            self.actual_qty_spin.valueChanged.connect(self._update_diff)
            self._update_diff()

        self.operator_edit = QLineEdit()
        self.operator_edit.setPlaceholderText("可选，盘点人")
        input_layout.addRow("盘点人:", self.operator_edit)

        self.remark_edit = QLineEdit()
        self.remark_edit.setPlaceholderText("可选，盘点备注（如：过期、破损等）")
        input_layout.addRow("备注:", self.remark_edit)

        input_group.setLayout(input_layout)
        layout.addWidget(input_group)

        tip = QLabel("💡 保存后系统将自动生成库存调整流水，记录盘点前后的差异金额")
        tip.setStyleSheet("color: #666; font-size: 11px; padding: 4px;")
        layout.addWidget(tip)

        btn_layout = QHBoxLayout()
        self.ok_btn = QPushButton("确认盘点")
        self.ok_btn.clicked.connect(self._on_ok)
        self.cancel_btn = QPushButton("取消")
        self.cancel_btn.clicked.connect(self.reject)
        btn_layout.addStretch()
        btn_layout.addWidget(self.ok_btn)
        btn_layout.addWidget(self.cancel_btn)
        layout.addLayout(btn_layout)

        self.setLayout(layout)

    def _on_ingredient_changed(self):
        ing_id = self.ingredient_combo.currentData()
        if ing_id:
            ing = self.db.get_ingredient(ing_id)
            if ing:
                self.actual_qty_spin.setValue(ing['stock_quantity'])

    def _update_diff(self):
        if not self.ingredient_id and not hasattr(self, 'ingredient_combo'):
            return
        ing_id = self.ingredient_id or self.ingredient_combo.currentData()
        if not ing_id:
            return

        ing = self.db.get_ingredient(ing_id)
        if not ing:
            return

        actual = self.actual_qty_spin.value()
        old = ing['stock_quantity']
        diff = actual - old
        diff_amount = diff * ing['cost_price']

        if diff > 0:
            color = "#4CAF50"
            prefix = "+"
        elif diff < 0:
            color = "#E53935"
            prefix = ""
        else:
            color = "#757575"
            prefix = ""

        self.diff_label.setText(f"<span style='color:{color}'>{prefix}{diff:.2f} {ing['unit']}</span>")
        self.diff_amount_label.setText(
            f"<span style='color:{color}'>{prefix}¥{diff_amount:,.2f}</span>"
        )

    def _on_ok(self):
        ing_id = self.ingredient_id
        if not ing_id and hasattr(self, 'ingredient_combo'):
            ing_id = self.ingredient_combo.currentData()

        if not ing_id:
            QMessageBox.warning(self, "提示", "请选择原料")
            return

        ing = self.db.get_ingredient(ing_id)
        if not ing:
            return

        actual = self.actual_qty_spin.value()
        diff = actual - ing['stock_quantity']

        if diff == 0:
            reply = QMessageBox.question(
                self, "提示",
                f"盘点数量与系统库存一致（{actual:.2f}{ing['unit']}），无需调整。\n是否仍要保存盘点记录？",
                QMessageBox.Yes | QMessageBox.No
            )
            if reply != QMessageBox.Yes:
                return

        self.db.adjust_stock(
            ing_id,
            actual,
            self.operator_edit.text().strip(),
            self.remark_edit.text().strip()
        )

        self.accept()


class StockHistoryDialog(QDialog):
    def __init__(self, ingredient_id: int = None, ingredient_name: str = None, parent=None):
        super().__init__(parent)
        self.db = Database()
        self.ingredient_id = ingredient_id
        self.setWindowTitle(
            f"库存流水 - {ingredient_name}" if ingredient_name else "库存流水"
        )
        self.setMinimumSize(850, 550)
        self._init_ui()
        self._refresh_data()

    def _init_ui(self):
        from PySide6.QtWidgets import QDateEdit, QCheckBox
        from PySide6.QtCore import QDate

        layout = QVBoxLayout()

        toolbar = QHBoxLayout()

        if not self.ingredient_id:
            toolbar.addWidget(QLabel("原料:"))
            self.ingredient_combo = QComboBox()
            self.ingredient_combo.addItem("全部原料", None)
            for ing in self.db.get_all_ingredients():
                self.ingredient_combo.addItem(f"{ing['name']}", ing['id'])
            self.ingredient_combo.currentIndexChanged.connect(self._refresh_data)
            toolbar.addWidget(self.ingredient_combo)
            toolbar.addSpacing(20)

        toolbar.addWidget(QLabel("日期:"))
        self.start_date = QDateEdit()
        self.start_date.setDate(QDate.currentDate().addDays(-30))
        self.start_date.setCalendarPopup(True)
        self.start_date.dateChanged.connect(self._refresh_data)
        toolbar.addWidget(self.start_date)
        toolbar.addWidget(QLabel("至"))
        self.end_date = QDateEdit()
        self.end_date.setDate(QDate.currentDate())
        self.end_date.setCalendarPopup(True)
        self.end_date.dateChanged.connect(self._refresh_data)
        toolbar.addWidget(self.end_date)

        toolbar.addSpacing(20)
        self.show_initial = QCheckBox("显示初始库存")
        self.show_initial.setChecked(True)
        self.show_initial.stateChanged.connect(self._refresh_data)
        toolbar.addWidget(self.show_initial)

        toolbar.addStretch()
        self.summary_label = QLabel("")
        self.summary_label.setStyleSheet("font-weight: bold; color: #1976D2;")
        toolbar.addWidget(self.summary_label)

        layout.addLayout(toolbar)

        self.table = QTableWidget()
        self.table.setColumnCount(8)
        self.table.setHorizontalHeaderLabels([
            "日期", "原料名称", "变动类型", "变动数量", "变动后库存", "单价", "备注", "时间"
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        layout.addWidget(self.table, 1)

        legend_layout = QHBoxLayout()
        legend_layout.addWidget(QLabel(
            "📋 变动类型：initial=初始库存 | purchase=采购入库 | sale=销售扣减 | "
            "waste=损耗 | adjust=库存调整 | other=其他"
        ))
        legend_layout.addStretch()
        layout.addLayout(legend_layout)

        btn_layout = QHBoxLayout()
        close_btn = QPushButton("关闭")
        close_btn.clicked.connect(self.accept)
        btn_layout.addStretch()
        btn_layout.addWidget(close_btn)
        layout.addLayout(btn_layout)

        self.setLayout(layout)

    def _refresh_data(self):
        ing_id = self.ingredient_id
        if not ing_id and hasattr(self, 'ingredient_combo'):
            ing_id = self.ingredient_combo.currentData()

        start_date = self.start_date.date().toPython().isoformat()
        end_date = self.end_date.date().toPython().isoformat()

        transactions = self.db.get_stock_transactions(
            ing_id, start_date, end_date, limit=500
        )

        if not self.show_initial.isChecked():
            transactions = [t for t in transactions if t['change_type'] != 'initial']

        self.table.setRowCount(len(transactions))

        type_map = {
            'initial': ('初始库存', QColor("#2196F3"), QColor(235, 245, 255)),
            'purchase': ('采购入库', QColor("#4CAF50"), QColor(235, 250, 235)),
            'sale': ('销售扣减', QColor("#FF9800"), QColor(255, 248, 230)),
            'waste': ('损耗', QColor("#E53935"), QColor(255, 235, 235)),
            'adjust': ('库存调整', QColor("#9C27B0"), QColor(250, 240, 255)),
            'other': ('其他', QColor("#757575"), QColor(245, 245, 245)),
        }

        total_in = 0.0
        total_out = 0.0
        current_balance = 0.0

        for row, t in enumerate(reversed(transactions)):
            type_info = type_map.get(t['change_type'], (t['change_type'], QColor("#757575"), QColor(245, 245, 245)))
            type_name, type_color, type_bg = type_info

            qty = t['change_quantity']
            if qty > 0:
                total_in += qty
                qty_text = f"+{qty:.2f} {t['unit']}"
            else:
                total_out += abs(qty)
                qty_text = f"{qty:.2f} {t['unit']}"

            if row == len(transactions) - 1:
                current_balance = t['balance_after']

            items = [
                QTableWidgetItem(t['transaction_date']),
                QTableWidgetItem(t['ingredient_name']),
                QTableWidgetItem(type_name),
                QTableWidgetItem(qty_text),
                QTableWidgetItem(f"{t['balance_after']:.2f} {t['unit']}"),
                QTableWidgetItem(f"¥{t['unit_price']:.4f}" if t['unit_price'] else "-"),
                QTableWidgetItem(t['remark'] or ""),
                QTableWidgetItem(t.get('created_at', '')[11:16] if t.get('created_at') else ""),
            ]

            for col, item in enumerate(items):
                item.setForeground(type_color)
                item.setBackground(type_bg)
                self.table.setItem(row, col, item)

        net_change = total_in - total_out
        self.summary_label.setText(
            f"共 {len(transactions)} 条记录 | 入库: +{total_in:.2f} | 出库: -{total_out:.2f} | "
            f"净变动: {net_change:+.2f} | 当前结存: {current_balance:.2f}"
        )


class IngredientWindow(QWidget):
    data_changed = Signal()
    
    def __init__(self):
        super().__init__()
        self.db = Database()
        self._init_ui()
        self._load_data()
    
    def _init_ui(self):
        main_layout = QHBoxLayout()
        
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)
        
        left_layout.addWidget(QLabel("原料分类"))
        
        self.category_list = QListWidget()
        self.category_list.itemClicked.connect(self._on_category_changed)
        left_layout.addWidget(self.category_list, 1)
        
        main_layout.addWidget(left_panel, 1)
        
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)
        
        toolbar = QHBoxLayout()
        
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("搜索原料名称...")
        self.search_edit.textChanged.connect(self._on_search)
        toolbar.addWidget(self.search_edit, 1)
        
        self.add_btn = QPushButton("添加原料")
        self.add_btn.clicked.connect(self._add_ingredient)
        toolbar.addWidget(self.add_btn)
        
        self.edit_btn = QPushButton("编辑")
        self.edit_btn.clicked.connect(self._edit_ingredient)
        toolbar.addWidget(self.edit_btn)
        
        self.delete_btn = QPushButton("删除")
        self.delete_btn.clicked.connect(self._delete_ingredient)
        toolbar.addWidget(self.delete_btn)

        self.history_btn = QPushButton("📜 库存流水")
        self.history_btn.clicked.connect(self._show_stock_history)
        toolbar.addWidget(self.history_btn)

        self.history_selected_btn = QPushButton("🔍 查看流水")
        self.history_selected_btn.clicked.connect(self._show_selected_history)
        toolbar.addWidget(self.history_selected_btn)

        self.stock_take_btn = QPushButton("📋 库存盘点")
        self.stock_take_btn.clicked.connect(self._show_stock_take)
        toolbar.addWidget(self.stock_take_btn)

        self.stock_take_selected_btn = QPushButton("🎯 盘点选中")
        self.stock_take_selected_btn.clicked.connect(self._stock_take_selected)
        toolbar.addWidget(self.stock_take_selected_btn)
        
        right_layout.addLayout(toolbar)
        
        self.table = QTableWidget()
        self.table.setColumnCount(12)
        self.table.setHorizontalHeaderLabels([
            "ID", "名称", "分类", "规格名称", "规格数量", "规格进价",
            "单位成本", "单位", "库存", "最低库存", "供应商", "备注"
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.setColumnHidden(0, True)
        self.table.setColumnHidden(11, True)
        self.table.doubleClicked.connect(self._edit_ingredient)
        right_layout.addWidget(self.table, 1)
        
        stats_layout = QHBoxLayout()
        self.stats_label = QLabel("共 0 种原料")
        stats_layout.addWidget(self.stats_label)
        stats_layout.addStretch()
        right_layout.addLayout(stats_layout)
        
        main_layout.addWidget(right_panel, 4)
        
        self.setLayout(main_layout)
    
    def _load_data(self):
        categories = self.db.get_ingredient_categories()
        self.category_list.clear()
        self.category_list.addItem("全部")
        for cat in categories:
            self.category_list.addItem(cat)
        self.category_list.setCurrentRow(0)
        
        self._refresh_table()
    
    def _refresh_table(self):
        current_item = self.category_list.currentItem()
        category = current_item.text() if current_item else "全部"
        
        search_text = self.search_edit.text().strip().lower()
        
        if category == "全部":
            ingredients = self.db.get_all_ingredients()
        else:
            ingredients = self.db.get_all_ingredients(category)
        
        if search_text:
            ingredients = [i for i in ingredients if search_text in i['name'].lower()]
        
        self.table.setRowCount(len(ingredients))
        
        for row, ing in enumerate(ingredients):
            self.table.setItem(row, 0, QTableWidgetItem(str(ing['id'])))
            self.table.setItem(row, 1, QTableWidgetItem(ing['name']))
            self.table.setItem(row, 2, QTableWidgetItem(ing['category']))
            self.table.setItem(row, 3, QTableWidgetItem(ing['spec'] or ''))
            
            spec_amount = ing.get('spec_amount', 0)
            spec_cost = ing.get('spec_cost', 0)
            if spec_amount > 0:
                self.table.setItem(row, 4, QTableWidgetItem(f"{spec_amount:.2f} {ing['unit']}"))
            else:
                self.table.setItem(row, 4, QTableWidgetItem('-'))
            
            if spec_cost > 0:
                self.table.setItem(row, 5, QTableWidgetItem(f"¥{spec_cost:.2f}"))
            else:
                self.table.setItem(row, 5, QTableWidgetItem('-'))
            
            cost_item = QTableWidgetItem(f"¥{ing['cost_price']:.4f}/{ing['unit']}")
            cost_item.setToolTip(f"单{ing['unit']}成本价，用于配方成本计算")
            self.table.setItem(row, 6, cost_item)
            
            self.table.setItem(row, 7, QTableWidgetItem(ing['unit']))
            self.table.setItem(row, 8, QTableWidgetItem(f"{ing['stock_quantity']:.2f}"))
            self.table.setItem(row, 9, QTableWidgetItem(f"{ing['min_stock']:.2f}"))
            self.table.setItem(row, 10, QTableWidgetItem(ing['supplier'] or ''))
            self.table.setItem(row, 11, QTableWidgetItem(ing.get('remark', '') or ''))
            
            if ing['stock_quantity'] <= ing['min_stock'] and ing['min_stock'] > 0:
                for col in range(12):
                    item = self.table.item(row, col)
                    if item:
                        item.setBackground(QBrush(QColor(255, 200, 200)))
        
        self.stats_label.setText(f"共 {len(ingredients)} 种原料")
    
    def _on_category_changed(self, item):
        self._refresh_table()
    
    def _on_search(self, text):
        self._refresh_table()
    
    def _get_selected_id(self):
        current_row = self.table.currentRow()
        if current_row < 0:
            return None
        item = self.table.item(current_row, 0)
        return int(item.text()) if item else None
    
    def _add_ingredient(self):
        dialog = IngredientDialog(self)
        if dialog.exec() == QDialog.Accepted:
            data = dialog.get_data()
            if not data['name']:
                QMessageBox.warning(self, "提示", "请输入原料名称")
                return
            if not data['unit']:
                QMessageBox.warning(self, "提示", "请输入计量单位")
                return
            self.db.add_ingredient(**data)
            self._load_data()
            self.data_changed.emit()
    
    def _edit_ingredient(self):
        ing_id = self._get_selected_id()
        if not ing_id:
            QMessageBox.warning(self, "提示", "请选择要编辑的原料")
            return
        
        ingredient = self.db.get_ingredient(ing_id)
        if not ingredient:
            return
        
        dialog = IngredientDialog(self, ingredient)
        if dialog.exec() == QDialog.Accepted:
            data = dialog.get_data()
            if not data['name']:
                QMessageBox.warning(self, "提示", "请输入原料名称")
                return
            self.db.update_ingredient(ing_id, **data)
            self._refresh_table()
            self.data_changed.emit()
    
    def _delete_ingredient(self):
        ing_id = self._get_selected_id()
        if not ing_id:
            QMessageBox.warning(self, "提示", "请选择要删除的原料")
            return
        
        reply = QMessageBox.question(self, "确认", "确定要删除该原料吗？\n注意：使用该原料的配方也会受影响。",
                                     QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            self.db.delete_ingredient(ing_id)
            self._refresh_table()
            self.data_changed.emit()

    def _show_stock_history(self):
        dlg = StockHistoryDialog(parent=self)
        dlg.exec()

    def _show_selected_history(self):
        ing_id = self._get_selected_id()
        if not ing_id:
            QMessageBox.warning(self, "提示", "请先选择一个原料")
            return
        ing = self.db.get_ingredient(ing_id)
        if not ing:
            return
        dlg = StockHistoryDialog(ing_id, ing['name'], self)
        dlg.exec()

    def _show_stock_take(self):
        dlg = StockTakeDialog(parent=self)
        if dlg.exec() == QDialog.Accepted:
            self._refresh_table()
            self.data_changed.emit()
            QMessageBox.information(self, "成功", "库存盘点完成，流水已生成")

    def _stock_take_selected(self):
        ing_id = self._get_selected_id()
        if not ing_id:
            QMessageBox.warning(self, "提示", "请先选择一个原料")
            return
        ing = self.db.get_ingredient(ing_id)
        if not ing:
            return
        dlg = StockTakeDialog(ing_id, self)
        if dlg.exec() == QDialog.Accepted:
            self._refresh_table()
            self.data_changed.emit()
            QMessageBox.information(self, "成功", f"{ing['name']} 盘点完成")

    def refresh(self):
        self._load_data()
