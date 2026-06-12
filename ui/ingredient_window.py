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
    
    def refresh(self):
        self._load_data()
