from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTableWidget, QTableWidgetItem,
    QPushButton, QLineEdit, QComboBox, QLabel, QDialog, QFormLayout,
    QDoubleSpinBox, QMessageBox, QHeaderView, QGroupBox, QSplitter,
    QListWidget, QAbstractItemView, QCheckBox, QSlider, QSpinBox
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QBrush, QFont
from db.database import Database


class ReplacePreviewDialog(QDialog):
    def __init__(self, parent=None, recipe=None, cup_sizes=None):
        super().__init__(parent)
        self.recipe = recipe
        self.cup_sizes = cup_sizes or []
        self.db = Database()
        self.setWindowTitle("原料替换影响预览")
        self.setMinimumSize(650, 450)
        self._init_ui()
        self._load_ingredients()
    
    def _init_ui(self):
        main_layout = QVBoxLayout()
        
        info_label = QLabel(f"配方: {self.recipe['name']}" if self.recipe else "选择配方进行替换预览")
        info_label.setStyleSheet("font-weight: bold; font-size: 14px;")
        main_layout.addWidget(info_label)
        
        select_group = QGroupBox("选择要替换的原料")
        select_layout = QHBoxLayout()
        
        self.original_combo = QComboBox()
        self.original_combo.currentIndexChanged.connect(self._on_original_changed)
        select_layout.addWidget(QLabel("原原料:"))
        select_layout.addWidget(self.original_combo, 1)
        
        self.replace_combo = QComboBox()
        select_layout.addWidget(QLabel("替换为:"))
        select_layout.addWidget(self.replace_combo, 1)
        
        self.preview_btn = QPushButton("预览影响")
        self.preview_btn.clicked.connect(self._preview)
        select_layout.addWidget(self.preview_btn)
        
        select_group.setLayout(select_layout)
        main_layout.addWidget(select_group)
        
        result_group = QGroupBox("成本影响对比")
        result_layout = QVBoxLayout()
        
        self.result_table = QTableWidget()
        self.result_table.setColumnCount(5)
        self.result_table.setHorizontalHeaderLabels(["杯型", "原成本", "新成本", "差额", "变化率"])
        self.result_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.result_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        result_layout.addWidget(self.result_table)
        
        self.summary_label = QLabel("")
        self.summary_label.setStyleSheet("padding: 10px; background-color: #f5f5f5; border-radius: 4px;")
        result_layout.addWidget(self.summary_label)
        
        result_group.setLayout(result_layout)
        main_layout.addWidget(result_group, 1)
        
        btn_layout = QHBoxLayout()
        self.close_btn = QPushButton("关闭")
        self.close_btn.clicked.connect(self.accept)
        btn_layout.addStretch()
        btn_layout.addWidget(self.close_btn)
        main_layout.addLayout(btn_layout)
        
        self.setLayout(main_layout)
    
    def _load_ingredients(self):
        if not self.recipe:
            return
        
        recipe_ings = self.db.get_recipe_ingredients(self.recipe['id'])
        all_ings = self.db.get_all_ingredients()
        
        self.original_combo.clear()
        for ing in recipe_ings:
            self.original_combo.addItem(
                f"{ing['ingredient_name']} ({ing['base_quantity']:.2f} {ing['ingredient_unit']})",
                ing['ingredient_id']
            )
        
        self.replace_combo.clear()
        for ing in all_ings:
            self.replace_combo.addItem(
                f"{ing['name']} (¥{ing['cost_price']:.2f}/{ing['unit']})",
                ing['id']
            )
    
    def _on_original_changed(self, index):
        pass
    
    def _preview(self):
        if not self.recipe or self.original_combo.count() == 0:
            return
        
        original_id = self.original_combo.currentData()
        replace_id = self.replace_combo.currentData()
        
        if not original_id or not replace_id:
            return
        
        recipe_ings = self.db.get_recipe_ingredients(self.recipe['id'])
        original_ing = next((i for i in recipe_ings if i['ingredient_id'] == original_id), None)
        replace_ing_data = self.db.get_ingredient(replace_id)
        
        if not original_ing or not replace_ing_data:
            return
        
        base_quantity = original_ing['base_quantity']
        
        self.result_table.setRowCount(len(self.cup_sizes))
        total_diff = 0
        total_old = 0
        total_new = 0
        
        for row, cup in enumerate(self.cup_sizes):
            multiplier = cup['multiplier']
            original_cost = self.db.calculate_recipe_cost(self.recipe['id'], cup['id'])
            
            old_ing_cost = base_quantity * multiplier * original_ing['ingredient_cost']
            new_ing_cost = base_quantity * multiplier * replace_ing_data['cost_price']
            new_cost = original_cost - old_ing_cost + new_ing_cost
            
            diff = new_cost - original_cost
            change_rate = (diff / original_cost * 100) if original_cost > 0 else 0
            
            self.result_table.setItem(row, 0, QTableWidgetItem(cup['name']))
            self.result_table.setItem(row, 1, QTableWidgetItem(f"¥{original_cost:.2f}"))
            
            new_item = QTableWidgetItem(f"¥{new_cost:.2f}")
            if diff > 0:
                new_item.setForeground(QBrush(QColor(200, 50, 50)))
            elif diff < 0:
                new_item.setForeground(QBrush(QColor(50, 150, 50)))
            self.result_table.setItem(row, 2, new_item)
            
            diff_text = f"{'+' if diff > 0 else ''}¥{diff:.2f}"
            diff_item = QTableWidgetItem(diff_text)
            if diff > 0:
                diff_item.setForeground(QBrush(QColor(200, 50, 50)))
            elif diff < 0:
                diff_item.setForeground(QBrush(QColor(50, 150, 50)))
            self.result_table.setItem(row, 3, diff_item)
            
            rate_text = f"{'+' if change_rate > 0 else ''}{change_rate:.1f}%"
            rate_item = QTableWidgetItem(rate_text)
            if change_rate > 0:
                rate_item.setForeground(QBrush(QColor(200, 50, 50)))
            elif change_rate < 0:
                rate_item.setForeground(QBrush(QColor(50, 150, 50)))
            self.result_table.setItem(row, 4, rate_item)
            
            total_old += original_cost
            total_new += new_cost
            total_diff += diff
        
        avg_change = (total_diff / total_old * 100) if total_old > 0 else 0
        if total_diff > 0:
            summary = f"⚠️ 替换后成本上升，平均增加 ¥{total_diff/len(self.cup_sizes):.2f} ({avg_change:+.1f}%)"
            color = "#ffebee"
        elif total_diff < 0:
            summary = f"✅ 替换后成本下降，平均减少 ¥{abs(total_diff)/len(self.cup_sizes):.2f} ({avg_change:+.1f}%)"
            color = "#e8f5e9"
        else:
            summary = "成本无变化"
            color = "#f5f5f5"
        
        self.summary_label.setText(summary)
        self.summary_label.setStyleSheet(f"padding: 10px; background-color: {color}; border-radius: 4px; font-weight: bold;")


