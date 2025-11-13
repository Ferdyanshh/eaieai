from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_restx import Api, Resource, fields
from models import db, User
from config import Config
import os

app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)
CORS(app)

api = Api(app, doc='/api-docs/', version='1.0',
          title='User Service API',
          description='API untuk mengelola User dan Profil Konselor')

users_ns = api.namespace('users', description='Operasi terkait User')

# --- Model untuk Dokumentasi Swagger (diperbarui dengan Fitur 1) ---
user_model = api.model('User', {
    'id': fields.Integer(readonly=True),
    'name': fields.String(required=True),
    'email': fields.String(required=True),
    'role': fields.String(required=True, enum=['student', 'counselor']),
    'created_at': fields.DateTime(readonly=True),
    'specialization': fields.String(description='Spesialisasi konselor'),
    'bio': fields.String(description='Bio singkat konselor')
})

user_input_model = api.model('UserInput', {
    'name': fields.String(required=True),
    'email': fields.String(required=True),
    'password': fields.String(required=True),
    'role': fields.String(required=True, enum=['student', 'counselor'], default='student'),
    'specialization': fields.String(description='(Opsional) Spesialisasi konselor'),
    'bio': fields.String(description='(Opsional) Bio singkat konselor')
})

# === Definisi Endpoint ===

@users_ns.route('/')
class UserList(Resource):
    
    @users_ns.doc('list_users')
    @users_ns.param('role', 'Filter pengguna berdasarkan peran (student/counselor)')
    @users_ns.marshal_list_with(user_model)
    def get(self):
        """Mendapatkan semua user (bisa difilter berdasarkan role)"""
        role_filter = request.args.get('role')
        if role_filter:
            users = User.query.filter_by(role=role_filter).all()
        else:
            users = User.query.all()
        
        return [user.to_dict() for user in users]
    
    @users_ns.doc('create_user')
    @users_ns.expect(user_input_model)
    @users_ns.marshal_with(user_model, code=201)
    def post(self):
        """Membuat user baru"""
        data = request.get_json()
        if User.query.filter_by(email=data['email']).first():
            api.abort(400, f"Email '{data['email']}' sudah terdaftar.")
        
        new_user = User(
            name=data['name'],
            email=data['email'],
            password=data['password'], # TODO: Hash password
            role=data.get('role', 'student'),
            # --- FITUR 1 ---
            specialization=data.get('specialization'),
            bio=data.get('bio')
        )
        db.session.add(new_user)
        db.session.commit()
        return new_user.to_dict(), 201

@users_ns.route('/<int:id>')
@users_ns.response(404, 'User not found')
class UserResource(Resource):
    
    @users_ns.doc('get_user')
    @users_ns.marshal_with(user_model)
    def get(self, id):
        """Mendapatkan detail user berdasarkan ID"""
        user = User.query.get(id)
        if not user:
            api.abort(404, 'User not found')
        return user.to_dict()

    @users_ns.doc('update_user_profile')
    @users_ns.expect(user_input_model) # Gunakan model yang sama untuk update
    @users_ns.marshal_with(user_model)
    def put(self, id):
        """Update data user (termasuk profil)"""
        user = User.query.get(id)
        if not user:
            api.abort(404, 'User not found')
            
        data = request.get_json()
        user.name = data.get('name', user.name)
        user.email = data.get('email', user.email)
        user.role = data.get('role', user.role)
        # --- FITUR 1 ---
        user.specialization = data.get('specialization', user.specialization)
        user.bio = data.get('bio', user.bio)
        
        db.session.commit()
        return user.to_dict()

    @users_ns.doc('delete_user')
    @users_ns.response(204, 'User deleted')
    def delete(self, id):
        """Menghapus user berdasarkan ID"""
        user = User.query.get(id)
        if not user:
            api.abort(404, 'User not found')
        db.session.delete(user)
        db.session.commit()
        return '', 204

@app.route('/health')
def health_check():
    return jsonify({'status': 'healthy', 'service': 'User Service'})

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    port = Config.PORT
    app.run(host='0.0.0.0', port=port, debug=True)


from flask import Flask, jsonify, request
from db_connect import get_db_connection

app = Flask(__name__)

@app.route('/users', methods=['GET'])
def get_users():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM users")
    users = cursor.fetchall()
    cursor.close()
    conn.close()
    return jsonify(users)

@app.route('/users', methods=['POST'])
def add_user():
    data = request.json
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO users (name, email, password) VALUES (%s, %s, %s)",
        (data['name'], data['email'], data['password'])
    )
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({"message": "User berhasil ditambahkan!"}), 201

if __name__ == '__main__':
    app.run(port=5001, debug=True)
