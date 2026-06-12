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
        self._create_tables()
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
