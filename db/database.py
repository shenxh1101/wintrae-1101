import sqlite3
import os
from datetime import datetime, date
from typing import List, Dict, Optional, Tuple

class Database:
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialize()
        return cls._instance
    
    def _initialize(self):
        db_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'cafe.db')
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self._create_tables()
        self._upgrade_database()
        self._insert_default_data()
    
    def _create_tables(self):
        cursor = self.conn.cursor()
        
        cursor.executescript('''
            CREATE TABLE IF NOT EXISTS ingredients (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                category TEXT NOT NULL,
                unit TEXT NOT NULL,
                spec TEXT,
                spec_amount REAL NOT NULL DEFAULT 0,
                spec_cost REAL NOT NULL DEFAULT 0,
                cost_price REAL NOT NULL DEFAULT 0,
                stock_quantity REAL NOT NULL DEFAULT 0,
                min_stock REAL NOT NULL DEFAULT 0,
                supplier TEXT,
                remark TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
            
            CREATE TABLE IF NOT EXISTS stock_transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                transaction_date TEXT NOT NULL,
                ingredient_id INTEGER NOT NULL,
                change_type TEXT NOT NULL,
                change_quantity REAL NOT NULL DEFAULT 0,
                balance_after REAL NOT NULL DEFAULT 0,
                reference_type TEXT,
                reference_id INTEGER,
                unit_price REAL,
                operator TEXT,
                remark TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (ingredient_id) REFERENCES ingredients(id)
            );
            
            CREATE TABLE IF NOT EXISTS purchase_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                purchase_date TEXT NOT NULL,
                ingredient_id INTEGER NOT NULL,
                quantity REAL NOT NULL DEFAULT 0,
                unit_price REAL NOT NULL DEFAULT 0,
                total_cost REAL NOT NULL DEFAULT 0,
                status TEXT NOT NULL DEFAULT 'pending',
                supplier TEXT,
                remark TEXT,
                confirmed_at TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (ingredient_id) REFERENCES ingredients(id)
            );
            
            CREATE TABLE IF NOT EXISTS cup_sizes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                volume_ml INTEGER NOT NULL,
                multiplier REAL NOT NULL DEFAULT 1.0,
                sort_order INTEGER DEFAULT 0
            );
            
            CREATE TABLE IF NOT EXISTS menu_groups (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                season TEXT,
                sort_order INTEGER DEFAULT 0,
                is_active INTEGER DEFAULT 1
            );
            
            CREATE TABLE IF NOT EXISTS recipes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                group_id INTEGER,
                base_price REAL NOT NULL DEFAULT 0,
                suggested_price REAL NOT NULL DEFAULT 0,
                description TEXT,
                is_active INTEGER DEFAULT 1,
                sort_order INTEGER DEFAULT 0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (group_id) REFERENCES menu_groups(id)
            );
            
            CREATE TABLE IF NOT EXISTS recipe_ingredients (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                recipe_id INTEGER NOT NULL,
                ingredient_id INTEGER NOT NULL,
                base_quantity REAL NOT NULL DEFAULT 0,
                sort_order INTEGER DEFAULT 0,
                FOREIGN KEY (recipe_id) REFERENCES recipes(id) ON DELETE CASCADE,
                FOREIGN KEY (ingredient_id) REFERENCES ingredients(id)
            );
            
            CREATE TABLE IF NOT EXISTS sales_forecast (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                forecast_date TEXT NOT NULL,
                recipe_id INTEGER NOT NULL,
                cup_size_id INTEGER NOT NULL,
                quantity INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (recipe_id) REFERENCES recipes(id),
                FOREIGN KEY (cup_size_id) REFERENCES cup_sizes(id),
                UNIQUE(forecast_date, recipe_id, cup_size_id)
            );
            
            CREATE TABLE IF NOT EXISTS waste_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                record_date TEXT NOT NULL,
                ingredient_id INTEGER NOT NULL,
                quantity REAL NOT NULL DEFAULT 0,
                reason TEXT,
                remark TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (ingredient_id) REFERENCES ingredients(id)
            );
            
            CREATE TABLE IF NOT EXISTS sales_data (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sale_date TEXT NOT NULL,
                recipe_id INTEGER NOT NULL,
                cup_size_id INTEGER NOT NULL,
                quantity INTEGER NOT NULL DEFAULT 0,
                revenue REAL NOT NULL DEFAULT 0,
                cost REAL NOT NULL DEFAULT 0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (recipe_id) REFERENCES recipes(id),
                FOREIGN KEY (cup_size_id) REFERENCES cup_sizes(id)
            );
            
            CREATE TABLE IF NOT EXISTS price_adjustments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                adjust_date TEXT NOT NULL,
                recipe_id INTEGER NOT NULL,
                old_price REAL NOT NULL,
                new_price REAL NOT NULL,
                reason TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (recipe_id) REFERENCES recipes(id)
            );
            
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT
            );
        ''')
        
        self.conn.commit()
    
    def _upgrade_database(self):
        cursor = self.conn.cursor()
        
        def column_exists(table, column):
            cursor.execute(f"PRAGMA table_info({table})")
            columns = [row['name'] for row in cursor.fetchall()]
            return column in columns
        
        if not column_exists('ingredients', 'spec_amount'):
            cursor.execute("ALTER TABLE ingredients ADD COLUMN spec_amount REAL NOT NULL DEFAULT 0")
        if not column_exists('ingredients', 'spec_cost'):
            cursor.execute("ALTER TABLE ingredients ADD COLUMN spec_cost REAL NOT NULL DEFAULT 0")
        
        cursor.executescript('''
            CREATE TABLE IF NOT EXISTS stock_transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                transaction_date TEXT NOT NULL,
                ingredient_id INTEGER NOT NULL,
                change_type TEXT NOT NULL,
                change_quantity REAL NOT NULL DEFAULT 0,
                balance_after REAL NOT NULL DEFAULT 0,
                reference_type TEXT,
                reference_id INTEGER,
                unit_price REAL,
                operator TEXT,
                remark TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (ingredient_id) REFERENCES ingredients(id)
            );
            
            CREATE TABLE IF NOT EXISTS purchase_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                purchase_date TEXT NOT NULL,
                ingredient_id INTEGER NOT NULL,
                quantity REAL NOT NULL DEFAULT 0,
                unit_price REAL NOT NULL DEFAULT 0,
                total_cost REAL NOT NULL DEFAULT 0,
                status TEXT NOT NULL DEFAULT 'pending',
                supplier TEXT,
                remark TEXT,
                confirmed_at TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (ingredient_id) REFERENCES ingredients(id)
            );
        ''')
        
        cursor.execute("SELECT COUNT(*) FROM stock_transactions WHERE reference_type = 'initial'")
        if cursor.fetchone()[0] == 0:
            cursor.execute("SELECT id, name, stock_quantity, cost_price FROM ingredients WHERE stock_quantity > 0")
            for row in cursor.fetchall():
                cursor.execute('''
                    INSERT INTO stock_transactions 
                    (transaction_date, ingredient_id, change_type, change_quantity, 
                     balance_after, reference_type, reference_id, unit_price, remark)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    date.today().isoformat(),
                    row['id'],
                    'initial',
                    row['stock_quantity'],
                    row['stock_quantity'],
                    'initial',
                    row['id'],
                    row['cost_price'],
                    f"初始库存 - {row['name']}"
                ))
        
        self.conn.commit()
    
    def _insert_default_data(self):
        cursor = self.conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM cup_sizes")
        if cursor.fetchone()[0] == 0:
            cursor.executemany('''
                INSERT INTO cup_sizes (name, volume_ml, multiplier, sort_order)
                VALUES (?, ?, ?, ?)
            ''', [
                ('小杯', 240, 0.8, 1),
                ('中杯', 360, 1.0, 2),
                ('大杯', 480, 1.3, 3),
            ])
        
        cursor.execute("SELECT COUNT(*) FROM menu_groups")
        if cursor.fetchone()[0] == 0:
            cursor.executemany('''
                INSERT INTO menu_groups (name, season, sort_order)
                VALUES (?, ?, ?)
            ''', [
                ('经典咖啡', '全年', 1),
                ('创意特调', '全年', 2),
                ('夏日冰饮', '夏季', 3),
                ('冬日暖饮', '冬季', 4),
            ])
        
        cursor.execute("SELECT COUNT(*) FROM settings")
        if cursor.fetchone()[0] == 0:
            cursor.executemany('''
                INSERT INTO settings (key, value)
                VALUES (?, ?)
            ''', [
                ('target_margin', '0.65'),
                ('low_margin_threshold', '0.50'),
                ('default_cup_size_id', '2'),
                ('store_name', '我的咖啡馆'),
            ])
        
        self.conn.commit()
    
    def close(self):
        self.conn.close()
    
    def get_setting(self, key: str, default: str = None) -> Optional[str]:
        cursor = self.conn.cursor()
        cursor.execute("SELECT value FROM settings WHERE key = ?", (key,))
        row = cursor.fetchone()
        return row['value'] if row else default
    
    def set_setting(self, key: str, value: str):
        cursor = self.conn.cursor()
        cursor.execute('''
            INSERT OR REPLACE INTO settings (key, value)
            VALUES (?, ?)
        ''', (key, value))
        self.conn.commit()
    
    def add_ingredient(self, name: str, category: str, unit: str, spec: str = '',
                       spec_amount: float = 0, spec_cost: float = 0,
                       cost_price: float = 0, stock_quantity: float = 0,
                       min_stock: float = 0, supplier: str = '', remark: str = '') -> int:
        if spec_amount > 0 and spec_cost >= 0:
            cost_price = round(spec_cost / spec_amount, 6)
        
        cursor = self.conn.cursor()
        cursor.execute('''
            INSERT INTO ingredients (name, category, unit, spec, spec_amount, spec_cost,
                                     cost_price, stock_quantity, min_stock, supplier, remark)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (name, category, unit, spec, spec_amount, spec_cost,
              cost_price, stock_quantity, min_stock, supplier, remark))
        self.conn.commit()
        return cursor.lastrowid
    
    def update_ingredient(self, ingredient_id: int, **kwargs):
        if not kwargs:
            return
        
        spec_amount = kwargs.get('spec_amount')
        spec_cost = kwargs.get('spec_cost')
        
        if spec_amount is not None and spec_cost is not None and spec_amount > 0 and spec_cost >= 0:
            kwargs['cost_price'] = round(spec_cost / spec_amount, 6)
        elif spec_amount is not None or spec_cost is not None:
            ing = self.get_ingredient(ingredient_id)
            if ing:
                cur_spec_amount = spec_amount if spec_amount is not None else ing.get('spec_amount', 0)
                cur_spec_cost = spec_cost if spec_cost is not None else ing.get('spec_cost', 0)
                if cur_spec_amount > 0 and cur_spec_cost >= 0:
                    kwargs['cost_price'] = round(cur_spec_cost / cur_spec_amount, 6)
        
        fields = ', '.join(f"{k} = ?" for k in kwargs.keys())
        values = list(kwargs.values()) + [ingredient_id]
        cursor = self.conn.cursor()
        cursor.execute(f"UPDATE ingredients SET {fields}, updated_at = CURRENT_TIMESTAMP WHERE id = ?", values)
        self.conn.commit()
    
    def delete_ingredient(self, ingredient_id: int):
        cursor = self.conn.cursor()
        cursor.execute("DELETE FROM ingredients WHERE id = ?", (ingredient_id,))
        self.conn.commit()
    
    def get_ingredient(self, ingredient_id: int) -> Optional[Dict]:
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM ingredients WHERE id = ?", (ingredient_id,))
        row = cursor.fetchone()
        return dict(row) if row else None
    
    def get_ingredient_by_name(self, name: str) -> Optional[Dict]:
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM ingredients WHERE name = ? LIMIT 1", (name,))
        row = cursor.fetchone()
        return dict(row) if row else None
    
    def get_all_ingredients(self, category: str = None) -> List[Dict]:
        cursor = self.conn.cursor()
        if category:
            cursor.execute("SELECT * FROM ingredients WHERE category = ? ORDER BY name", (category,))
        else:
            cursor.execute("SELECT * FROM ingredients ORDER BY category, name")
        return [dict(row) for row in cursor.fetchall()]
    
    def get_ingredient_categories(self) -> List[str]:
        cursor = self.conn.cursor()
        cursor.execute("SELECT DISTINCT category FROM ingredients ORDER BY category")
        return [row['category'] for row in cursor.fetchall()]
    
    def add_recipe(self, name: str, group_id: int = None, base_price: float = 0,
                   suggested_price: float = 0, description: str = '') -> int:
        cursor = self.conn.cursor()
        cursor.execute('''
            INSERT INTO recipes (name, group_id, base_price, suggested_price, description)
            VALUES (?, ?, ?, ?, ?)
        ''', (name, group_id, base_price, suggested_price, description))
        self.conn.commit()
        return cursor.lastrowid
    
    def update_recipe(self, recipe_id: int, **kwargs):
        if not kwargs:
            return
        fields = ', '.join(f"{k} = ?" for k in kwargs.keys())
        values = list(kwargs.values()) + [recipe_id]
        cursor = self.conn.cursor()
        cursor.execute(f"UPDATE recipes SET {fields}, updated_at = CURRENT_TIMESTAMP WHERE id = ?", values)
        self.conn.commit()
    
    def delete_recipe(self, recipe_id: int):
        cursor = self.conn.cursor()
        cursor.execute("DELETE FROM recipe_ingredients WHERE recipe_id = ?", (recipe_id,))
        cursor.execute("DELETE FROM recipes WHERE id = ?", (recipe_id,))
        self.conn.commit()
    
    def get_recipe(self, recipe_id: int) -> Optional[Dict]:
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT r.*, g.name as group_name, g.season as group_season
            FROM recipes r
            LEFT JOIN menu_groups g ON r.group_id = g.id
            WHERE r.id = ?
        ''', (recipe_id,))
        row = cursor.fetchone()
        return dict(row) if row else None
    
    def get_all_recipes(self, group_id: int = None, active_only: bool = True) -> List[Dict]:
        cursor = self.conn.cursor()
        query = '''
            SELECT r.*, g.name as group_name, g.season as group_season
            FROM recipes r
            LEFT JOIN menu_groups g ON r.group_id = g.id
        '''
        conditions = []
        params = []
        if group_id is not None:
            conditions.append("r.group_id = ?")
            params.append(group_id)
        if active_only:
            conditions.append("r.is_active = 1")
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        query += " ORDER BY g.sort_order, r.sort_order, r.name"
        cursor.execute(query, params)
        return [dict(row) for row in cursor.fetchall()]
    
    def add_recipe_ingredient(self, recipe_id: int, ingredient_id: int,
                              base_quantity: float, sort_order: int = 0) -> int:
        cursor = self.conn.cursor()
        cursor.execute('''
            INSERT INTO recipe_ingredients (recipe_id, ingredient_id, base_quantity, sort_order)
            VALUES (?, ?, ?, ?)
        ''', (recipe_id, ingredient_id, base_quantity, sort_order))
        self.conn.commit()
        return cursor.lastrowid
    
    def update_recipe_ingredient(self, ri_id: int, **kwargs):
        if not kwargs:
            return
        fields = ', '.join(f"{k} = ?" for k in kwargs.keys())
        values = list(kwargs.values()) + [ri_id]
        cursor = self.conn.cursor()
        cursor.execute(f"UPDATE recipe_ingredients SET {fields} WHERE id = ?", values)
        self.conn.commit()
    
    def delete_recipe_ingredient(self, ri_id: int):
        cursor = self.conn.cursor()
        cursor.execute("DELETE FROM recipe_ingredients WHERE id = ?", (ri_id,))
        self.conn.commit()
    
    def get_recipe_ingredients(self, recipe_id: int) -> List[Dict]:
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT ri.*, i.name as ingredient_name, i.unit as ingredient_unit,
                   i.cost_price as ingredient_cost, i.category as ingredient_category
            FROM recipe_ingredients ri
            JOIN ingredients i ON ri.ingredient_id = i.id
            WHERE ri.recipe_id = ?
            ORDER BY ri.sort_order, ri.id
        ''', (recipe_id,))
        return [dict(row) for row in cursor.fetchall()]
    
    def get_cup_sizes(self) -> List[Dict]:
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM cup_sizes ORDER BY sort_order, id")
        return [dict(row) for row in cursor.fetchall()]
    
    def get_cup_size(self, size_id: int) -> Optional[Dict]:
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM cup_sizes WHERE id = ?", (size_id,))
        row = cursor.fetchone()
        return dict(row) if row else None
    
    def get_menu_groups(self) -> List[Dict]:
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM menu_groups ORDER BY sort_order, name")
        return [dict(row) for row in cursor.fetchall()]
    
    def add_menu_group(self, name: str, season: str = '') -> int:
        cursor = self.conn.cursor()
        cursor.execute('''
            INSERT INTO menu_groups (name, season)
            VALUES (?, ?)
        ''', (name, season))
        self.conn.commit()
        return cursor.lastrowid
    
    def update_menu_group(self, group_id: int, **kwargs):
        if not kwargs:
            return
        fields = ', '.join(f"{k} = ?" for k in kwargs.keys())
        values = list(kwargs.values()) + [group_id]
        cursor = self.conn.cursor()
        cursor.execute(f"UPDATE menu_groups SET {fields} WHERE id = ?", values)
        self.conn.commit()
    
    def delete_menu_group(self, group_id: int):
        cursor = self.conn.cursor()
        cursor.execute("UPDATE recipes SET group_id = NULL WHERE group_id = ?", (group_id,))
        cursor.execute("DELETE FROM menu_groups WHERE id = ?", (group_id,))
        self.conn.commit()
    
    def set_sales_forecast(self, forecast_date: str, recipe_id: int, cup_size_id: int, quantity: int):
        cursor = self.conn.cursor()
        cursor.execute('''
            INSERT OR REPLACE INTO sales_forecast (forecast_date, recipe_id, cup_size_id, quantity)
            VALUES (?, ?, ?, ?)
        ''', (forecast_date, recipe_id, cup_size_id, quantity))
        self.conn.commit()
    
    def get_sales_forecast(self, forecast_date: str) -> List[Dict]:
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT sf.*, r.name as recipe_name, cs.name as cup_size_name
            FROM sales_forecast sf
            JOIN recipes r ON sf.recipe_id = r.id
            JOIN cup_sizes cs ON sf.cup_size_id = cs.id
            WHERE sf.forecast_date = ?
            ORDER BY r.name, cs.sort_order
        ''', (forecast_date,))
        return [dict(row) for row in cursor.fetchall()]
    
    def add_waste_record(self, record_date: str, ingredient_id: int,
                         quantity: float, reason: str = '', remark: str = '') -> int:
        cursor = self.conn.cursor()
        cursor.execute('''
            INSERT INTO waste_records (record_date, ingredient_id, quantity, reason, remark)
            VALUES (?, ?, ?, ?, ?)
        ''', (record_date, ingredient_id, quantity, reason, remark))
        self.conn.commit()
        return cursor.lastrowid
    
    def get_waste_records(self, start_date: str = None, end_date: str = None) -> List[Dict]:
        cursor = self.conn.cursor()
        query = '''
            SELECT wr.*, i.name as ingredient_name, i.unit as ingredient_unit
            FROM waste_records wr
            JOIN ingredients i ON wr.ingredient_id = i.id
        '''
        conditions = []
        params = []
        if start_date:
            conditions.append("wr.record_date >= ?")
            params.append(start_date)
        if end_date:
            conditions.append("wr.record_date <= ?")
            params.append(end_date)
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        query += " ORDER BY wr.record_date DESC, wr.id DESC"
        cursor.execute(query, params)
        return [dict(row) for row in cursor.fetchall()]
    
    def add_sales_data(self, sale_date: str, recipe_id: int, cup_size_id: int,
                       quantity: int, revenue: float, cost: float) -> int:
        cursor = self.conn.cursor()
        cursor.execute('''
            INSERT INTO sales_data (sale_date, recipe_id, cup_size_id, quantity, revenue, cost)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (sale_date, recipe_id, cup_size_id, quantity, revenue, cost))
        self.conn.commit()
        return cursor.lastrowid
    
    def get_sales_data(self, start_date: str = None, end_date: str = None) -> List[Dict]:
        cursor = self.conn.cursor()
        query = '''
            SELECT sd.*, r.name as recipe_name, cs.name as cup_size_name
            FROM sales_data sd
            JOIN recipes r ON sd.recipe_id = r.id
            JOIN cup_sizes cs ON sd.cup_size_id = cs.id
        '''
        conditions = []
        params = []
        if start_date:
            conditions.append("sd.sale_date >= ?")
            params.append(start_date)
        if end_date:
            conditions.append("sd.sale_date <= ?")
            params.append(end_date)
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        query += " ORDER BY sd.sale_date DESC, sd.id DESC"
        cursor.execute(query, params)
        return [dict(row) for row in cursor.fetchall()]
    
    def calculate_recipe_cost(self, recipe_id: int, cup_size_id: int = None) -> float:
        ingredients = self.get_recipe_ingredients(recipe_id)
        total_cost = 0
        multiplier = 1.0
        
        if cup_size_id:
            cup_size = self.get_cup_size(cup_size_id)
            if cup_size:
                multiplier = cup_size['multiplier']
        
        for ing in ingredients:
            total_cost += ing['base_quantity'] * multiplier * ing['ingredient_cost']
        
        return round(total_cost, 2)
    
    def get_sales_summary(self, start_date: str, end_date: str) -> List[Dict]:
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT r.id as recipe_id, r.name as recipe_name,
                   SUM(sd.quantity) as total_quantity,
                   SUM(sd.revenue) as total_revenue,
                   SUM(sd.cost) as total_cost
            FROM sales_data sd
            JOIN recipes r ON sd.recipe_id = r.id
            WHERE sd.sale_date >= ? AND sd.sale_date <= ?
            GROUP BY r.id, r.name
            ORDER BY total_quantity DESC
        ''', (start_date, end_date))
        return [dict(row) for row in cursor.fetchall()]
    
    def get_low_stock_ingredients(self) -> List[Dict]:
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT * FROM ingredients
            WHERE stock_quantity <= min_stock AND min_stock > 0
            ORDER BY stock_quantity ASC
        ''')
        return [dict(row) for row in cursor.fetchall()]
    
    def batch_adjust_price(self, recipe_ids: List[int], percentage: float, reason: str = ''):
        cursor = self.conn.cursor()
        adjust_date = date.today().isoformat()
        for rid in recipe_ids:
            recipe = self.get_recipe(rid)
            if recipe:
                old_price = recipe['base_price']
                new_price = round(old_price * (1 + percentage), 2)
                cursor.execute('''
                    INSERT INTO price_adjustments (adjust_date, recipe_id, old_price, new_price, reason)
                    VALUES (?, ?, ?, ?, ?)
                ''', (adjust_date, rid, old_price, new_price, reason))
                cursor.execute("UPDATE recipes SET base_price = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                             (new_price, rid))
        self.conn.commit()

    def _record_stock_transaction(self, ingredient_id: int, change_type: str, change_quantity: float,
                                  unit_price: float = None, reference_type: str = None,
                                  reference_id: int = None, operator: str = None, remark: str = ''):
        cursor = self.conn.cursor()
        cursor.execute("SELECT stock_quantity FROM ingredients WHERE id = ?", (ingredient_id,))
        row = cursor.fetchone()
        balance_after = row['stock_quantity'] if row else 0

        cursor.execute('''
            INSERT INTO stock_transactions 
            (transaction_date, ingredient_id, change_type, change_quantity, balance_after,
             reference_type, reference_id, unit_price, operator, remark)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            date.today().isoformat(),
            ingredient_id,
            change_type,
            change_quantity,
            balance_after,
            reference_type,
            reference_id,
            unit_price,
            operator,
            remark
        ))
        return cursor.lastrowid

    def add_waste_record(self, record_date: str, ingredient_id: int, quantity: float,
                         reason: str = '', remark: str = ''):
        cursor = self.conn.cursor()
        ingredient = self.get_ingredient(ingredient_id)
        if not ingredient:
            return None

        cursor.execute('''
            INSERT INTO waste_records (record_date, ingredient_id, quantity, reason, remark)
            VALUES (?, ?, ?, ?, ?)
        ''', (record_date, ingredient_id, quantity, reason, remark))
        waste_id = cursor.lastrowid

        new_stock = max(0, ingredient['stock_quantity'] - quantity)
        cursor.execute("UPDATE ingredients SET stock_quantity = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                      (new_stock, ingredient_id))

        self._record_stock_transaction(
            ingredient_id,
            'waste',
            -quantity,
            ingredient['cost_price'],
            'waste',
            waste_id,
            remark=f"损耗: {reason}" if reason else "损耗"
        )

        self.conn.commit()
        return waste_id

    def add_sales_data(self, sale_date: str, recipe_id: int, cup_size_id: int,
                       quantity: int, revenue: float = 0):
        cursor = self.conn.cursor()
        recipe_cost = self.calculate_recipe_cost(recipe_id, cup_size_id)
        cost = round(recipe_cost * quantity, 2)

        cursor.execute('''
            INSERT INTO sales_data (sale_date, recipe_id, cup_size_id, quantity, revenue, cost)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (sale_date, recipe_id, cup_size_id, quantity, revenue, cost))
        sale_id = cursor.lastrowid

        cursor.execute('''
            SELECT ri.ingredient_id, ri.base_quantity * cs.multiplier as used_qty, i.cost_price
            FROM recipe_ingredients ri
            JOIN cup_sizes cs ON cs.id = ?
            JOIN ingredients i ON i.id = ri.ingredient_id
            WHERE ri.recipe_id = ?
        ''', (cup_size_id, recipe_id))

        for row in cursor.fetchall():
            ing_id = row['ingredient_id']
            used_qty = row['used_qty'] * quantity
            cursor.execute("SELECT stock_quantity FROM ingredients WHERE id = ?", (ing_id,))
            current = cursor.fetchone()['stock_quantity']
            new_stock = max(0, current - used_qty)
            cursor.execute("UPDATE ingredients SET stock_quantity = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                          (new_stock, ing_id))

            cursor.execute("SELECT name FROM recipes WHERE id = ?", (recipe_id,))
            rname = cursor.fetchone()['name']
            cursor.execute("SELECT name FROM cup_sizes WHERE id = ?", (cup_size_id,))
            cname = cursor.fetchone()['name']

            self._record_stock_transaction(
                ing_id,
                'sale',
                -used_qty,
                row['cost_price'],
                'sale',
                sale_id,
                remark=f"销售扣减: {rname} {cname} x{quantity}"
            )

        self.conn.commit()
        return sale_id

    def add_purchase_record(self, purchase_date: str, ingredient_id: int, quantity: float,
                            unit_price: float, supplier: str = '', remark: str = ''):
        cursor = self.conn.cursor()
        total_cost = round(quantity * unit_price, 2)
        cursor.execute('''
            INSERT INTO purchase_records 
            (purchase_date, ingredient_id, quantity, unit_price, total_cost, 
             status, supplier, remark)
            VALUES (?, ?, ?, ?, ?, 'pending', ?, ?)
        ''', (purchase_date, ingredient_id, quantity, unit_price, total_cost, supplier, remark))
        self.conn.commit()
        return cursor.lastrowid

    def get_purchase_records(self, status: str = None, start_date: str = None, end_date: str = None):
        cursor = self.conn.cursor()
        sql = '''
            SELECT pr.*, i.name as ingredient_name, i.unit, i.spec
            FROM purchase_records pr
            JOIN ingredients i ON i.id = pr.ingredient_id
            WHERE 1=1
        '''
        params = []
        if status:
            sql += " AND pr.status = ?"
            params.append(status)
        if start_date:
            sql += " AND pr.purchase_date >= ?"
            params.append(start_date)
        if end_date:
            sql += " AND pr.purchase_date <= ?"
            params.append(end_date)
        sql += " ORDER BY pr.purchase_date DESC, pr.id DESC"
        cursor.execute(sql, params)
        return [dict(row) for row in cursor.fetchall()]

    def confirm_purchase(self, purchase_id: int):
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM purchase_records WHERE id = ? AND status = 'pending'", (purchase_id,))
        pr = cursor.fetchone()
        if not pr:
            return False

        ingredient = self.get_ingredient(pr['ingredient_id'])
        if not ingredient:
            return False

        new_stock = ingredient['stock_quantity'] + pr['quantity']
        cursor.execute('''
            UPDATE ingredients SET stock_quantity = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?
        ''', (new_stock, pr['ingredient_id']))

        cursor.execute('''
            UPDATE purchase_records SET status = 'confirmed', confirmed_at = CURRENT_TIMESTAMP WHERE id = ?
        ''', (purchase_id,))

        cursor.execute("SELECT name FROM ingredients WHERE id = ?", (pr['ingredient_id'],))
        iname = cursor.fetchone()['name']

        self._record_stock_transaction(
            pr['ingredient_id'],
            'purchase',
            pr['quantity'],
            pr['unit_price'],
            'purchase',
            purchase_id,
            remark=f"采购入库: {iname} +{pr['quantity']}{ingredient['unit']}"
        )

        self.conn.commit()
        return True

    def adjust_stock(self, ingredient_id: int, actual_quantity: float,
                     operator: str = '', remark: str = '') -> int:
        cursor = self.conn.cursor()
        ingredient = self.get_ingredient(ingredient_id)
        if not ingredient:
            return 0

        old_stock = ingredient['stock_quantity']
        change_qty = actual_quantity - old_stock
        unit_price = ingredient['cost_price']

        cursor.execute('''
            UPDATE ingredients SET stock_quantity = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        ''', (actual_quantity, ingredient_id))

        diff_amount = round(change_qty * unit_price, 2)

        cursor.execute('''
            INSERT INTO stock_transactions 
            (transaction_date, ingredient_id, change_type, change_quantity, balance_after,
             reference_type, reference_id, unit_price, operator, remark)
            VALUES (?, ?, 'adjust', ?, ?, 'adjust', NULL, ?, ?, ?)
        ''', (
            date.today().isoformat(),
            ingredient_id,
            change_qty,
            actual_quantity,
            unit_price,
            operator,
            f"盘点调整: {old_stock:.2f}{ingredient['unit']} → {actual_quantity:.2f}{ingredient['unit']} (差异: {change_qty:+.2f}, ¥{diff_amount:+,.2f})" + (f" - {remark}" if remark else "")
        ))

        txn_id = cursor.lastrowid
        self.conn.commit()
        return txn_id

    def batch_adjust_stock(self, adjustments: List[Dict], operator: str = '') -> int:
        count = 0
        for adj in adjustments:
            if self.adjust_stock(
                adj['ingredient_id'],
                adj['actual_quantity'],
                operator,
                adj.get('remark', '')
            ):
                count += 1
        return count

    def get_stock_transactions(self, ingredient_id: int = None, start_date: str = None,
                               end_date: str = None, limit: int = 200):
        cursor = self.conn.cursor()
        sql = '''
            SELECT st.*, i.name as ingredient_name, i.unit
            FROM stock_transactions st
            JOIN ingredients i ON i.id = st.ingredient_id
            WHERE 1=1
        '''
        params = []
        if ingredient_id:
            sql += " AND st.ingredient_id = ?"
            params.append(ingredient_id)
        if start_date:
            sql += " AND st.transaction_date >= ?"
            params.append(start_date)
        if end_date:
            sql += " AND st.transaction_date <= ?"
            params.append(end_date)
        sql += " ORDER BY st.transaction_date DESC, st.id DESC LIMIT ?"
        params.append(limit)
        cursor.execute(sql, params)
        return [dict(row) for row in cursor.fetchall()]

    def get_sales_analysis(self, start_date: str, end_date: str, group_id: int = None,
                           cup_size_id: int = None):
        cursor = self.conn.cursor()
        sql = '''
            SELECT 
                r.id as recipe_id,
                r.name as recipe_name,
                cs.id as cup_size_id,
                cs.name as cup_size_name,
                cs.volume_ml,
                mg.name as group_name,
                SUM(sd.quantity) as total_quantity,
                SUM(sd.revenue) as total_revenue,
                SUM(sd.cost) as total_cost,
                (SUM(sd.revenue) - SUM(sd.cost)) as total_profit,
                CASE WHEN SUM(sd.revenue) > 0 
                     THEN ROUND((SUM(sd.revenue) - SUM(sd.cost)) / SUM(sd.revenue) * 100, 2)
                     ELSE 0 END as profit_margin
            FROM sales_data sd
            JOIN recipes r ON r.id = sd.recipe_id
            JOIN cup_sizes cs ON cs.id = sd.cup_size_id
            LEFT JOIN menu_groups mg ON mg.id = r.group_id
            WHERE sd.sale_date BETWEEN ? AND ?
        '''
        params = [start_date, end_date]
        if group_id:
            sql += " AND r.group_id = ?"
            params.append(group_id)
        if cup_size_id:
            sql += " AND sd.cup_size_id = ?"
            params.append(cup_size_id)
        sql += '''
            GROUP BY sd.recipe_id, sd.cup_size_id, r.id, r.name, cs.id, cs.name, cs.volume_ml, mg.name
            ORDER BY total_quantity DESC, total_revenue DESC
        '''
        cursor.execute(sql, params)
        return [dict(row) for row in cursor.fetchall()]

    def get_daily_sales_trend(self, recipe_id: int, cup_size_id: int, days: int = 7):
        cursor = self.conn.cursor()
        cursor.execute(f'''
            SELECT 
                sd.sale_date,
                SUM(sd.quantity) as quantity,
                SUM(sd.revenue) as revenue,
                SUM(sd.cost) as cost
            FROM sales_data sd
            WHERE sd.recipe_id = ? AND sd.cup_size_id = ?
              AND sd.sale_date >= DATE('now', '-{days} days')
            GROUP BY sd.sale_date
            ORDER BY sd.sale_date ASC
        ''', (recipe_id, cup_size_id))
        return [dict(row) for row in cursor.fetchall()]

    def get_daily_sales_summary(self, start_date: str, end_date: str):
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT 
                sd.sale_date,
                SUM(sd.quantity) as total_cups,
                SUM(sd.revenue) as total_revenue,
                SUM(sd.cost) as total_cost,
                (SUM(sd.revenue) - SUM(sd.cost)) as total_profit,
                CASE WHEN SUM(sd.revenue) > 0 
                     THEN ROUND((SUM(sd.revenue) - SUM(sd.cost)) / SUM(sd.revenue) * 100, 2)
                     ELSE 0 END as profit_margin
            FROM sales_data sd
            WHERE sd.sale_date BETWEEN ? AND ?
            GROUP BY sd.sale_date
            ORDER BY sd.sale_date ASC
        ''', (start_date, end_date))
        return [dict(row) for row in cursor.fetchall()]

    def get_group_sales_analysis(self, start_date: str, end_date: str):
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT 
                mg.id as group_id,
                mg.name as group_name,
                COUNT(DISTINCT sd.recipe_id) as recipe_count,
                SUM(sd.quantity) as total_quantity,
                SUM(sd.revenue) as total_revenue,
                SUM(sd.cost) as total_cost,
                (SUM(sd.revenue) - SUM(sd.cost)) as total_profit,
                CASE WHEN SUM(sd.revenue) > 0 
                     THEN ROUND((SUM(sd.revenue) - SUM(sd.cost)) / SUM(sd.revenue) * 100, 2)
                     ELSE 0 END as profit_margin
            FROM sales_data sd
            JOIN recipes r ON r.id = sd.recipe_id
            LEFT JOIN menu_groups mg ON mg.id = r.group_id
            WHERE sd.sale_date BETWEEN ? AND ?
            GROUP BY r.group_id, mg.id, mg.name
            ORDER BY total_revenue DESC
        ''', (start_date, end_date))
        return [dict(row) for row in cursor.fetchall()]

    def get_ingredient_consumption_analysis(self, start_date: str, end_date: str):
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT 
                i.id as ingredient_id,
                i.name as ingredient_name,
                i.category,
                i.unit,
                i.cost_price,
                SUM(CASE WHEN st.change_type = 'sale' THEN ABS(st.change_quantity) ELSE 0 END) as sale_consumption,
                SUM(CASE WHEN st.change_type = 'waste' THEN ABS(st.change_quantity) ELSE 0 END) as waste_consumption,
                SUM(CASE WHEN st.change_type = 'purchase' THEN st.change_quantity ELSE 0 END) as purchase_amount,
                (SUM(CASE WHEN st.change_type = 'sale' THEN ABS(st.change_quantity) ELSE 0 END) * i.cost_price) as sale_cost,
                (SUM(CASE WHEN st.change_type = 'waste' THEN ABS(st.change_quantity) ELSE 0 END) * i.cost_price) as waste_cost,
                (SUM(CASE WHEN st.change_type = 'purchase' THEN st.change_quantity ELSE 0 END) * i.cost_price) as purchase_cost
            FROM stock_transactions st
            JOIN ingredients i ON i.id = st.ingredient_id
            WHERE st.transaction_date BETWEEN ? AND ?
            GROUP BY st.ingredient_id, i.id, i.name, i.category, i.unit, i.cost_price
            ORDER BY waste_cost DESC, sale_cost DESC
        ''', (start_date, end_date))
        return [dict(row) for row in cursor.fetchall()]

    def get_category_consumption_analysis(self, start_date: str, end_date: str):
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT 
                i.category,
                COUNT(DISTINCT i.id) as ingredient_count,
                SUM(CASE WHEN st.change_type = 'sale' THEN ABS(st.change_quantity) ELSE 0 END) as total_sale_qty,
                SUM(CASE WHEN st.change_type = 'waste' THEN ABS(st.change_quantity) ELSE 0 END) as total_waste_qty,
                SUM(CASE WHEN st.change_type = 'purchase' THEN st.change_quantity ELSE 0 END) as total_purchase_qty,
                SUM(
                    CASE WHEN st.change_type = 'sale' 
                         THEN ABS(st.change_quantity) * st.unit_price 
                         ELSE 0 END
                ) as total_sale_cost,
                SUM(
                    CASE WHEN st.change_type = 'waste' 
                         THEN ABS(st.change_quantity) * st.unit_price 
                         ELSE 0 END
                ) as total_waste_cost,
                CASE 
                    WHEN SUM(CASE WHEN st.change_type = 'sale' THEN ABS(st.change_quantity) ELSE 0 END) > 0
                    THEN ROUND(
                        SUM(CASE WHEN st.change_type = 'waste' THEN ABS(st.change_quantity) ELSE 0 END) * 100.0
                        / SUM(CASE WHEN st.change_type = 'sale' THEN ABS(st.change_quantity) ELSE 0 END),
                        2
                    )
                    ELSE 0
                END as waste_rate
            FROM stock_transactions st
            JOIN ingredients i ON i.id = st.ingredient_id
            WHERE st.transaction_date BETWEEN ? AND ?
            GROUP BY i.category
            ORDER BY total_waste_cost DESC
        ''', (start_date, end_date))
        return [dict(row) for row in cursor.fetchall()]

    def get_comprehensive_profit_analysis(self, start_date: str, end_date: str):
        cursor = self.conn.cursor()

        cursor.execute('''
            SELECT 
                SUM(revenue) as total_revenue,
                SUM(cost) as total_cost,
                SUM(quantity) as total_cups
            FROM sales_data
            WHERE sale_date BETWEEN ? AND ?
        ''', (start_date, end_date))
        sales_row = cursor.fetchone()

        cursor.execute('''
            SELECT 
                SUM(quantity * cost_price) as total_waste_cost,
                SUM(quantity) as total_waste_qty
            FROM waste_records w
            JOIN ingredients i ON i.id = w.ingredient_id
            WHERE w.record_date BETWEEN ? AND ?
        ''', (start_date, end_date))
        waste_row = cursor.fetchone()

        cursor.execute('''
            SELECT 
                SUM(total_cost) as total_purchase_cost,
                SUM(quantity) as total_purchase_qty
            FROM purchase_records
            WHERE status = 'confirmed' AND purchase_date BETWEEN ? AND ?
        ''', (start_date, end_date))
        purchase_row = cursor.fetchone()

        total_revenue = sales_row['total_revenue'] if sales_row and sales_row['total_revenue'] else 0
        total_cogs = sales_row['total_cost'] if sales_row and sales_row['total_cost'] else 0
        total_waste_cost = waste_row['total_waste_cost'] if waste_row and waste_row['total_waste_cost'] else 0
        total_purchase_cost = purchase_row['total_purchase_cost'] if purchase_row and purchase_row['total_purchase_cost'] else 0
        total_cups = sales_row['total_cups'] if sales_row and sales_row['total_cups'] else 0

        gross_profit = total_revenue - total_cogs
        net_profit = gross_profit - total_waste_cost
        gross_margin = (gross_profit / total_revenue * 100) if total_revenue > 0 else 0
        net_margin = (net_profit / total_revenue * 100) if total_revenue > 0 else 0

        return {
            'start_date': start_date,
            'end_date': end_date,
            'total_revenue': round(total_revenue, 2),
            'total_cogs': round(total_cogs, 2),
            'gross_profit': round(gross_profit, 2),
            'gross_margin': round(gross_margin, 2),
            'total_waste_cost': round(total_waste_cost, 2),
            'total_waste_qty': waste_row['total_waste_qty'] if waste_row and waste_row['total_waste_qty'] else 0,
            'total_purchase_cost': round(total_purchase_cost, 2),
            'total_purchase_qty': purchase_row['total_purchase_qty'] if purchase_row and purchase_row['total_purchase_qty'] else 0,
            'net_profit': round(net_profit, 2),
            'net_margin': round(net_margin, 2),
            'total_cups': total_cups,
            'waste_ratio': round(total_waste_cost / total_cogs * 100, 2) if total_cogs > 0 else 0,
        }
