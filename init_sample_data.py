from db.database import Database
from datetime import date, timedelta

def init_sample_data():
    db = Database()
    
    ingredients_data = [
        ("意式拼配咖啡豆", "咖啡豆", "g", "250g/包", 250, 85.0, 0, 2000, 500, "本地烘焙坊", ""),
        ("单品咖啡豆", "咖啡豆", "g", "200g/包", 200, 120.0, 0, 1000, 300, "精品咖啡供应商", ""),
        ("全脂牛奶", "牛奶", "ml", "1L/盒", 1000, 12.0, 0, 10000, 3000, "乳业公司", "冷藏保存"),
        ("燕麦奶", "牛奶", "ml", "1L/盒", 1000, 25.0, 0, 5000, 1000, "植物奶供应商", "植物基"),
        ("香草糖浆", "糖浆", "ml", "750ml/瓶", 750, 65.0, 0, 2000, 500, "糖浆品牌商", ""),
        ("焦糖糖浆", "糖浆", "ml", "750ml/瓶", 750, 60.0, 0, 1800, 500, "糖浆品牌商", ""),
        ("榛果糖浆", "糖浆", "ml", "750ml/瓶", 750, 70.0, 0, 1500, 300, "糖浆品牌商", ""),
        ("巧克力酱", "糖浆", "g", "500g/瓶", 500, 45.0, 0, 1200, 300, "巧克力品牌", ""),
        ("红茶", "茶叶", "g", "100g/包", 100, 80.0, 0, 500, 200, "茶叶供应商", ""),
        ("抹茶粉", "茶叶", "g", "100g/罐", 100, 150.0, 0, 300, 100, "日本进口", "高级"),
        ("奶油", "乳制品", "ml", "500ml/盒", 500, 20.0, 0, 2000, 500, "乳业公司", "冷藏"),
        ("冰块", "其他", "g", "自制", 0, 0, 0.0005, 50000, 10000, "自制", ""),
    ]
    
    ingredient_ids = {}
    for ing in ingredients_data:
        iid = db.add_ingredient(*ing)
        ingredient_ids[ing[0]] = iid
    
    groups = db.get_menu_groups()
    group_map = {g['name']: g['id'] for g in groups}
    
    recipes_data = [
        ("美式咖啡", group_map.get("经典咖啡"), 22.0, True, "经典美式，纯粹咖啡香"),
        ("拿铁", group_map.get("经典咖啡"), 28.0, True, "丝滑牛奶与浓缩的完美结合"),
        ("卡布奇诺", group_map.get("经典咖啡"), 26.0, True, "绵密奶泡，经典意式"),
        ("摩卡", group_map.get("经典咖啡"), 32.0, True, "巧克力与咖啡的邂逅"),
        ("焦糖玛奇朵", group_map.get("创意特调"), 35.0, True, "焦糖与香草的甜蜜组合"),
        ("抹茶拿铁", group_map.get("创意特调"), 33.0, True, "日式抹茶与牛奶的融合"),
        ("冰美式", group_map.get("夏日冰饮"), 22.0, True, "清爽冰咖啡"),
        ("冰拿铁", group_map.get("夏日冰饮"), 28.0, True, "冰爽拿铁"),
        ("生椰拿铁", group_map.get("夏日冰饮"), 32.0, True, "椰香浓郁，夏日必备"),
        ("热巧克力", group_map.get("冬日暖饮"), 26.0, True, "浓郁巧克力，温暖冬日"),
        ("红茶拿铁", group_map.get("冬日暖饮"), 24.0, True, "红茶与牛奶的温暖组合"),
    ]
    
    recipe_ingredients = {
        "美式咖啡": [
            ("意式拼配咖啡豆", 18),
            ("冰块", 150),
        ],
        "拿铁": [
            ("意式拼配咖啡豆", 18),
            ("全脂牛奶", 250),
            ("奶油", 10),
        ],
        "卡布奇诺": [
            ("意式拼配咖啡豆", 18),
            ("全脂牛奶", 180),
            ("奶油", 20),
        ],
        "摩卡": [
            ("意式拼配咖啡豆", 18),
            ("全脂牛奶", 200),
            ("巧克力酱", 25),
            ("奶油", 15),
        ],
        "焦糖玛奇朵": [
            ("意式拼配咖啡豆", 18),
            ("全脂牛奶", 240),
            ("香草糖浆", 15),
            ("焦糖糖浆", 10),
        ],
        "抹茶拿铁": [
            ("抹茶粉", 5),
            ("全脂牛奶", 280),
            ("香草糖浆", 10),
        ],
        "冰美式": [
            ("意式拼配咖啡豆", 18),
            ("冰块", 200),
        ],
        "冰拿铁": [
            ("意式拼配咖啡豆", 18),
            ("全脂牛奶", 250),
            ("冰块", 100),
        ],
        "生椰拿铁": [
            ("意式拼配咖啡豆", 18),
            ("燕麦奶", 200),
            ("冰块", 150),
            ("焦糖糖浆", 5),
        ],
        "热巧克力": [
            ("巧克力酱", 40),
            ("全脂牛奶", 280),
            ("奶油", 20),
        ],
        "红茶拿铁": [
            ("红茶", 6),
            ("全脂牛奶", 250),
            ("香草糖浆", 10),
        ],
    }
    
    for rname, gid, price, active, desc in recipes_data:
        rid = db.add_recipe(rname, gid, price, 0, desc)
        db.update_recipe(rid, is_active=1 if active else 0)
        
        ings = recipe_ingredients.get(rname, [])
        for idx, (iname, qty) in enumerate(ings):
            iid = ingredient_ids.get(iname)
            if iid:
                db.add_recipe_ingredient(rid, iid, qty, idx + 1)
    
    today = date.today()
    cup_sizes = db.get_cup_sizes()
    recipes = db.get_all_recipes()
    
    for recipe in recipes[:6]:
        for cup in cup_sizes:
            base_qty = 10 if cup['name'] == '中杯' else (5 if cup['name'] == '小杯' else 8)
            qty = base_qty + hash(recipe['name']) % 10
            db.set_sales_forecast(today.isoformat(), recipe['id'], cup['id'], qty)
    
    for day_offset in range(7):
        sale_date = today - timedelta(days=day_offset + 1)
        for recipe in recipes[:5]:
            for cup in cup_sizes[:2]:
                qty = 5 + hash(recipe['name'] + str(day_offset)) % 15
                cost = db.calculate_recipe_cost(recipe['id'], cup['id']) * qty
                revenue = recipe['base_price'] * cup['multiplier'] * qty
                db.add_sales_data(
                    sale_date.isoformat(),
                    recipe['id'],
                    cup['id'],
                    qty,
                    round(revenue, 2),
                    round(cost, 2)
                )
    
    print("示例数据初始化完成！")
    print(f"- 原料: {len(ingredients_data)} 种")
    print(f"- 配方: {len(recipes_data)} 个")
    print(f"- 杯型: {len(cup_sizes)} 种")
    print(f"- 菜单分组: {len(groups)} 个")
    print(f"- 今日销量预测: 已生成")
    print(f"- 近7天销售数据: 已生成")

if __name__ == "__main__":
    init_sample_data()