class BatchPriceDialog(QDialog):
    def __init__(self, parent=None, recipes=None):
        super().__init__(parent)
        self.recipes = recipes or []
        self.db = Database()
        self.setWindowTitle("批量调价")
        self.setMinimumSize(450, 350)
        self._init_ui()
    
    def _init_ui(self):
        layout = QVBoxLayout()
        
        info_label = QLabel(f"已选择 {len(self.recipes)} 个饮品进行调价")
        info_label.setStyleSheet("font-weight: bold;")
        layout.addWidget(info_label)
        
        adjust_group = QGroupBox("调价方式")
        adjust_layout = QFormLayout()
        
        self.adjust_combo = QComboBox()
        self.adjust_combo.addItem("按百分比调", "percentage")
        self.adjust_combo.addItem("按固定金额调", "fixed")
        adjust_layout.addRow("调价方式:", self.adjust_combo)
        
        self.amount_spin = QDoubleSpinBox()
        self.amount_spin.setRange(-1000, 1000)
        self.amount_spin.setDecimals(2)
        self.amount_spin.setSuffix(" %")
        adjust_layout.addRow("调整幅度:", self.amount_spin)
        
        self.adjust_combo.currentIndexChanged.connect(self._on_adjust_type_changed)
        
        adjust_group.setLayout(adjust_layout)
        layout.addWidget(adjust_group)
        
        reason_group = QGroupBox("调价原因")
        reason_layout = QVBoxLayout()
        self.reason_edit = QLineEdit()
        self.reason_edit.setPlaceholderText("如：原料成本上涨、季节调整、促销活动等")
        reason_layout.addWidget(self.reason_edit)
        reason_group.setLayout(reason_layout)
        layout.addWidget(reason_group)
        
        preview_group = QGroupBox("调价预览")
        preview_layout = QVBoxLayout()
        self.preview_table = QTableWidget()
        self.preview_table.setColumnCount(3)
        self.preview_table.setHorizontalHeaderLabels(["饮品", "原价", "新价"])
        self.preview_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.preview_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        preview_layout.addWidget(self.preview_table)
        preview_group.setLayout(preview_layout)
        layout.addWidget(preview_group, 1)
        
        self.update_preview_btn = QPushButton("更新预览")
        self.update_preview_btn.clicked.connect(self._update_preview)
        layout.addWidget(self.update_preview_btn)
        
        btn_layout = QHBoxLayout()
        self.ok_btn = QPushButton("确认调价")
        self.cancel_btn = QPushButton("取消")
        btn_layout.addStretch()
        btn_layout.addWidget(self.ok_btn)
        btn_layout.addWidget(self.cancel_btn)
        layout.addLayout(btn_layout)
        
        self.setLayout(layout)
        
        self.ok_btn.clicked.connect(self.accept)
        self.cancel_btn.clicked.connect(self.reject)
        
        self._update_preview()
    
    def _on_adjust_type_changed(self, index):
        if self.adjust_combo.currentData() == "percentage":
            self.amount_spin.setSuffix(" %")
            self.amount_spin.setRange(-100, 100)
        else:
            self.amount_spin.setSuffix(" 元")
            self.amount_spin.setRange(-1000, 1000)
        self._update_preview()
    
    def _update_preview(self):
        self.preview_table.setRowCount(len(self.recipes))
        
        adjust_type = self.adjust_combo.currentData()
        amount = self.amount_spin.value()
        
        for row, recipe in enumerate(self.recipes):
            old_price = recipe['base_price']
            
            if adjust_type == "percentage":
                new_price = round(old_price * (1 + amount / 100), 2)
            else:
                new_price = round(old_price + amount, 2)
            
            if new_price < 0:
                new_price = 0
            
            self.preview_table.setItem(row, 0, QTableWidgetItem(recipe['name']))
            self.preview_table.setItem(row, 1, QTableWidgetItem(f"¥{old_price:.2f}"))
            
            new_item = QTableWidgetItem(f"¥{new_price:.2f}")
            if new_price > old_price:
                new_item.setForeground(QBrush(QColor(200, 50, 50)))
            elif new_price < old_price:
                new_item.setForeground(QBrush(QColor(50, 150, 50)))
            self.preview_table.setItem(row, 2, new_item)
    
    def get_data(self):
        adjust_type = self.adjust_combo.currentData()
        amount = self.amount_spin.value()
        reason = self.reason_edit.text().strip()
        
        return {
            'adjust_type': adjust_type,
            'amount': amount,
            'reason': reason,
            'recipe_ids': [r['id'] for r in self.recipes],
        }


