from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTableWidget, QTableWidgetItem,
    QPushButton, QLineEdit, QComboBox, QLabel, QDialog, QFormLayout,
    QDoubleSpinBox, QTextEdit, QMessageBox, QHeaderView, QGroupBox,
    QSplitter, QListWidget, QAbstractItemView, QSpinBox, QTabWidget,
    QInputDialog, QCheckBox
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QBrush
from db.database import Database


class RecipeIngredientDialog(QDialog):
    def __init__(self, parent=None, ingredients=None, current_data=None):
        super().__init__(parent)
        self.ingredients = ingredients or []
        self.current_data = current_data
        self.setWindowTitle("编辑配方原料" if current_data else "添加配方原料")
        self.setMinimumWidth(350)
        self._init_ui()
        if current_data:
            self._load_data()
    
    def _init_ui(self):
        layout = QFormLayout()
        
        self.ingredient_combo = QComboBox()
        for ing in self.ingredients:
            self.ingredient_combo.addItem(f"{ing['name']} ({ing['unit']}, ¥{ing['cost_price']:.2f})", ing['id'])
        layout.addRow("选择原料:", self.ingredient_combo)
        
        self.quantity_spin = QDoubleSpinBox()
        self.quantity_spin.setRange(0, 10000)
        self.quantity_spin.setDecimals(2)
        self.quantity_spin.setSingleStep(1)
        layout.addRow("用量 (中杯基准):", self.quantity_spin)
        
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
    
    def _load_data(self):
        idx = self.ingredient_combo.findData(self.current_data.get('ingredient_id'))
        if idx >= 0:
            self.ingredient_combo.setCurrentIndex(idx)
        self.quantity_spin.setValue(self.current_data.get('base_quantity', 0))
    
    def get_data(self):
        return {
            'ingredient_id': self.ingredient_combo.currentData(),
            'base_quantity': self.quantity_spin.value(),
        }


