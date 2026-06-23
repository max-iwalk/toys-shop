from flask import Flask, request, jsonify, send_file, send_from_directory
import sqlite3
import os
from io import BytesIO
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

# 引入习惯系统：确保 init_db 已跑（轻量幂等）
import init_db
init_db.init_db()

from blueprints.child import bp as child_bp
from blueprints.parent import bp as parent_bp
from blueprints.internal import bp as internal_bp
from blueprints.ai_stream import bp as ai_stream_bp

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DIST_DIR = os.path.normpath(os.path.join(BASE_DIR, '..', 'frontend', 'dist'))

app = Flask(__name__, static_folder=None)

# 同源部署后不需要 CORS；仅开发模式（Vite :3000）下放开
if os.environ.get('FLASK_DEV'):
    from flask_cors import CORS
    CORS(app, resources=r'/api/*', origins=['http://localhost:3000', 'http://127.0.0.1:3000'])

DB_PATH = os.path.join(BASE_DIR, 'toys.db')

app.register_blueprint(child_bp)
app.register_blueprint(parent_bp)
app.register_blueprint(internal_bp)
app.register_blueprint(ai_stream_bp)

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

@app.route('/api/toys', methods=['GET'])
def get_toys():
    grade = request.args.get('grade')
    category = request.args.get('category')
    keyword = request.args.get('keyword')
    
    query = 'SELECT * FROM toys WHERE 1=1'
    params = []
    
    if grade:
        query += ' AND grade = ?'
        params.append(int(grade))
    if category:
        query += ' AND category = ?'
        params.append(category)
    if keyword:
        query += ' AND name LIKE ?'
        params.append(f'%{keyword}%')
    
    query += ' ORDER BY grade, id'
    
    conn = get_db()
    toys = conn.execute(query, params).fetchall()
    conn.close()
    
    return jsonify([dict(toy) for toy in toys])

@app.route('/api/toys/<int:toy_id>', methods=['GET'])
def get_toy(toy_id):
    conn = get_db()
    toy = conn.execute('SELECT * FROM toys WHERE id = ?', (toy_id,)).fetchone()
    conn.close()
    
    if toy:
        return jsonify(dict(toy))
    return jsonify({'error': '玩具不存在'}), 404

@app.route('/api/categories', methods=['GET'])
def get_categories():
    conn = get_db()
    categories = conn.execute('SELECT DISTINCT category FROM toys WHERE category IS NOT NULL').fetchall()
    conn.close()
    return jsonify([cat['category'] for cat in categories])

