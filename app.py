from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import os
import uuid
import datetime

app = Flask(__name__)
CORS(app)

UPLOAD_FOLDER = 'uploads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# In-memory database
media_db = {}
users_db = {}

@app.route('/api/media', methods=['POST'])
def upload_media():
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        user_id = request.form.get('userId', 'anonymous')
        title = request.form.get('title', file.filename)
        
        unique_id = str(uuid.uuid4())[:8]
        ext = file.filename.rsplit('.', 1)[1].lower()
        filename = f"{unique_id}.{ext}"
        file_path = os.path.join(UPLOAD_FOLDER, filename)
        file.save(file_path)
        
        media_type = 'image' if ext in ['png','jpg','jpeg','gif'] else 'video'
        
        media_item = {
            'mediaId': unique_id,
            'userId': user_id,
            'title': title,
            'filename': filename,
            'mediaType': media_type,
            'url': f'http://localhost:5000/uploads/{filename}',
            'likes': 0,
            'views': 0,
            'uploadDate': datetime.datetime.now().isoformat()
        }
        media_db[unique_id] = media_item
        return jsonify({'success': True, 'media': media_item}), 201
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/media', methods=['GET'])
def get_media():
    user_id = request.args.get('userId')
    media_list = list(media_db.values())
    if user_id:
        media_list = [m for m in media_list if m['userId'] == user_id]
    media_list.sort(key=lambda x: x.get('uploadDate', ''), reverse=True)
    return jsonify({'success': True, 'media': media_list}), 200

@app.route('/api/media/<media_id>', methods=['GET'])
def get_single_media(media_id):
    media_item = media_db.get(media_id)
    if not media_item:
        return jsonify({'error': 'Not found'}), 404
    media_item['views'] += 1
    return jsonify({'success': True, 'media': media_item}), 200

@app.route('/api/media/<media_id>', methods=['DELETE'])
def delete_media(media_id):
    user_id = request.args.get('userId')
    media_item = media_db.get(media_id)
    
    if not media_item:
        return jsonify({'error': 'Not found'}), 404
    if media_item['userId'] != user_id:
        return jsonify({'error': 'Unauthorized'}), 403
    
    file_path = os.path.join(UPLOAD_FOLDER, media_item['filename'])
    if os.path.exists(file_path):
        os.remove(file_path)
    del media_db[media_id]
    return jsonify({'success': True}), 200

@app.route('/api/media/<media_id>/like', methods=['POST'])
def like_media(media_id):
    media_item = media_db.get(media_id)
    if not media_item:
        return jsonify({'error': 'Not found'}), 404
    media_item['likes'] += 1
    return jsonify({'success': True, 'likes': media_item['likes']}), 200

@app.route('/api/auth/register', methods=['POST'])
def register():
    data = request.json
    user_id = str(uuid.uuid4())[:8]
    users_db[user_id] = {
        'userId': user_id,
        'username': data.get('username'),
        'email': data.get('email')
    }
    return jsonify({'success': True, 'userId': user_id}), 201

@app.route('/api/auth/login', methods=['POST'])
def login():
    data = request.json
    email = data.get('email')
    for user_id, user in users_db.items():
        if user['email'] == email:
            return jsonify({'success': True, 'userId': user_id, 'username': user['username']}), 200
    return jsonify({'error': 'User not found'}), 401

@app.route('/api/stats', methods=['GET'])
def get_stats():
    return jsonify({
        'success': True,
        'stats': {
            'totalMedia': len(media_db),
            'totalUsers': len(users_db),
            'totalViews': sum(m.get('views', 0) for m in media_db.values()),
            'totalLikes': sum(m.get('likes', 0) for m in media_db.values())
        }
    }), 200

@app.route('/uploads/<filename>')
def serve_upload(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)

@app.route('/api/health', methods=['GET'])
def health():
    return jsonify({'status': 'healthy', 'mediaCount': len(media_db)}), 200

if __name__ == '__main__':
    print("\n" + "="*50)
    print("☁️ CloudShare API Running on http://localhost:5000")
    print("="*50)
    print("POST   /api/media      - Upload media")
    print("GET    /api/media      - Get all media")
    print("GET    /api/media/{id} - Get single media")
    print("DELETE /api/media/{id} - Delete media")
    print("POST   /api/media/{id}/like - Like media")
    print("POST   /api/auth/register - Register")
    print("POST   /api/auth/login    - Login")
    print("GET    /api/stats         - Statistics")
    print("="*50 + "\n")
app.run(debug=True, port=5001)