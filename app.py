import os
import json
import subprocess
from datetime import datetime
from flask import Flask, render_template, request, jsonify
from werkzeug.utils import secure_filename

app = Flask(__name__)

# ディレクトリの絶対パスを確実に固定
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'item_photos')
JSON_FILE = os.path.join(BASE_DIR, 'goods_master.json')

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

def load_assets():
    if os.path.exists(JSON_FILE):
        try:
            with open(JSON_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except json.JSONDecodeError:
            return []
    return []

def save_assets(data):
    with open(JSON_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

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
            subprocess.run([
                'sips', 
                '-s', 'format', 'jpeg', 
                temp_path, 
                '--out', dest_path
            ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            
            if os.path.exists(temp_path):
                os.remove(temp_path)
                
            return f"/static/item_photos/{saved_name}"
        except Exception as e:
            print(f"【Mac sips変換エラー】: {e}")
            safe_name = f"{asset_id}{ext}"
            os.rename(temp_path, os.path.join(app.config['UPLOAD_FOLDER'], safe_name))
            return f"/static/item_photos/{safe_name}"
    else:
        safe_name = f"{asset_id}{ext}"
        final_path = os.path.join(app.config['UPLOAD_FOLDER'], safe_name)
        if os.path.exists(final_path):
            os.remove(final_path)
        os.rename(temp_path, final_path)
        return f"/static/item_photos/{safe_name}"

# --- ルーティング ---
@app.route('/')
def index():
    return render_template('index.html')

# --- API ---
@app.route('/api/assets', methods=['GET'])
def get_assets():
    assets = load_assets()
    group_filter = request.args.get('group')
    if group_filter and group_filter != 'ALL':
        assets = [asset for asset in assets if asset.get('group', '未分類') == group_filter]
    return jsonify(assets)

@app.route('/api/groups', methods=['GET'])
def get_groups():
    # 登録されているグループ名の一覧を抽出
    assets = load_assets()
    groups = list(set([asset.get('group', '未分類') for asset in assets]))
    return jsonify(sorted(groups))

@app.route('/api/assets', methods=['POST'])
def add_asset():
    assets = load_assets()
    edit_id = request.form.get('edit_asset_id')

    if edit_id:
        target_asset = next((a for a in assets if a['asset_id'] == edit_id), None)
        if not target_asset:
            return jsonify({"success": False, "message": "対象の資産IDが見つかりません"}), 404

        target_asset['group'] = request.form.get('group', '未分類').strip()
        target_asset['member_name'] = request.form.get('member_name').strip()
        target_asset['item_name'] = request.form.get('item_name').strip()
        target_asset['category'] = request.form.get('category')
        target_asset['status'] = request.form.get('status')
        target_asset['location'] = request.form.get('location').strip()

        if 'photo' in request.files:
            new_path = handle_photo_upload(request.files['photo'], edit_id)
            if new_path:
                target_asset['photo_path'] = new_path

        target_asset['meta_data']['updated_at'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        save_assets(assets)
        return jsonify({"success": True, "asset_id": edit_id, "action": "update"}), 200

    else:
        if assets:
            try:
                last_id = assets[-1].get("asset_id", "GDS-0000")
                last_num = int(last_id.split("-")[1])
                asset_id = f"GDS-{last_num + 1:04d}"
            except:
                asset_id = f"GDS-{len(assets) + 1:04d}"
        else:
            asset_id = "GDS-0001"

        new_asset = {
            "asset_id": asset_id,
            "group": request.form.get('group', '未分類').strip(),
            "member_name": request.form.get('member_name').strip(),
            "item_name": request.form.get('item_name').strip(),
            "category": request.form.get('category'),
            "status": request.form.get('status'),
            "location": request.form.get('location').strip(),
            "photo_path": "",
            "meta_data": {
                "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
        }
        
        if 'photo' in request.files:
            photo_path = handle_photo_upload(request.files['photo'], asset_id)
            if photo_path:
                new_asset['photo_path'] = photo_path

        assets.append(new_asset)
        save_assets(assets)
        return jsonify({"success": True, "asset_id": asset_id, "action": "create"}), 201

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)