class CostWindow(QWidget):
    data_changed = Signal()
    
    def __init__(self):
        super().__init__()
        self.db = Database()
        self._init_ui()
        self._load_data()
    
    def _init_ui(self):
        main_layout = QVBoxLayout()
        
        toolbar = QHBoxLayout()
        
        self.group_combo = QComboBox()
        self.group_combo.addItem("全部分组", None)
        self.group_combo.currentIndexChanged.connect(self._on_filter_changed)
        toolbar.addWidget(QLabel("分组:"))
        toolbar.addWidget(self.group_combo)
        
        self.cup_combo = QComboBox()
        self.cup_combo.currentIndexChanged.connect(self._on_cup_changed)
        toolbar.addWidget(QLabel("杯型:"))
        toolbar.addWidget(self.cup_combo)
        
        self.only_low_margin = QCheckBox("仅显示低毛利")
        self.only_low_margin.stateChanged.connect(self._on_filter_changed)
        toolbar.addWidget(self.only_low_margin)
        
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("搜索饮品...")
        self.search_edit.textChanged.connect(self._on_filter_changed)
        toolbar.addWidget(self.search_edit, 1)
        
        self.replace_preview_btn = QPushButton("原料替换预览")
        self.replace_preview_btn.clicked.connect(self._show_replace_preview)
        toolbar.addWidget(self.replace_preview_btn)
        
        self.batch_price_btn = QPushButton("批量调价")
        self.batch_price_btn.clicked.connect(self._batch_price_adjust)
        toolbar.addWidget(self.batch_price_btn)
        
        main_layout.addLayout(toolbar)
        
        margin_settings = QHBoxLayout()
        self.target_margin_spin = QDoubleSpinBox()
        self.target_margin_spin.setRange(0.1, 0.95)
        self.target_margin_spin.setSingleStep(0.01)
        self.target_margin_spin.setDecimals(2)
        self.target_margin_spin.setSuffix(" %")
        target_margin = float(self.db.get_setting('target_margin', '0.65'))
        self.target_margin_spin.setValue(target_margin)
        self.target_margin_spin.valueChanged.connect(self._on_target_margin_changed)
        margin_settings.addWidget(QLabel("目标毛利率:"))
        margin_settings.addWidget(self.target_margin_spin)
        
        self.low_margin_spin = QDoubleSpinBox()
        self.low_margin_spin.setRange(0.1, 0.9)
        self.low_margin_spin.setSingleStep(0.01)
        self.low_margin_spin.setDecimals(2)
        self.low_margin_spin.setSuffix(" %")
        low_margin = float(self.db.get_setting('low_margin_threshold', '0.50'))
        self.low_margin_spin.setValue(low_margin)
        self.low_margin_spin.valueChanged.connect(self._on_low_margin_changed)
        margin_settings.addWidget(QLabel("低毛利预警线:"))
        margin_settings.addWidget(self.low_margin_spin)
        
        margin_settings.addStretch()
        main_layout.addLayout(margin_settings)
        
        self.table = QTableWidget()
        self.table.setColumnCount(9)
        self.table.setHorizontalHeaderLabels([
            "ID", "饮品名称", "分组", "杯型", "成本", "售价", "毛利", "毛利率", "建议售价"
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.setColumnHidden(0, True)
        self.table.setSelectionMode(QAbstractItemView.ExtendedSelection)
        main_layout.addWidget(self.table, 1)
        
        stats_layout = QHBoxLayout()
        self.stats_label = QLabel("共 0 个饮品，低毛利 0 个")
        stats_layout.addWidget(self.stats_label)
        stats_layout.addStretch()
        main_layout.addLayout(stats_layout)
        
        self.setLayout(main_layout)
    
    def _load_data(self):
        groups = self.db.get_menu_groups()
        self.group_combo.clear()
        self.group_combo.addItem("全部分组", None)
        for g in groups:
            self.group_combo.addItem(g['name'], g['id'])
        
        cup_sizes = self.db.get_cup_sizes()
        self.cup_combo.clear()
        for cup in cup_sizes:
            self.cup_combo.addItem(cup['name'], cup['id'])
        
        self._refresh_table()
    
    def _refresh_table(self):
        recipes = self.db.get_all_recipes(active_only=False)
        cup_id = self.cup_combo.currentData()
        group_id = self.group_combo.currentData()
        search_text = self.search_edit.text().strip().lower()
        only_low = self.only_low_margin.isChecked()
        low_margin_threshold = self.low_margin_spin.value()
        target_margin = self.target_margin_spin.value()
        
        if group_id is not None:
            recipes = [r for r in recipes if r['group_id'] == group_id]
        
        if search_text:
            recipes = [r for r in recipes if search_text in r['name'].lower()]
        
        display_rows = []
        low_count = 0
        
        for recipe in recipes:
            cost = self.db.calculate_recipe_cost(recipe['id'], cup_id)
            price = recipe['base_price']
            profit = price - cost
            margin = (profit / price) if price > 0 else 0
            suggested_price = round(cost / (1 - target_margin), 2) if target_margin < 1 else cost
            
            is_low = margin < low_margin_threshold
            if only_low and not is_low:
                continue
            
            if is_low:
                low_count += 1
            
            display_rows.append({
                'id': recipe['id'],
                'name': recipe['name'],
                'group': recipe.get('group_name') or '未分组',
                'cup': self.cup_combo.currentText(),
                'cost': cost,
                'price': price,
                'profit': profit,
                'margin': margin,
                'suggested_price': suggested_price,
                'is_low': is_low,
            })
        
        self.table.setRowCount(len(display_rows))
        
        for row, data in enumerate(display_rows):
            self.table.setItem(row, 0, QTableWidgetItem(str(data['id'])))
            self.table.setItem(row, 1, QTableWidgetItem(data['name']))
            self.table.setItem(row, 2, QTableWidgetItem(data['group']))
            self.table.setItem(row, 3, QTableWidgetItem(data['cup']))
            self.table.setItem(row, 4, QTableWidgetItem(f"¥{data['cost']:.2f}"))
            self.table.setItem(row, 5, QTableWidgetItem(f"¥{data['price']:.2f}"))
            
            profit_item = QTableWidgetItem(f"¥{data['profit']:.2f}")
            if data['profit'] < 0:
                profit_item.setForeground(QBrush(QColor(200, 50, 50)))
            self.table.setItem(row, 6, profit_item)
            
            margin_item = QTableWidgetItem(f"{data['margin']*100:.1f}%")
            if data['is_low']:
                margin_item.setForeground(QBrush(QColor(200, 50, 50)))
                font = margin_item.font()
                font.setBold(True)
                margin_item.setFont(font)
            self.table.setItem(row, 7, margin_item)
            
            suggest_item = QTableWidgetItem(f"¥{data['suggested_price']:.2f}")
            if data['price'] < data['suggested_price']:
                suggest_item.setForeground(QBrush(QColor(255, 140, 0)))
            self.table.setItem(row, 8, suggest_item)
            
            if data['is_low']:
                for col in range(9):
                    item = self.table.item(row, col)
                    if item:
                        item.setBackground(QBrush(QColor(255, 240, 240)))
        
        self.stats_label.setText(f"共 {len(display_rows)} 个饮品，低毛利 {low_count} 个")
    
    def _on_filter_changed(self):
        self._refresh_table()
    
    def _on_cup_changed(self):
        self._refresh_table()
    
    def _on_target_margin_changed(self):
        self.db.set_setting('target_margin', str(self.target_margin_spin.value()))
        self._refresh_table()
    
    def _on_low_margin_changed(self):
        self.db.set_setting('low_margin_threshold', str(self.low_margin_spin.value()))
        self._refresh_table()
    
    def _get_selected_recipes(self):
        selected_rows = set()
        for item in self.table.selectedItems():
            selected_rows.add(item.row())
        
        recipes = []
        for row in selected_rows:
            recipe_id = int(self.table.item(row, 0).text())
            recipe = self.db.get_recipe(recipe_id)
            if recipe:
                recipes.append(recipe)
        return recipes
    
    def _get_displayed_recipes(self):
        recipe_ids = set()
        for row in range(self.table.rowCount()):
            item = self.table.item(row, 0)
            if item:
                recipe_ids.add(int(item.text()))
        
        recipes = []
        for rid in recipe_ids:
            recipe = self.db.get_recipe(rid)
            if recipe:
                recipes.append(recipe)
        return recipes
    
    def _show_replace_preview(self):
        selected_recipes = self._get_selected_recipes()
        if not selected_recipes:
            QMessageBox.information(self, "提示", "请先在表格中选择一个饮品")
            return
        
        recipe = selected_recipes[0]
        cup_sizes = self.db.get_cup_sizes()
        
        dialog = ReplacePreviewDialog(self, recipe, cup_sizes)
        dialog.exec()
    
    def _batch_price_adjust(self):
        selected_recipes = self._get_selected_recipes()
        if not selected_recipes:
            displayed_recipes = self._get_displayed_recipes()
            if not displayed_recipes:
                QMessageBox.warning(self, "提示", "当前没有可调价的饮品（请先取消筛选或添加配方）")
                return
            
            group_filter = self.group_combo.currentText()
            cup_filter = self.cup_combo.currentText()
            low_filter = "低毛利" if self.only_low_margin.isChecked() else "全部"
            search_filter = self.search_edit.text().strip()
            filter_desc = []
            if group_filter != "全部分组":
                filter_desc.append(f"分组:{group_filter}")
            if cup_filter:
                filter_desc.append(f"杯型:{cup_filter}")
            if low_filter != "全部":
                filter_desc.append(f"仅显示:{low_filter}")
            if search_filter:
                filter_desc.append(f"搜索:\"{search_filter}\"")
            filter_info = "、".join(filter_desc) if filter_desc else "无筛选条件"
            
            reply = QMessageBox.question(self, "确认调价范围",
                f"您当前未选中任何行，将对【表格中当前显示的 {len(displayed_recipes)} 个饮品】进行调价。\n\n"
                f"当前筛选条件: {filter_info}\n\n"
                f"确认只调价这 {len(displayed_recipes)} 个饮品吗？\n"
                f"(注意：被筛选条件隐藏的饮品不会被改动)",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.Yes)
            if reply != QMessageBox.Yes:
                return
            recipes = displayed_recipes
        else:
            recipes = selected_recipes
        
        if not recipes:
            QMessageBox.warning(self, "提示", "没有可调价的饮品")
            return
        
        dialog = BatchPriceDialog(self, recipes)
        if dialog.exec() == QDialog.Accepted:
            data = dialog.get_data()
            
            reply = QMessageBox.question(self, "确认",
                f"确定要对 {len(data['recipe_ids'])} 个饮品进行调价吗？",
                QMessageBox.Yes | QMessageBox.No)
            
            if reply == QMessageBox.Yes:
                for rid in data['recipe_ids']:
                    recipe = self.db.get_recipe(rid)
                    if not recipe:
                        continue
                    
                    old_price = recipe['base_price']
                    if data['adjust_type'] == 'percentage':
                        new_price = round(old_price * (1 + data['amount'] / 100), 2)
                    else:
                        new_price = round(old_price + data['amount'], 2)
                    
                    if new_price < 0:
                        new_price = 0
                    
                    cursor = self.db.conn.cursor()
                    from datetime import date
                    cursor.execute('''
                        INSERT INTO price_adjustments (adjust_date, recipe_id, old_price, new_price, reason)
                        VALUES (?, ?, ?, ?, ?)
                    ''', (date.today().isoformat(), rid, old_price, new_price, data['reason']))
                    
                    self.db.update_recipe(rid, base_price=new_price)
                
                self.db.conn.commit()
                self._refresh_table()
                self.data_changed.emit()
                QMessageBox.information(self, "成功", "批量调价完成")
    
    def refresh(self):
        self._load_data()
