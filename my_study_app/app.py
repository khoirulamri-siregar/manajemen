import os
import sqlite3
from flask import Flask, render_template, request, redirect, url_for, flash, send_from_directory
from datetime import datetime
from werkzeug.utils import secure_filename
import requests

# ==========================================================
# GANTI DENGAN KUNCI DAN ID TELEGRAM ANDA
# ==========================================================
TELEGRAM_BOT_TOKEN = '8388866046:AAEnzLLwC3JUlneBXCakAQM-43cbEa0MSRU' 
TELEGRAM_CHAT_ID = '7767259426' 
# ==========================================================

# --- Konfigurasi Flask dan Database ---
app = Flask(__name__)
# SECRET_KEY penting untuk flash messages
app.config['SECRET_KEY'] = os.environ.get('FLASK_SECRET_KEY', 'default_secret_key_for_study_manager')
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['DATABASE'] = 'data.db'

# Pastikan folder uploads ada
if not os.path.exists(app.config['UPLOAD_FOLDER']):
    os.makedirs(app.config['UPLOAD_FOLDER'])

# Fungsi pembantu untuk koneksi database
def get_db():
    conn = sqlite3.connect(app.config['DATABASE'])
    conn.row_factory = sqlite3.Row
    return conn

# Fungsi inisialisasi database (membuat tabel)
def init_db():
    conn = get_db()
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS schedule (
            id INTEGER PRIMARY KEY,
            day TEXT NOT NULL,
            time TEXT NOT NULL,
            subject TEXT NOT NULL,
            note TEXT
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY,
            title TEXT NOT NULL,
            description TEXT,
            due_date TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending'
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS notes (
            id INTEGER PRIMARY KEY,
            title TEXT NOT NULL,
            content TEXT,
            file_path TEXT,
            date_created TEXT NOT NULL
        )
    ''')
    conn.commit()
    conn.close()

# Inisialisasi Database
with app.app_context():
    init_db()

# --- Fungsi Utility ---
def get_xp_progress():
    conn = get_db()
    completed_tasks = conn.execute("SELECT COUNT(*) FROM tasks WHERE status = 'completed'").fetchone()[0]
    conn.close()
    
    # 10 XP per tugas selesai
    total_xp = completed_tasks * 10
    xp_per_level = 100
    
    current_level = total_xp // xp_per_level + 1
    current_xp_progress = total_xp % xp_per_level
    current_xp_percent = (current_xp_progress / xp_per_level) * 100
    
    return current_level, current_xp_percent

# --- ROUTING UTAMA ---
@app.route('/')
def index():
    conn = get_db()
    
    schedules = conn.execute('SELECT * FROM schedule ORDER BY day, time').fetchall()
    tasks = conn.execute('SELECT * FROM tasks ORDER BY due_date').fetchall()
    notes = conn.execute('SELECT * FROM notes ORDER BY date_created DESC').fetchall()
    
    conn.close()
    
    current_level, current_xp_percent = get_xp_progress()
    today = datetime.now().strftime('%Y-%m-%d')
    
    return render_template('index.html',
                           schedules=schedules,
                           tasks=tasks,
                           notes=notes,
                           current_level=current_level,
                           current_xp_percent=current_xp_percent,
                           today=today)

# --- CRUD Endpoints Schedule ---
@app.route('/schedule/add', methods=['POST'])
def add_schedule():
    day = request.form['day']
    time = request.form['time']
    subject = request.form['subject']
    note = request.form.get('note', '')
    
    conn = get_db()
    conn.execute('INSERT INTO schedule (day, time, subject, note) VALUES (?, ?, ?, ?)',
                 (day, time, subject, note))
    conn.commit()
    conn.close()
    flash('✅ Jadwal ditambahkan!', 'success')
    return redirect(url_for('index', page='schedule'))

# --- CRUD Endpoints Tasks ---
@app.route('/tasks/add', methods=['POST'])
def add_task():
    title = request.form['title']
    description = request.form.get('description', '')
    due_date = request.form['due_date']
    
    conn = get_db()
    conn.execute('INSERT INTO tasks (title, description, due_date) VALUES (?, ?, ?)',
                 (title, description, due_date))
    conn.commit()
    conn.close()
    flash('✅ Tugas baru ditambahkan!', 'success')
    return redirect(url_for('index', page='tasks'))

@app.route('/tasks/<int:task_id>/toggle', methods=['POST'])
def toggle_task(task_id):
    conn = get_db()
    task = conn.execute('SELECT status FROM tasks WHERE id = ?', (task_id,)).fetchone()
    
    new_status = 'completed' if task['status'] == 'pending' else 'pending'
    
    conn.execute('UPDATE tasks SET status = ? WHERE id = ?', (new_status, task_id))
    conn.commit()
    conn.close()
    
    if new_status == 'completed':
        flash('🎉 Tugas Selesai! XP Bertambah!', 'success')
    else:
        flash('⚠️ Status Tugas Diubah kembali menjadi Pending.', 'warning')
        
    return redirect(url_for('index', page='tasks'))

# --- CRUD Endpoints Notes (dengan File Upload) ---
@app.route('/notes/add', methods=['POST'])
def add_note():
    title = request.form['title']
    content = request.form.get('content', '')
    date_created = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    file_path = None
    
    # Logic File Upload
    if 'file' in request.files:
        uploaded_file = request.files['file']
        if uploaded_file.filename != '':
            filename = secure_filename(uploaded_file.filename)
            file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            uploaded_file.save(file_path)
            
    conn = get_db()
    conn.execute('INSERT INTO notes (title, content, file_path, date_created) VALUES (?, ?, ?, ?)',
                 (title, content, file_path, date_created))
    conn.commit()
    conn.close()
    flash('✅ Catatan berhasil disimpan!', 'success')
    return redirect(url_for('index', page='notes'))

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    # Endpoint untuk melayani file yang diupload
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

# --- Fitur Sync Telegram ---
@app.route('/sync/telegram', methods=['POST'])
def sync_telegram():
    note_id = request.form['note_id']
    
    conn = get_db()
    note = conn.execute('SELECT * FROM notes WHERE id = ?', (note_id,)).fetchone()
    conn.close()
    
    if not note:
        flash('Error: Catatan tidak ditemukan!', 'danger')
        return redirect(url_for('index', page='notes'))
    
    # Siapkan pesan
    message_text = f"📝 **SMART STUDY MANAGER NOTE**\n\n*Judul:* {note['title']}\n*Isi Catatan:*\n{note['content']}"
    
    # Kirim pesan utama
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        'chat_id': TELEGRAM_CHAT_ID,
        'text': message_text,
        'parse_mode': 'Markdown'
    }
    
    response = requests.post(url, data=payload)
    
    if response.status_code == 200:
        message = f'💬 Catatan "{note["title"]}" berhasil dikirim ke Telegram!'
        flash(message, 'success')
        
        # Kirim notifikasi file jika ada
        if note['file_path']:
             # Buat URL file yang dapat diakses publik dari server Flask
            file_url = request.url_root + url_for('uploaded_file', filename=note['file_path'].split(os.path.sep)[-1])
            file_message = f"📎 **File Terlampir**\nDownload di: {file_url}"
            requests.post(url, data={'chat_id': TELEGRAM_CHAT_ID, 'text': file_message})
            
    else:
        # Tampilkan error dari Telegram jika ada
        flash(f'❌ Sinkronisasi Telegram Gagal: {response.json().get("description", "Error tidak dikenal")}', 'danger')
        
    return redirect(url_for('index', page='notes'))


if __name__ == '__main__':
    # Jalankan aplikasi Flask
    app.run(debug=True)