class RecipeEditDialog(QDialog):
    def __init__(self, parent=None, recipe=None):
        super().__init__(parent)
        self.recipe = recipe
        self.db = Database()
        self.setWindowTitle("编辑配方" if recipe else "添加配方")
        self.setMinimumSize(600, 500)
        self._init_ui()
        if recipe:
            self._load_data()
    
    def _init_ui(self):
        main_layout = QVBoxLayout()
        
        info_group = QGroupBox("基本信息")
        info_layout = QFormLayout()
        
        self.name_edit = QLineEdit()
        info_layout.addRow("饮品名称:", self.name_edit)
        
        self.group_combo = QComboBox()
        groups = self.db.get_menu_groups()
        self.group_combo.addItem("未分组", None)
        for g in groups:
            self.group_combo.addItem(f"{g['name']} ({g['season'] or '全年'})", g['id'])
        info_layout.addRow("所属分组:", self.group_combo)
        
        self.base_price_spin = QDoubleSpinBox()
        self.base_price_spin.setRange(0, 1000)
        self.base_price_spin.setDecimals(2)
        self.base_price_spin.setSuffix(" 元")
        info_layout.addRow("基础售价 (中杯):", self.base_price_spin)
        
        self.active_check = QCheckBox("启用此配方")
        self.active_check.setChecked(True)
        info_layout.addRow("", self.active_check)
        
        self.desc_edit = QTextEdit()
        self.desc_edit.setMaximumHeight(60)
        info_layout.addRow("描述:", self.desc_edit)
        
        info_group.setLayout(info_layout)
        main_layout.addWidget(info_group)
        
        ing_group = QGroupBox("配方原料 (中杯基准用量)")
        ing_layout = QVBoxLayout()
        
        ing_toolbar = QHBoxLayout()
        self.add_ing_btn = QPushButton("添加原料")
        self.add_ing_btn.clicked.connect(self._add_ingredient)
        self.edit_ing_btn = QPushButton("编辑用量")
        self.edit_ing_btn.clicked.connect(self._edit_ingredient)
        self.del_ing_btn = QPushButton("删除原料")
        self.del_ing_btn.clicked.connect(self._delete_ingredient)
        ing_toolbar.addWidget(self.add_ing_btn)
        ing_toolbar.addWidget(self.edit_ing_btn)
        ing_toolbar.addWidget(self.del_ing_btn)
        ing_toolbar.addStretch()
        
        self.cost_label = QLabel("预估成本: ¥0.00")
        self.cost_label.setStyleSheet("font-weight: bold; color: #2e7d32;")
        ing_toolbar.addWidget(self.cost_label)
        
        ing_layout.addLayout(ing_toolbar)
        
        self.ing_table = QTableWidget()
        self.ing_table.setColumnCount(5)
        self.ing_table.setHorizontalHeaderLabels(["ID", "原料名称", "分类", "用量", "单位成本"])
        self.ing_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.ing_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.ing_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.ing_table.setColumnHidden(0, True)
        self.ing_table.doubleClicked.connect(self._edit_ingredient)
        ing_layout.addWidget(self.ing_table)
        
        ing_group.setLayout(ing_layout)
        main_layout.addWidget(ing_group, 1)
        
        btn_layout = QHBoxLayout()
        self.ok_btn = QPushButton("保存")
        self.cancel_btn = QPushButton("取消")
        btn_layout.addStretch()
        btn_layout.addWidget(self.ok_btn)
        btn_layout.addWidget(self.cancel_btn)
        main_layout.addLayout(btn_layout)
        
        self.setLayout(main_layout)
        
        self.ok_btn.clicked.connect(self.accept)
        self.cancel_btn.clicked.connect(self.reject)
        
        self._recipe_ingredients = []
    
    def _load_data(self):
        self.name_edit.setText(self.recipe['name'])
        self.base_price_spin.setValue(self.recipe['base_price'])
        self.active_check.setChecked(bool(self.recipe['is_active']))
        self.desc_edit.setPlainText(self.recipe['description'] or '')
        
        idx = self.group_combo.findData(self.recipe['group_id'])
        if idx >= 0:
            self.group_combo.setCurrentIndex(idx)
        
        self._recipe_ingredients = self.db.get_recipe_ingredients(self.recipe['id'])
        self._refresh_ing_table()
    
    def _refresh_ing_table(self):
        self.ing_table.setRowCount(len(self._recipe_ingredients))
        total_cost = 0
        
        for row, ing in enumerate(self._recipe_ingredients):
            self.ing_table.setItem(row, 0, QTableWidgetItem(str(ing.get('id', ''))))
            self.ing_table.setItem(row, 1, QTableWidgetItem(ing['ingredient_name']))
            self.ing_table.setItem(row, 2, QTableWidgetItem(ing['ingredient_category']))
            self.ing_table.setItem(row, 3, QTableWidgetItem(f"{ing['base_quantity']:.2f}"))
            unit_cost = ing['base_quantity'] * ing['ingredient_cost']
            total_cost += unit_cost
            self.ing_table.setItem(row, 4, QTableWidgetItem(f"¥{unit_cost:.2f}"))
        
        self.cost_label.setText(f"预估成本: ¥{total_cost:.2f}")
    
    def _add_ingredient(self):
        all_ingredients = self.db.get_all_ingredients()
        used_ids = {ing['ingredient_id'] for ing in self._recipe_ingredients}
        available = [i for i in all_ingredients if i['id'] not in used_ids]
        
        if not available:
            QMessageBox.information(self, "提示", "没有可添加的原料了")
            return
        
        dialog = RecipeIngredientDialog(self, available)
        if dialog.exec() == QDialog.Accepted:
            data = dialog.get_data()
            ing = next((i for i in all_ingredients if i['id'] == data['ingredient_id']), None)
            if ing:
                self._recipe_ingredients.append({
                    'id': None,
                    'ingredient_id': data['ingredient_id'],
                    'ingredient_name': ing['name'],
                    'ingredient_category': ing['category'],
                    'ingredient_unit': ing['unit'],
                    'ingredient_cost': ing['cost_price'],
                    'base_quantity': data['base_quantity'],
                })
                self._refresh_ing_table()
    
    def _edit_ingredient(self):
        current_row = self.ing_table.currentRow()
        if current_row < 0:
            QMessageBox.warning(self, "提示", "请选择要编辑的原料")
            return
        
        all_ingredients = self.db.get_all_ingredients()
        current_ing = self._recipe_ingredients[current_row]
        
        dialog = RecipeIngredientDialog(self, all_ingredients, {
            'ingredient_id': current_ing['ingredient_id'],
            'base_quantity': current_ing['base_quantity'],
        })
        if dialog.exec() == QDialog.Accepted:
            data = dialog.get_data()
            ing = next((i for i in all_ingredients if i['id'] == data['ingredient_id']), None)
            if ing:
                self._recipe_ingredients[current_row]['ingredient_id'] = data['ingredient_id']
                self._recipe_ingredients[current_row]['ingredient_name'] = ing['name']
                self._recipe_ingredients[current_row]['ingredient_category'] = ing['category']
                self._recipe_ingredients[current_row]['ingredient_cost'] = ing['cost_price']
                self._recipe_ingredients[current_row]['base_quantity'] = data['base_quantity']
                self._refresh_ing_table()
    
    def _delete_ingredient(self):
        current_row = self.ing_table.currentRow()
        if current_row < 0:
            QMessageBox.warning(self, "提示", "请选择要删除的原料")
            return
        
        reply = QMessageBox.question(self, "确认", "确定要删除此原料吗？",
                                     QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            self._recipe_ingredients.pop(current_row)
            self._refresh_ing_table()
    
    def get_data(self):
        return {
            'name': self.name_edit.text().strip(),
            'group_id': self.group_combo.currentData(),
            'base_price': self.base_price_spin.value(),
            'description': self.desc_edit.toPlainText().strip(),
            'is_active': 1 if self.active_check.isChecked() else 0,
            'ingredients': self._recipe_ingredients,
        }


class GroupManageDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.db = Database()
        self.setWindowTitle("管理菜单分组")
        self.setMinimumSize(400, 350)
        self._init_ui()
        self._load_data()
    
    def _init_ui(self):
        layout = QVBoxLayout()
        
        toolbar = QHBoxLayout()
        self.add_btn = QPushButton("添加分组")
        self.add_btn.clicked.connect(self._add_group)
        self.edit_btn = QPushButton("编辑")
        self.edit_btn.clicked.connect(self._edit_group)
        self.delete_btn = QPushButton("删除")
        self.delete_btn.clicked.connect(self._delete_group)
        toolbar.addWidget(self.add_btn)
        toolbar.addWidget(self.edit_btn)
        toolbar.addWidget(self.delete_btn)
        toolbar.addStretch()
        layout.addLayout(toolbar)
        
        self.group_table = QTableWidget()
        self.group_table.setColumnCount(4)
        self.group_table.setHorizontalHeaderLabels(["ID", "分组名称", "季节", "排序"])
        self.group_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.group_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.group_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.group_table.setColumnHidden(0, True)
        layout.addWidget(self.group_table, 1)
        
        btn_layout = QHBoxLayout()
        self.close_btn = QPushButton("关闭")
        self.close_btn.clicked.connect(self.accept)
        btn_layout.addStretch()
        btn_layout.addWidget(self.close_btn)
        layout.addLayout(btn_layout)
        
        self.setLayout(layout)
    
    def _load_data(self):
        groups = self.db.get_menu_groups()
        self.group_table.setRowCount(len(groups))
        for row, g in enumerate(groups):
            self.group_table.setItem(row, 0, QTableWidgetItem(str(g['id'])))
            self.group_table.setItem(row, 1, QTableWidgetItem(g['name']))
            self.group_table.setItem(row, 2, QTableWidgetItem(g['season'] or '全年'))
            self.group_table.setItem(row, 3, QTableWidgetItem(str(g['sort_order'])))
    
    def _add_group(self):
        name, ok = QInputDialog.getText(self, "添加分组", "分组名称:")
        if ok and name.strip():
            season, ok2 = QInputDialog.getItem(self, "选择季节", "季节:",
                                               ["全年", "春季", "夏季", "秋季", "冬季"], 0, False)
            if ok2:
                self.db.add_menu_group(name.strip(), season)
                self._load_data()
    
    def _edit_group(self):
        current_row = self.group_table.currentRow()
        if current_row < 0:
            QMessageBox.warning(self, "提示", "请选择要编辑的分组")
            return
        
        group_id = int(self.group_table.item(current_row, 0).text())
        old_name = self.group_table.item(current_row, 1).text()
        old_season = self.group_table.item(current_row, 2).text()
        
        name, ok = QInputDialog.getText(self, "编辑分组", "分组名称:", text=old_name)
        if ok and name.strip():
            season, ok2 = QInputDialog.getItem(self, "选择季节", "季节:",
                                               ["全年", "春季", "夏季", "秋季", "冬季"],
                                               ["全年", "春季", "夏季", "秋季", "冬季"].index(old_season), False)
            if ok2:
                self.db.update_menu_group(group_id, name=name.strip(), season=season)
                self._load_data()
    
    def _delete_group(self):
        current_row = self.group_table.currentRow()
        if current_row < 0:
            QMessageBox.warning(self, "提示", "请选择要删除的分组")
            return
        
        group_id = int(self.group_table.item(current_row, 0).text())
        reply = QMessageBox.question(self, "确认", "确定要删除此分组吗？\n该分组下的配方将变为未分组状态。",
                                     QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            self.db.delete_menu_group(group_id)
            self._load_data()


class RecipeWindow(QWidget):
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
        
        left_layout.addWidget(QLabel("菜单分组"))
        
        self.group_list = QListWidget()
        self.group_list.itemClicked.connect(self._on_group_changed)
        left_layout.addWidget(self.group_list, 1)
        
        self.manage_groups_btn = QPushButton("管理分组...")
        self.manage_groups_btn.clicked.connect(self._manage_groups)
        left_layout.addWidget(self.manage_groups_btn)
        
        main_layout.addWidget(left_panel, 1)
        
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)
        
        toolbar = QHBoxLayout()
        
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("搜索饮品名称...")
        self.search_edit.textChanged.connect(self._on_search)
        toolbar.addWidget(self.search_edit, 1)
        
        self.add_btn = QPushButton("添加配方")
        self.add_btn.clicked.connect(self._add_recipe)
        toolbar.addWidget(self.add_btn)
        
        self.edit_btn = QPushButton("编辑配方")
        self.edit_btn.clicked.connect(self._edit_recipe)
        toolbar.addWidget(self.edit_btn)
        
        self.delete_btn = QPushButton("删除配方")
        self.delete_btn.clicked.connect(self._delete_recipe)
        toolbar.addWidget(self.delete_btn)
        
        right_layout.addLayout(toolbar)
        
        self.table = QTableWidget()
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels([
            "ID", "饮品名称", "分组", "季节", "基础售价", "状态", "描述"
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.setColumnHidden(0, True)
        self.table.doubleClicked.connect(self._edit_recipe)
        right_layout.addWidget(self.table, 1)
        
        stats_layout = QHBoxLayout()
        self.stats_label = QLabel("共 0 个配方")
        stats_layout.addWidget(self.stats_label)
        stats_layout.addStretch()
        right_layout.addLayout(stats_layout)
        
        main_layout.addWidget(right_panel, 4)
        
        self.setLayout(main_layout)
    
    def _load_data(self):
        groups = self.db.get_menu_groups()
        self.group_list.clear()
        self.group_list.addItem("全部配方")
        self.group_list.addItem("未分组")
        for g in groups:
            season = f" ({g['season']})" if g['season'] else ''
            self.group_list.addItem(g['name'] + season)
        self.group_list.setCurrentRow(0)
        
        self._refresh_table()
    
    def _refresh_table(self):
        current_item = self.group_list.currentItem()
        group_text = current_item.text() if current_item else "全部配方"
        search_text = self.search_edit.text().strip().lower()
        
        recipes = self.db.get_all_recipes(active_only=False)
        
        if group_text == "未分组":
            recipes = [r for r in recipes if r['group_id'] is None]
        elif group_text != "全部配方":
            group_name = group_text.split(' (')[0]
            recipes = [r for r in recipes if r.get('group_name') == group_name]
        
        if search_text:
            recipes = [r for r in recipes if search_text in r['name'].lower()]
        
        self.table.setRowCount(len(recipes))
        
        for row, recipe in enumerate(recipes):
            self.table.setItem(row, 0, QTableWidgetItem(str(recipe['id'])))
            self.table.setItem(row, 1, QTableWidgetItem(recipe['name']))
            self.table.setItem(row, 2, QTableWidgetItem(recipe.get('group_name') or '未分组'))
            self.table.setItem(row, 3, QTableWidgetItem(recipe.get('group_season') or '全年'))
            self.table.setItem(row, 4, QTableWidgetItem(f"¥{recipe['base_price']:.2f}"))
            
            status_text = "启用" if recipe['is_active'] else "停用"
            status_item = QTableWidgetItem(status_text)
            if not recipe['is_active']:
                status_item.setForeground(QBrush(QColor(150, 150, 150)))
            self.table.setItem(row, 5, status_item)
            
            self.table.setItem(row, 6, QTableWidgetItem(recipe.get('description') or ''))
        
        self.stats_label.setText(f"共 {len(recipes)} 个配方")
    
    def _on_group_changed(self, item):
        self._refresh_table()
    
    def _on_search(self, text):
        self._refresh_table()
    
    def _get_selected_id(self):
        current_row = self.table.currentRow()
        if current_row < 0:
            return None
        item = self.table.item(current_row, 0)
        return int(item.text()) if item else None
    
    def _manage_groups(self):
        dialog = GroupManageDialog(self)
        if dialog.exec() == QDialog.Accepted:
            self._load_data()
            self.data_changed.emit()
    
    def _add_recipe(self):
        dialog = RecipeEditDialog(self)
        if dialog.exec() == QDialog.Accepted:
            data = dialog.get_data()
            if not data['name']:
                QMessageBox.warning(self, "提示", "请输入饮品名称")
                return
            
            recipe_id = self.db.add_recipe(
                name=data['name'],
                group_id=data['group_id'],
                base_price=data['base_price'],
                description=data['description'],
            )
            self.db.update_recipe(recipe_id, is_active=data['is_active'])
            
            for idx, ing in enumerate(data['ingredients']):
                self.db.add_recipe_ingredient(
                    recipe_id=recipe_id,
                    ingredient_id=ing['ingredient_id'],
                    base_quantity=ing['base_quantity'],
                    sort_order=idx + 1,
                )
            
            self._refresh_table()
            self.data_changed.emit()
    
    def _edit_recipe(self):
        recipe_id = self._get_selected_id()
        if not recipe_id:
            QMessageBox.warning(self, "提示", "请选择要编辑的配方")
            return
        
        recipe = self.db.get_recipe(recipe_id)
        if not recipe:
            return
        
        dialog = RecipeEditDialog(self, recipe)
        if dialog.exec() == QDialog.Accepted:
            data = dialog.get_data()
            if not data['name']:
                QMessageBox.warning(self, "提示", "请输入饮品名称")
                return
            
            self.db.update_recipe(recipe_id,
                name=data['name'],
                group_id=data['group_id'],
                base_price=data['base_price'],
                description=data['description'],
                is_active=data['is_active'],
            )
            
            cursor = self.db.conn.cursor()
            cursor.execute("DELETE FROM recipe_ingredients WHERE recipe_id = ?", (recipe_id,))
            self.db.conn.commit()
            
            for idx, ing in enumerate(data['ingredients']):
                self.db.add_recipe_ingredient(
                    recipe_id=recipe_id,
                    ingredient_id=ing['ingredient_id'],
                    base_quantity=ing['base_quantity'],
                    sort_order=idx + 1,
                )
            
            self._refresh_table()
            self.data_changed.emit()
    
    def _delete_recipe(self):
        recipe_id = self._get_selected_id()
        if not recipe_id:
            QMessageBox.warning(self, "提示", "请选择要删除的配方")
            return
        
        reply = QMessageBox.question(self, "确认", "确定要删除此配方吗？",
                                     QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            self.db.delete_recipe(recipe_id)
            self._refresh_table()
            self.data_changed.emit()
    
    def refresh(self):
        self._load_data()
