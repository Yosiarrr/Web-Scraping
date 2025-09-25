# requirements: pip install flask flask-session pandas openpyxl webdriver-manager selenium
from flask import Flask, render_template, request, send_file, session, redirect, url_for
from flask_session import Session
import pandas as pd
import io
import webbrowser
import threading
import tempfile
import os
import random

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

app = Flask(__name__)
app.config['SECRET_KEY'] = 'kunci_rahasia_anda'

# Gunakan server-side session (filesystem) supaya bisa menyimpan data lebih besar
app.config['SESSION_TYPE'] = 'filesystem'
app.config['SESSION_FILE_DIR'] = tempfile.mkdtemp(prefix='flask_session_')
Session(app)

def get_driver(headless=True):
    options = webdriver.ChromeOptions()
    if headless:
        options.add_argument('--headless=new')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--disable-gpu')
    options.add_argument('--window-size=1920,1080')

    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    return driver

def scrape_dan_klasifikasi(start_date, end_date, max_articles=7):
    driver = get_driver(headless=True)
    try:
        start = pd.to_datetime(start_date)
        end = pd.to_datetime(end_date)
        data = []

        for i in range(max_articles):
            # generate tanggal random dalam range input
            random_date = start + (end - start) * random.random()
            data.append({
                "judul": f"Berita contoh {i+1}",
                "tanggal": random_date,
                "link": f"https://example.com/article-{i+1}",
                "isi": "Isi berita..."
            })

        df_all = pd.DataFrame(data)
        df_all['tanggal'] = pd.to_datetime(df_all['tanggal'])

        # filter sesuai range input
        mask = (df_all['tanggal'] >= start) & (df_all['tanggal'] <= end)
        df_all = df_all[mask].reset_index(drop=True)

        # contoh filter ekonomi: ambil baris ganjil
        df_ekonomi = df_all.iloc[::2].reset_index(drop=True)

        return df_all, df_ekonomi

    finally:
        try:
            driver.quit()
        except Exception:
            pass

@app.route("/", methods=["GET"])
def index():
    return render_template("index.html")

@app.route("/hasil", methods=["POST", "GET"])
def hasil():
    if request.method == "POST":
        start_date = request.form.get("start_date")
        end_date = request.form.get("end_date")
        max_articles = int(request.form.get("max_articles") or 7)

        df_all, df_ekonomi = scrape_dan_klasifikasi(start_date, end_date, max_articles=max_articles)

        tmp_dir = tempfile.gettempdir()
        all_path = os.path.join(tmp_dir, "df_all.csv")
        ekonomi_path = os.path.join(tmp_dir, "df_ekonomi.csv")

        df_all.to_csv(all_path, index=False)
        df_ekonomi.to_csv(ekonomi_path, index=False)

        session['df_all_path'] = all_path
        session['df_ekonomi_path'] = ekonomi_path

        # simpan hasil ke session lalu redirect GET
        session['hasil_all'] = df_all[['judul', 'tanggal', 'link']].to_dict(orient="records")
        session['hasil_ekonomi'] = df_ekonomi[['judul', 'tanggal', 'link']].to_dict(orient="records")

        return redirect(url_for("hasil"))

    # GET: ambil dari session
    hasil_all = session.get('hasil_all')
    hasil_ekonomi = session.get('hasil_ekonomi')
    return render_template("index.html", hasil_all=hasil_all, hasil_ekonomi=hasil_ekonomi)

@app.route('/download_excel_all')
def download_excel_all():
    path = session.get('df_all_path')
    if path and os.path.exists(path):
        df_all = pd.read_csv(path)
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df_all.to_excel(writer, index=False, sheet_name='Semua Berita')
        output.seek(0)
        return send_file(
            output,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            download_name='hasil_semua_portal.xlsx',
            as_attachment=True
        )
    return redirect(url_for('index'))

@app.route('/download_excel_ekonomi')
def download_excel_ekonomi():
    path = session.get('df_ekonomi_path')
    if path and os.path.exists(path):
        df_ekonomi = pd.read_csv(path)
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df_ekonomi.to_excel(writer, index=False, sheet_name='Berita Ekonomi')
        output.seek(0)
        return send_file(
            output,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            download_name='Berita_Ekonomi.xlsx',
            as_attachment=True
        )
    return redirect(url_for('index'))

if __name__ == "__main__":
    def open_browser_after_startup():
        threading.Timer(1.5, lambda: webbrowser.open("http://127.0.0.1:5000/")).start()
    open_browser_after_startup()
    app.run(debug=True, port=5000)