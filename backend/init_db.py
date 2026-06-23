import sqlite3
import os
from werkzeug.security import generate_password_hash

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'toys.db')


def _column_exists(cursor, table, column):
    rows = cursor.execute(f'PRAGMA table_info({table})').fetchall()
    return any(r[1] == column for r in rows)


def _add_column_if_missing(cursor, table, column, definition):
    if not _column_exists(cursor, table, column):
        cursor.execute(f'ALTER TABLE {table} ADD COLUMN {column} {definition}')


def _create_tables(conn):
    c = conn.cursor()

    # toys 主表（迁移前先确保存在；fresh DB 也能用）
    c.execute('''
        CREATE TABLE IF NOT EXISTS toys (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            grade INTEGER NOT NULL,
            price REAL,
            category TEXT,
            image TEXT,
            description TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # 扩展 toys（新增列，迁移式）
    _add_column_if_missing(c, 'toys', 'difficulty', "TEXT DEFAULT '中等'")
    _add_column_if_missing(c, 'toys', 'points_cost', 'INTEGER DEFAULT 50')
    _add_column_if_missing(c, 'toys', 'unlock_tier', 'INTEGER DEFAULT 1')
    _add_column_if_missing(c, 'toys', 'is_limited', 'INTEGER DEFAULT 0')
    _add_column_if_missing(c, 'toys', 'limited_until', 'TEXT')

    # ---------- 习惯养成核心表 ----------
    c.execute('''
        CREATE TABLE IF NOT EXISTS children (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            grade INTEGER NOT NULL,
            avatar TEXT,
            total_stars INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS parents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS habits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            grade INTEGER NOT NULL,
            difficulty TEXT DEFAULT '中等',
            stars INTEGER DEFAULT 1,
            schedule TEXT DEFAULT 'daily',
            icon TEXT,
            active INTEGER DEFAULT 1,
            created_by INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(created_by) REFERENCES parents(id)
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS checkins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            child_id INTEGER NOT NULL,
            habit_id INTEGER NOT NULL,
            date TEXT NOT NULL,
            status TEXT DEFAULT 'pending',
            note TEXT,
            source TEXT DEFAULT 'manual',
            approved_by INTEGER,
            approved_at TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(child_id) REFERENCES children(id),
            FOREIGN KEY(habit_id) REFERENCES habits(id)
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            child_id INTEGER NOT NULL,
            delta INTEGER NOT NULL,
            type TEXT NOT NULL,
            ref_id INTEGER,
            note TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(child_id) REFERENCES children(id)
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS redemptions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            child_id INTEGER NOT NULL,
            toy_id INTEGER NOT NULL,
            cost INTEGER NOT NULL,
            status TEXT DEFAULT 'pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(child_id) REFERENCES children(id),
            FOREIGN KEY(toy_id) REFERENCES toys(id)
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS badges (
            code TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            icon TEXT,
            condition_json TEXT
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS child_badges (
            child_id INTEGER NOT NULL,
            badge_code TEXT NOT NULL,
            earned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY(child_id, badge_code),
            FOREIGN KEY(child_id) REFERENCES children(id),
            FOREIGN KEY(badge_code) REFERENCES badges(code)
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS streaks (
            child_id INTEGER NOT NULL,
            habit_id INTEGER NOT NULL,
            current_streak INTEGER DEFAULT 0,
            best_streak INTEGER DEFAULT 0,
            shields_remaining INTEGER DEFAULT 2,
            last_checkin_date TEXT,
            PRIMARY KEY(child_id, habit_id),
            FOREIGN KEY(child_id) REFERENCES children(id),
            FOREIGN KEY(habit_id) REFERENCES habits(id)
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS treasure_chests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            child_id INTEGER NOT NULL,
            granted_date TEXT NOT NULL,
            opened INTEGER DEFAULT 0,
            reward_stars INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(child_id) REFERENCES children(id)
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS limited_offers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            toy_id INTEGER NOT NULL,
            child_id INTEGER NOT NULL,
            appeared_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(toy_id) REFERENCES toys(id),
            FOREIGN KEY(child_id) REFERENCES children(id)
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS tier_thresholds (
            tier INTEGER PRIMARY KEY,
            stars_required INTEGER NOT NULL,
            title TEXT
        )
    ''')

    # ---------- AI 相关表 ----------
    c.execute('''
        CREATE TABLE IF NOT EXISTS ai_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            child_id INTEGER NOT NULL,
            started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            ended_at TIMESTAMP,
            FOREIGN KEY(child_id) REFERENCES children(id)
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS ai_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id INTEGER NOT NULL,
            role TEXT NOT NULL,
            content TEXT,
            tool_calls_json TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(session_id) REFERENCES ai_sessions(id)
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS ai_actions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id INTEGER,
            tool TEXT NOT NULL,
            payload_json TEXT,
            result_json TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS verification_questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            checkin_id INTEGER,
            question TEXT,
            answer TEXT,
            judged_correct INTEGER,
            judge_note TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(checkin_id) REFERENCES checkins(id)
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS device_child_map (
            device_id TEXT PRIMARY KEY,
            child_id INTEGER NOT NULL,
            FOREIGN KEY(child_id) REFERENCES children(id)
        )
    ''')

    # key-value 家长设置（AI 行为/会话时长/冷却/每日上限）
    c.execute('''
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    conn.commit()


def _seed_toys(c):
    c.execute('SELECT COUNT(*) FROM toys')
    if c.fetchone()[0] == 0:
        sample_toys = [
            ('动物木质拼图', 1, 29.9, '益智', 'https://img.icons8.com/color/96/puzzle.png', '适合1年级学生的动物主题拼图，锻炼手眼协调能力'),
            ('大颗粒积木套装', 1, 59.9, '积木', 'https://img.icons8.com/color/96/lego.png', '大颗粒设计，安全无毒，培养空间想象力'),
            ('儿童画板', 1, 39.9, '益智', 'https://img.icons8.com/color/96/easel.png', '磁性画板，可反复使用，激发绘画兴趣'),
            ('彩色蜡笔套装', 1, 19.9, '其他', 'https://img.icons8.com/color/96/crayons.png', '36色安全蜡笔，色彩鲜艳'),
            ('三阶魔方', 2, 15.0, '益智', 'https://img.icons8.com/color/96/rubiks-cube.png', '经典三阶魔方，锻炼空间思维和逻辑能力'),
            ('科学实验套装', 2, 89.9, '益智', 'https://img.icons8.com/color/96/experiment.png', '包含20个趣味小实验，培养科学兴趣'),
            ('儿童相机', 2, 129.0, '电动', 'https://img.icons8.com/color/96/camera.png', '儿童专用数码相机，像素清晰，操作简单'),
            ('磁力片积木', 2, 79.9, '积木', 'https://img.icons8.com/color/96/magnet.png', '磁力拼接，自由造型，锻炼创造力'),
            ('遥控赛车', 3, 99.0, '电动', 'https://img.icons8.com/color/96/toy-car.png', '高速遥控赛车，电池供电，速度可调'),
            ('编程机器人', 3, 199.0, '益智', 'https://img.icons8.com/color/96/robot.png', '图形化编程，培养逻辑思维'),
            ('科学望远镜', 3, 149.0, '益智', 'https://img.icons8.com/color/96/telescope.png', '入门级天文望远镜，探索星空奥秘'),
            ('创意积木桶', 3, 69.9, '积木', 'https://img.icons8.com/color/96/blocks.png', '500+零件，无限创意组合'),
            ('电子积木套装', 4, 159.0, '益智', 'https://img.icons8.com/color/96/electronics.png', '学习电路知识，安全易上手'),
            ('四阶魔方', 4, 25.0, '益智', 'https://img.icons8.com/color/96/rubiks-cube.png', '进阶魔方挑战，提升空间思维'),
            ('户外运动套装', 4, 189.0, '户外', 'https://img.icons8.com/color/96/sport.png', '包含羽毛球、跳绳等多种运动器材'),
            ('科学显微镜', 4, 239.0, '益智', 'https://img.icons8.com/color/96/microscope.png', '入门级生物显微镜，探索微观世界'),
            ('无人机入门款', 5, 299.0, '电动', 'https://img.icons8.com/color/96/drone.png', '高清摄像头，一键返航，适合初学者'),
            ('3D打印笔', 5, 149.0, '电动', 'https://img.icons8.com/color/96/3d-printer.png', '低温安全设计，立体创作神器'),
            ('高级编程套件', 5, 259.0, '益智', 'https://img.icons8.com/color/96/coding.png', 'Python编程入门，含详细教程'),
            ('航模套件', 5, 179.0, '户外', 'https://img.icons8.com/color/96/airplane.png', '可飞行航模，锻炼动手能力'),
            ('无人机Pro', 6, 499.0, '电动', 'https://img.icons8.com/color/96/drone.png', '专业级无人机，GPS定位，4K摄像'),
            ('机器人编程套装', 6, 399.0, '益智', 'https://img.icons8.com/color/96/robot-2.png', 'AI人工智能编程，含传感器套件'),
            ('科学实验箱', 6, 329.0, '益智', 'https://img.icons8.com/color/96/chemistry.png', '50+实验，涵盖物理化学多领域'),
            ('户外探险套装', 6, 269.0, '户外', 'https://img.icons8.com/color/96/camping.png', '指南针、望远镜、急救包等探险装备'),
        ]
        c.executemany('''
            INSERT INTO toys (name, grade, price, category, image, description,
                              difficulty, points_cost, unlock_tier, is_limited)
            VALUES (?, ?, ?, ?, ?, ?, '中等', 50, 1, 0)
        ''', sample_toys)


def _seed_enrichment(c):
    # 给现有玩具补 unlock_tier / points_cost（按年级映射，演示阶梯解锁）
    c.execute('SELECT id, grade, points_cost, unlock_tier FROM toys')
    rows = c.fetchall()
    for tid, grade, pc, ut in rows:
        # 仅当仍为默认值时回填
        new_tier = 1 if grade <= 2 else (2 if grade <= 4 else 3)
        base_cost = {1: 30, 2: 60, 3: 120, 4: 200, 5: 320, 6: 450}.get(grade, 50)
        if (pc == 50 and ut == 1) or pc is None:
            c.execute('UPDATE toys SET points_cost=?, unlock_tier=? WHERE id=?',
                      (base_cost, new_tier, tid))

    # 家长
    c.execute('SELECT COUNT(*) FROM parents')
    if c.fetchone()[0] == 0:
        c.execute('INSERT INTO parents (username, password_hash) VALUES (?, ?)',
                  ('admin', generate_password_hash('admin123')))

    # 孩子
    c.execute('SELECT COUNT(*) FROM children')
    if c.fetchone()[0] == 0:
        c.execute("INSERT INTO children (name, grade, avatar) VALUES (?, ?, ?)",
                  ('小明', 3, '🦊'))

    # 习惯模板（按年级分难度）
    c.execute('SELECT COUNT(*) FROM habits')
    if c.fetchone()[0] == 0:
        habits = [
            ('按时完成作业', 1, '简单', 2, 'daily', '📝', 1),
            ('阅读20分钟', 2, '简单', 2, 'daily', '📖', 1),
            ('整理书桌', 3, '简单', 1, 'daily', '🧹', 1),
            ('背10个单词', 4, '中等', 3, 'daily', '🔤', 1),
            ('练琴30分钟', 5, '中等', 3, 'daily', '🎹', 1),
            ('编程练习', 6, '困难', 4, 'daily', '💻', 1),
        ]
        c.executemany('''INSERT INTO habits (title, grade, difficulty, stars, schedule, icon, active, created_by)
                         VALUES (?, ?, ?, ?, ?, ?, 1, ?)''', habits)

    # 徽章
    c.execute('SELECT COUNT(*) FROM badges')
    if c.fetchone()[0] == 0:
        badges = [
            ('first_checkin', '首次打卡', '🌟', '{"type":"checkin_count","min":1}'),
            ('streak_3', '坚持3天', '🔥', '{"type":"streak","min":3}'),
            ('streak_7', '坚持7天', '⚡', '{"type":"streak","min":7}'),
            ('streak_30', '坚持30天', '👑', '{"type":"streak","min":30}'),
            ('stars_100', '累计100星', '💯', '{"type":"total_stars","min":100}'),
            ('stars_500', '累计500星', '💎', '{"type":"total_stars","min":500}'),
            ('first_redeem', '首次兑换', '🎁', '{"type":"redemption_count","min":1}'),
            ('treasure_opened', '开宝箱', '🎪', '{"type":"treasure_opened","min":1}'),
        ]
        c.executemany('INSERT INTO badges (code, title, icon, condition_json) VALUES (?, ?, ?, ?)', badges)

    # 阶梯档位
    c.execute('SELECT COUNT(*) FROM tier_thresholds')
    if c.fetchone()[0] == 0:
        tiers = [
            (1, 0, '入门礼'),
            (2, 200, '探索者'),
            (3, 500, '小达人'),
            (4, 1000, '大师级'),
        ]
        c.executemany('INSERT INTO tier_thresholds (tier, stars_required, title) VALUES (?, ?, ?)', tiers)

    # device_child_map 默认
    c.execute('SELECT COUNT(*) FROM device_child_map')
    if c.fetchone()[0] == 0:
        c.execute('''INSERT INTO device_child_map (device_id, child_id)
                     SELECT 'xiaozhi-cube-default', id FROM children LIMIT 1''')

    # 家长设置默认值
    c.execute('SELECT COUNT(*) FROM settings')
    if c.fetchone()[0] == 0:
        defaults = [
            ('ai_award_enabled', '1'),         # AI 是否可调用 award_stars
            ('session_max_minutes', '15'),     # 单次会话最大时长
            ('session_cooldown_minutes', '30'),# 两次会话间冷却
            ('daily_llm_cap', '100'),          # 每日 LLM 调用上限
        ]
        c.executemany('INSERT INTO settings (key, value) VALUES (?, ?)', defaults)


def init_db():
    conn = sqlite3.connect(DB_PATH)
    try:
        _create_tables(conn)
        c = conn.cursor()
        _seed_toys(c)
        _seed_enrichment(c)
        conn.commit()
    finally:
        conn.close()
    print("数据库初始化完成，已插入示例数据")


if __name__ == '__main__':
    init_db()