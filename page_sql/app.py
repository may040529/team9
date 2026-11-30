import os
import sqlite3
from flask import Flask, render_template, request, g, redirect, url_for

app = Flask(__name__)

# アプリのフォルダ
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# データベースの保存場所
DBFILE = os.path.join(BASE_DIR, 'photos.sqlite')

# 写真の保存場所
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads')
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# 写真保存用フォルダを作成
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

def init_db():
    with app.app_context():
        db = connect_db()
        with app.open_resource('schema.sql', mode='r') as f:
            db.cursor().executescript(f.read())
        db.commit()
        db.close()

# データベースに接続する関数
def connect_db():
    # SQLiteデータベースに接続
    conn = sqlite3.connect(DBFILE)
    return conn

# before_requestフックでリクエストごとに接続を確立
@app.before_request
def before_request():
    # データベース接続を作成し、gオブジェクトに保存
    g.db = connect_db()

# teardown_requestフックでリクエスト終了時に接続を切断
@app.teardown_request
def teardown_request(exception):
    # 接続がある場合は切断
    db = getattr(g, 'db', None)
    if db is not None:
        db.close()

# 写真管理用データベースを初期化
with app.app_context():
    init_db()

@app.route('/', methods=['GET'])
def index():
    return render_template('index.html')


# Create：川﨑担当
@app.route('/create', methods=['GET', 'POST'])
def create():
    if request.method == 'POST':

        file = request.files['image']
        taken_date = request.form['taken_date']
        location = request.form['location']
        description = request.form['description']
        
        if file.filename == '':
            return "画像を選択してください"
        
        if not file.filename.lower().endswith(('.jpg', '.jpeg', '.png')):
            return "JPEG・JPG・PNG形式の画像を選択してください"
        
        filename = file.filename
        file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
        
        cur = g.db.cursor()
        cur.execute('''
            INSERT INTO photos (filename, taken_date, location, description)
            VALUES (?, ?, ?, ?)
        ''', (filename, taken_date, location, description))

        g.db.commit()

        return "写真を登録しました"

    return render_template('create.html')



# Read：写真の詳細表示
@app.route('/read', methods=['GET'])
def read():
    # URLから写真IDを取得
    photo_id = request.args.get('id', type=int)

    # IDが指定されていない場合
    if photo_id is None:
        return render_template('read.html', photo=None, message=None)

    # 不正なIDの場合
    if photo_id < 1:
        return render_template(
            'read.html',
            photo=None,
            message='正しい写真IDを入力してください'
        )

    # データベースから写真を検索
    cur = g.db.cursor()
    cur.execute(
        'SELECT id, filename, taken_date, location, description '
        'FROM photos WHERE id = ? AND deleted = 0',
        (photo_id,)
    )
    photo = cur.fetchone()

    # 写真が見つからない場合
    if photo is None:
        return render_template(
            'read.html',
            photo=None,
            message='指定された写真は見つかりませんでした'
        )

    # 写真の詳細情報を表示
    return render_template('read.html', photo=photo, message=None)


# Update：川﨑担当
@app.route('/update', methods=['GET', 'POST'])
def update():
    message = ""
    photo = None

    if request.method == 'POST':

        id = request.form['id']

        if 'taken_date' in request.form:

            taken_date = request.form['taken_date']
            location = request.form['location']
            description = request.form['description']

            cur = g.db.cursor()
            cur.execute('''
                UPDATE photos
                SET taken_date=?, location=?, description=?
                WHERE id=? AND deleted=0
            ''', (taken_date, location, description, id))

            g.db.commit()

            if cur.rowcount > 0:
                message = "写真情報を更新しました"
            else:
                message = "写真が見つかりません"

        else:

            cur = g.db.cursor()
            cur.execute('''
                SELECT id, taken_date, location, description
                FROM photos
                WHERE id=? AND deleted=0
            ''', (id,))

            photo = cur.fetchone()

            if photo is None:
                message = "写真が見つかりません"

    return render_template('update.html',message=message,photo=photo)



# Delete：写真の論理削除
@app.route('/delete', methods=['POST'])
def delete():
    # 削除対象の写真IDを取得
    photo_id = request.form.get('id', type=int)

    # 不正なIDの場合
    if photo_id is None or not (1 <= photo_id <= 9223372036854775807):
        return render_template(
            'delete.html',
            message='正しい写真IDを指定してください'
        ), 400

    # 写真を論理削除する
    cur = g.db.cursor()

    cur.execute(
        'UPDATE photos SET deleted = 1 '
        'WHERE id = ? AND deleted = 0',
        (photo_id,)
    )

    # 写真が存在しない、または削除済みの場合
    if cur.rowcount == 0:
        return render_template(
            'delete.html',
            message='指定された写真は存在しないか、すでに削除されています'
        ), 404

    # データベースに変更を保存
    g.db.commit()

    # 写真一覧画面に戻る
    return redirect(url_for('list_photos'))




# List：写真一覧の表示
@app.route('/list', methods=['GET'])
def list_photos():
    # データベースから写真情報を取得
    cur = g.db.cursor()

    cur.execute(
        'SELECT id, filename, taken_date, location, description '
        'FROM photos WHERE deleted = 0 ORDER BY id DESC'
    )

    # 検索結果をすべて取得
    photos = cur.fetchall()

    # 写真一覧をHTMLに渡す
    return render_template('list.html', photos=photos)


if __name__ == '__main__':
    app.run(host='127.0.0.1', port=3000, debug=True)
