import os
import subprocess
from datetime import datetime
from flask import Flask, render_template, request, jsonify
from werkzeug.utils import secure_filename
from supabase import create_client, Client

app = Flask(__name__)

# 🌟 環境変数からSupabaseの鍵を読み込むわ
SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY")

supabase: Client = None
if SUPABASE_URL and SUPABASE_KEY:
    supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

# ---------------------------------------------------------
# 写真保存ロジック（画像はまだ一旦ローカル保存にしておくわね）
# ---------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'item_photos')
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

def handle_photo_upload(file, asset_id):
    if not file or file.filename == '':
        return None
    filename = secure_filename(file.filename)
    ext = os.path.splitext(filename)[1].lower()
    temp_name = f"temp_{asset_id}{ext}"
    temp_path = os.path.join(app.config['UPLOAD_FOLDER'], temp_name)
    file.save(temp_path)
    
    if ext in ['.heic', '.heif']:
        saved_name = f"{asset_id}.jpg"
        dest_path = os.path.join(app.config['UPLOAD_FOLDER'], saved_name)
        try:
            subprocess.run(['sips', '-s', 'format', 'jpeg', temp_path, '--out', dest_path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if os.path.exists(temp_path): os.remove(temp_path)
            return f"/static/item_photos/{saved_name}"
        except:
            safe_name = f"{asset_id}{ext}"
            os.rename(temp_path, os.path.join(app.config['UPLOAD_FOLDER'], safe_name))
            return f"/static/item_photos/{safe_name}"
    else:
        safe_name = f"{asset_id}{ext}"
        final_path = os.path.join(app.config['UPLOAD_FOLDER'], final_path)
        if os.path.exists(final_path): os.remove(final_path)
        os.rename(temp_path, final_path)
        return f"/static/item_photos/{safe_name}"

# ---------------------------------------------------------
# ルーティング & API
# ---------------------------------------------------------
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/groups', methods=['GET'])
def get_groups():
    if not supabase: return jsonify(["未設定"])
    res = supabase.table("assets").select("group_name").execute()
    groups = list(set([row.get('group_name', '未分類') for row in res.data]))
    return jsonify(sorted(groups))

@app.route('/api/assets', methods=['GET'])
def get_assets():
    if not supabase: return jsonify([])
    group_filter = request.args.get('group')
    
    if group_filter and group_filter != 'ALL':
        res = supabase.table("assets").select("*").eq("group_name", group_filter).execute()
    else:
        res = supabase.table("assets").select("*").execute()
        
    assets = []
    for row in res.data:
        # フロントエンドの変数名(group)に合わせるための変換よ
        row['group'] = row.pop('group_name', '未分類')
        row['meta_data'] = {'created_at': row.get('created_at', ''), 'updated_at': row.get('created_at', '')}
        assets.append(row)
        
    return jsonify(assets)

@app.route('/api/assets', methods=['POST'])
def add_asset():
    if not supabase: return jsonify({"success": False, "message": "DB未接続"}), 500
    edit_id = request.form.get('edit_asset_id')
    
    if not edit_id:
        # 新規ID採番: データベースの中で一番新しいIDを探して+1するわ
        res = supabase.table("assets").select("asset_id").order("created_at", desc=True).limit(1).execute()
        if res.data and res.data[0].get("asset_id"):
            last_id = res.data[0]["asset_id"]
            try:
                last_num = int(last_id.split("-")[1])
                asset_id = f"GDS-{last_num + 1:04d}"
            except:
                asset_id = f"GDS-0001"
        else:
            asset_id = "GDS-0001"
    else:
        asset_id = edit_id
            
    photo_path = ""
    if 'photo' in request.files:
        uploaded_path = handle_photo_upload(request.files['photo'], asset_id)
        if uploaded_path:
            photo_path = uploaded_path

    data = {
        "asset_id": asset_id,
        "group_name": request.form.get('group', '未分類').strip(),
        "member_name": request.form.get('member_name').strip(),
        "item_name": request.form.get('item_name').strip(),
        "category": request.form.get('category'),
        "status": request.form.get('status'),
        "location": request.form.get('location').strip()
    }
    
    if photo_path:
        data["photo_path"] = photo_path

    if edit_id:
        supabase.table("assets").update(data).eq("asset_id", edit_id).execute()
        action = "update"
    else:
        supabase.table("assets").insert(data).execute()
        action = "create"

    return jsonify({"success": True, "asset_id": asset_id, "action": action}), 201

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)