@app.route('/api/toys', methods=['POST'])
def create_toy():
    data = request.get_json()
    
    if not data or not data.get('name') or not data.get('grade'):
        return jsonify({'error': '名称和年级为必填项'}), 400
    
    conn = get_db()
    cursor = conn.execute('''
        INSERT INTO toys (name, grade, price, category, image, description,
                          difficulty, points_cost, unlock_tier, is_limited)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (data['name'], data['grade'], data.get('price'),
          data.get('category'), data.get('image'), data.get('description'),
          data.get('difficulty', '中等'), data.get('points_cost', 50),
          data.get('unlock_tier', 1), int(data.get('is_limited', 0))))
    conn.commit()

    toy_id = cursor.lastrowid
    toy = conn.execute('SELECT * FROM toys WHERE id = ?', (toy_id,)).fetchone()
    conn.close()

    return jsonify(dict(toy)), 201

@app.route('/api/toys/<int:toy_id>', methods=['PUT'])
def update_toy(toy_id):
    data = request.get_json()
    
    conn = get_db()
    toy = conn.execute('SELECT * FROM toys WHERE id = ?', (toy_id,)).fetchone()
    if not toy:
        conn.close()
        return jsonify({'error': '玩具不存在'}), 404
    
    conn.execute('''
        UPDATE toys SET name=?, grade=?, price=?, category=?, image=?, description=?,
                        difficulty=?, points_cost=?, unlock_tier=?, is_limited=?
        WHERE id=?
    ''', (data.get('name', toy['name']), data.get('grade', toy['grade']),
          data.get('price', toy['price']), data.get('category', toy['category']),
          data.get('image', toy['image']), data.get('description', toy['description']),
          data.get('difficulty', toy['difficulty']), data.get('points_cost', toy['points_cost']),
          data.get('unlock_tier', toy['unlock_tier']), int(data.get('is_limited', toy['is_limited'])),
          toy_id))
    conn.commit()
    
    updated_toy = conn.execute('SELECT * FROM toys WHERE id = ?', (toy_id,)).fetchone()
    conn.close()
    
    return jsonify(dict(updated_toy))

@app.route('/api/toys/<int:toy_id>', methods=['DELETE'])
def delete_toy(toy_id):
    conn = get_db()
    toy = conn.execute('SELECT * FROM toys WHERE id = ?', (toy_id,)).fetchone()
    if not toy:
        conn.close()
        return jsonify({'error': '玩具不存在'}), 404
    
    conn.execute('DELETE FROM toys WHERE id = ?', (toy_id,))
    conn.commit()
    conn.close()
    
    return jsonify({'message': '删除成功'})

@app.route('/api/template/download', methods=['GET'])
def download_template():
    wb = Workbook()
    ws = wb.active
    ws.title = '玩具导入模板'
    
    headers = ['名称', '年级', '价格', '类型', '图片URL', '描述']
    header_fill = PatternFill(start_color='4472C4', end_color='4472C4', fill_type='solid')
    header_font = Font(color='FFFFFF', bold=True)
    thin_border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )
    
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center')
        cell.border = thin_border
    
    sample_data = [
        ['示例玩具', 1, 29.9, '益智', 'https://example.com/image.png', '这是一个示例玩具描述'],
        ['积木套装', 3, 59.9, '积木', 'https://example.com/lego.png', '适合3年级学生的积木'],
    ]
    
    for row, data in enumerate(sample_data, 2):
        for col, value in enumerate(data, 1):
            cell = ws.cell(row=row, column=col, value=value)
            cell.border = thin_border
    
    ws.column_dimensions['A'].width = 20
    ws.column_dimensions['B'].width = 10
    ws.column_dimensions['C'].width = 10
    ws.column_dimensions['D'].width = 15
    ws.column_dimensions['E'].width = 35
    ws.column_dimensions['F'].width = 40
    
    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    
    return send_file(
        buffer,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        as_attachment=True,
        download_name='玩具导入模板.xlsx'
    )

@app.route('/api/toys/import', methods=['POST'])
def import_toys():
    if 'file' not in request.files:
        return jsonify({'error': '请上传文件'}), 400
    
    file = request.files['file']
    if not file.filename.endswith('.xlsx'):
        return jsonify({'error': '请上传.xlsx格式的Excel文件'}), 400
    
    try:
        wb = load_workbook(file)
        ws = wb.active

        success_count = 0
        error_count = 0
        errors = []
        rows_to_insert = []

        for row_idx, row in enumerate(ws.iter_rows(min_row=2, values_only=True), 2):
            try:
                name, grade, price, category, image, description = row[:6] if len(row) >= 6 else (list(row) + [None] * 6)[:6]

                if not name or not grade:
                    errors.append(f'第{row_idx}行: 名称和年级不能为空')
                    error_count += 1
                    continue

                grade = int(grade)
                price = float(price) if price else None
                rows_to_insert.append((name, grade, price, category, image, description))
            except Exception as e:
                errors.append(f'第{row_idx}行: {str(e)}')
                error_count += 1

        conn = get_db()
        try:
            for r in rows_to_insert:
                conn.execute('''
                    INSERT INTO toys (name, grade, price, category, image, description)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', r)
                success_count += 1
            conn.commit()
        except Exception as e:
            conn.rollback()
            conn.close()
            return jsonify({'error': f'写入数据库失败，已回滚全部导入: {str(e)}'}), 500
        conn.close()

        return jsonify({
            'message': f'导入完成：成功{success_count}条，失败{error_count}条',
            'success_count': success_count,
            'error_count': error_count,
            'errors': errors
        })
    except Exception as e:
        return jsonify({'error': f'文件解析失败: {str(e)}'}), 400

@app.route('/api/stats', methods=['GET'])
def get_stats():
    conn = get_db()
    total = conn.execute('SELECT COUNT(*) as count FROM toys').fetchone()['count']
    grades = conn.execute('SELECT grade, COUNT(*) as count FROM toys GROUP BY grade ORDER BY grade').fetchall()
    categories = conn.execute('SELECT category, COUNT(*) as count FROM toys GROUP BY category').fetchall()
    conn.close()
    
    return jsonify({
        'total': total,
        'by_grade': {str(g['grade']): g['count'] for g in grades},
        'by_category': {c['category']: c['count'] for c in categories}
    })

@app.route('/', defaults={'path': ''})
@app.route('/<path:path>')
def serve_spa(path):
    # /api/* 已被蓝图注册，由 Flask 路由优先匹配；这里兜底 SPA。
    # 但为防 fallback 截获未知 /api 子路径，显式拒绝。
    if path.startswith('api/') or path.startswith('api'):
        return jsonify({'error': 'API not found'}), 404
    dist_file = os.path.join(DIST_DIR, path)
    if path and os.path.isfile(dist_file):
        return send_from_directory(DIST_DIR, path)
    if path and os.path.isfile(os.path.join(DIST_DIR, path, 'index.html')):
        return send_from_directory(DIST_DIR, os.path.join(path, 'index.html'))
    index = os.path.join(DIST_DIR, 'index.html')
    if os.path.isfile(index):
        return send_file(index)
    return jsonify({'error': '前端未构建，请先在 frontend/ 执行 npm run build'}), 503

if __name__ == '__main__':
    port = int(os.environ.get('FLASK_PORT', 5000))
    # 关闭 debug：Werkzeug reloader 在 Pi 上浪费资源，且 /console 暴露安全风险
    app.run(host='0.0.0.0', port=port, debug=False)
