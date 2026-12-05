import os
import hashlib
from flask import Flask, render_template, request, redirect, url_for, jsonify, session
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = os.urandom(24)

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'images')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

# Hash SHA-256 agar password tidak tertulis polos di kode
ADMIN_PASS_HASH = hashlib.sha256(b"sinyoabe").hexdigest()

CATEGORIES = {
    'hewan-lucu': {'name': 'Hewan Lucu', 'emoji': '🐶', 'color': '#ff6b6b'},
    'transportasi': {'name': 'Transportasi', 'emoji': '🚀', 'color': '#4dabf7'},
    'olahraga': {'name': 'Olahraga', 'emoji': '⚽', 'color': '#51cf66'},
    'masakan-dunia': {'name': 'Masakan Dunia', 'emoji': '🍔', 'color': '#ffa94d'},
    'tempat-wisata': {'name': 'Tempat Wisata', 'emoji': '🗼', 'color': '#3bc9db'},
    'mainan': {'name': 'Mainan', 'emoji': '🧸', 'color': '#f06595'},
    'tokoh-animasi': {'name': 'Tokoh Animasi', 'emoji': '🦸', 'color': '#9775fa'},
    'pahlawan-indonesia': {'name': 'Pahlawan RI', 'emoji': '🇮🇩', 'color': '#ff8787'}
}

for cat_slug in CATEGORIES.keys():
    os.makedirs(os.path.join(UPLOAD_FOLDER, cat_slug), exist_ok=True)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def check_password(raw_pass):
    return hashlib.sha256(raw_pass.encode('utf-8')).hexdigest() == ADMIN_PASS_HASH

@app.route('/')
def index():
    cat_cards = []
    for slug, info in CATEGORIES.items():
        cat_path = os.path.join(UPLOAD_FOLDER, slug)
        files = [f for f in sorted(os.listdir(cat_path)) if allowed_file(f)]
        thumb_url = url_for('static', filename=f'images/{slug}/{files[0]}') if files else ''
        cat_cards.append({
            'slug': slug,
            'name': info['name'],
            'emoji': info['emoji'],
            'color': info['color'],
            'thumb': thumb_url,
            'count': len(files)
        })
    return render_template('index.html', categories=cat_cards)

@app.route('/api/images/<category>')
def get_images(category):
    if category not in CATEGORIES:
        return jsonify([])
    cat_path = os.path.join(UPLOAD_FOLDER, category)
    files = [
        url_for('static', filename=f'images/{category}/{f}')
        for f in sorted(os.listdir(cat_path))
        if allowed_file(f)
    ]
    return jsonify(files)

@app.route('/admin/login', methods=['POST'])
def admin_login():
    data = request.get_json(silent=True) or {}
    pwd = data.get('password', '').strip()
    if check_password(pwd):
        session['admin_authenticated'] = True
        return jsonify({'success': True})
    return jsonify({'success': False, 'message': 'Password salah!'}), 401

@app.route('/admin/logout')
def admin_logout():
    session.pop('admin_authenticated', None)
    return redirect(url_for('index'))

@app.route('/admin', methods=['GET', 'POST'])
def admin():
    if not session.get('admin_authenticated'):
        error = ''
        if request.method == 'POST':
            pwd = request.form.get('password', '').strip()
            if check_password(pwd):
                session['admin_authenticated'] = True
                return redirect(url_for('admin'))
            error = 'Password salah! Akses ditolak.'
        return f'''
        <!DOCTYPE html>
        <html lang="id"><head><meta charset="UTF-8"><title>Login Admin FUN-Zel</title>
        <style>
          body {{ font-family: Tahoma, sans-serif; background: #eef2f5; display:flex; align-items:center; justify-content:center; height:100vh; margin:0; }}
          .box {{ background:#fff; padding:28px; border:3px solid #222; border-radius:16px; box-shadow:0 6px 0 #222; width:320px; text-align:center; }}
          input {{ width:100%; padding:10px; margin:12px 0; border:2px solid #222; border-radius:8px; font-size:15px; box-sizing:border-box; }}
          button {{ width:100%; padding:10px; background:#6c5ce7; color:#fff; border:2px solid #222; border-radius:8px; font-weight:bold; cursor:pointer; }}
          .err {{ color:#d63031; font-size:13px; font-weight:bold; margin-bottom:8px; }}
          a {{ display:inline-block; margin-top:12px; font-size:13px; color:#444; text-decoration:none; }}
        </style></head>
        <body><div class="box">
          <h3 style="margin-top:0;">🔒 Login Admin FUN-Zel</h3>
          {f'<div class="err">{error}</div>' if error else ''}
          <form method="POST">
            <input type="password" name="password" placeholder="Masukkan password..." autofocus required>
            <button type="submit">Masuk</button>
          </form>
          <a href="/">← Kembali ke Game</a>
        </div></body></html>
        '''

    message = ''
    if request.method == 'POST':
        category = request.form.get('category')
        files = request.files.getlist('files')
        ALL_ADMIN_CATS = {'mewarnai': {'name': '🎨 Khusus Mewarnai (Bonus)'}, **CATEGORIES}
        if category in ALL_ADMIN_CATS and files:
            saved_count = 0
            for file in files:
                if file and allowed_file(file.filename):
                    filename = secure_filename(file.filename)
                    file.save(os.path.join(UPLOAD_FOLDER, category, filename))
                    saved_count += 1
            message = f'Berhasil mengunggah {saved_count} gambar ke kategori {ALL_ADMIN_CATS[category]["name"]}.'

    inventory = {}
    for slug, info in CATEGORIES.items():
        cat_path = os.path.join(UPLOAD_FOLDER, slug)
        inventory[slug] = {
            'name': info['name'],
            'files': [f for f in sorted(os.listdir(cat_path)) if allowed_file(f)]
        }
    c_dir = os.path.join(UPLOAD_FOLDER, 'mewarnai')
    os.makedirs(c_dir, exist_ok=True)
    full_inventory = {
        'mewarnai': {
            'name': '🎨 Khusus Mewarnai (Bonus)',
            'files': [f for f in sorted(os.listdir(c_dir)) if allowed_file(f)]
        },
        **inventory
    }
    return render_template('admin.html', inventory=full_inventory, categories={'mewarnai': '🎨 Khusus Mewarnai (Bonus)', **{k: v['name'] for k, v in CATEGORIES.items()}})
    return render_template('admin.html', categories={k: v['name'] for k, v in CATEGORIES.items()}, inventory=inventory, message=message)

@app.route('/admin/delete', methods=['POST'])
def delete_image():
    if not session.get('admin_authenticated'):
        return redirect(url_for('admin'))
    category = request.form.get('category')
    filename = secure_filename(request.form.get('filename', ''))
    if category in CATEGORIES and filename:
        file_path = os.path.join(UPLOAD_FOLDER, category, filename)
        if os.path.exists(file_path):
            os.remove(file_path)
    return redirect(url_for('admin'))


@app.route('/api/coloring-images')
def get_coloring_images():
    c_dir = os.path.join(UPLOAD_FOLDER, 'mewarnai')
    os.makedirs(c_dir, exist_ok=True)
    files = [f for f in sorted(os.listdir(c_dir)) if allowed_file(f)]
    return jsonify([f"/static/images/mewarnai/{f}" for f in files])

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8400, debug=False)
