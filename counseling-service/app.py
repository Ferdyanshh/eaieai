from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_restx import Api, Resource, fields
from models import db, Appointment, Availability
from config import Config
import requests
import os
from datetime import datetime, time

app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)
CORS(app)

api = Api(app, doc='/api-docs/', version='1.0',
          title='Counseling Service API',
          description='API untuk Appointment, Ketersediaan, dan Catatan Sesi')

# URL User Service dari Config
USER_SERVICE_URL = Config.USER_SERVICE_URL

# === Namespace untuk Appointments ===
appointments_ns = api.namespace('appointments', description='Operasi terkait Janji Temu')

# --- Model Swagger untuk Appointment (diperbarui dengan Fitur 3) ---
appointment_model = api.model('Appointment', {
    'id': fields.Integer(readonly=True),
    'student_id': fields.Integer(required=True),
    'counselor_id': fields.Integer(required=True),
    'session_time': fields.DateTime(required=True),
    'status': fields.String(readonly=True),
    'counselor_notes': fields.String(readonly=True, description='Catatan dari konselor'),
    'student_feedback': fields.String(readonly=True, description='Feedback dari mahasiswa')
})

appointment_input_model = api.model('AppointmentInput', {
    'student_id': fields.Integer(required=True),
    'counselor_id': fields.Integer(required=True),
    'session_time': fields.String(required=True, description='Format ISO: YYYY-MM-DDTHH:MM:SS')
})

notes_input_model = api.model('NotesInput', {
    'notes': fields.String(required=True, description='Catatan sesi dari konselor')
})

feedback_input_model = api.model('FeedbackInput', {
    'feedback': fields.String(required=True, description='Feedback sesi dari mahasiswa')
})


# === Namespace untuk Availability (FITUR 2) ===
availability_ns = api.namespace('availability', description='Operasi terkait Ketersediaan Konselor')

availability_model = api.model('Availability', {
    'id': fields.Integer(readonly=True),
    'counselor_id': fields.Integer(required=True),
    'day_of_week': fields.Integer(required=True, description='0=Senin, 1=Selasa, ..., 6=Minggu'),
    'start_time': fields.String(required=True, description='Format HH:MM:SS'),
    'end_time': fields.String(required=True, description='Format HH:MM:SS')
})

availability_input_model = api.model('AvailabilityInput', {
    'day_of_week': fields.Integer(required=True, description='0=Senin, 1=Selasa, ..., 6=Minggu'),
    'start_time': fields.String(required=True, description='Format HH:MM'),
    'end_time': fields.String(required=True, description='Format HH:MM')
})

# === Fungsi Helper ===
def check_user_role(user_id, expected_role):
    """Helper untuk memvalidasi user dan perannya via User-Service."""
    try:
        res = requests.get(f"{USER_SERVICE_URL}/users/{user_id}")
        if res.status_code != 200:
            api.abort(404, f"User dengan ID {user_id} tidak ditemukan.")
        
        user_data = res.json()
        if user_data.get('role') != expected_role:
            api.abort(403, f"Akses ditolak. User bukan {expected_role}.")
        return user_data
    except requests.exceptions.ConnectionError:
        api.abort(503, "User Service tidak dapat dihubungi.")

# === Endpoint Availability (FITUR 2) ===

@availability_ns.route('/')
class AvailabilityList(Resource):
    @availability_ns.doc('create_availability')
    @availability_ns.expect(availability_input_model)
    @availability_ns.marshal_with(availability_model, code=201)
    def post(self):
        """(Konselor) Membuat slot ketersediaan baru"""
        # Header X-User-Id dan X-User-Role dikirim oleh API Gateway
        counselor_id = request.headers.get('X-User-Id')
        user_role = request.headers.get('X-User-Role')
        
        if not counselor_id or user_role != 'counselor':
            api.abort(403, "Akses ditolak. Hanya konselor yang bisa menambah ketersediaan.")

        data = request.get_json()
        
        try:
            start_time = time.fromisoformat(data['start_time'])
            end_time = time.fromisoformat(data['end_time'])
        except ValueError:
            api.abort(400, "Format waktu tidak valid. Gunakan HH:MM.")

        new_slot = Availability(
            counselor_id=int(counselor_id),
            day_of_week=data['day_of_week'],
            start_time=start_time,
            end_time=end_time
        )
        db.session.add(new_slot)
        db.session.commit()
        return new_slot.to_dict(), 201

@availability_ns.route('/counselor/<int:counselor_id>')
class CounselorAvailability(Resource):
    @availability_ns.doc('get_counselor_availability')
    @availability_ns.marshal_list_with(availability_model)
    def get(self, counselor_id):
        """Mendapatkan semua slot ketersediaan untuk seorang konselor"""
        slots = Availability.query.filter_by(counselor_id=counselor_id).all()
        return [slot.to_dict() for slot in slots]

@availability_ns.route('/<int:id>')
class AvailabilityResource(Resource):
    @availability_ns.doc('delete_availability')
    @availability_ns.response(204, 'Slot ketersediaan dihapus')
    def delete(self, id):
        """(Konselor) Menghapus slot ketersediaan"""
        user_role = request.headers.get('X-User-Role')
        if user_role != 'counselor':
            api.abort(403, "Akses ditolak. Hanya konselor yang bisa menghapus.")
            
        slot = Availability.query.get(id)
        if not slot:
            api.abort(404, "Slot ketersediaan tidak ditemukan.")
        
        # TODO: Cek apakah counselor_id di slot sama dengan X-User-Id
        
        db.session.delete(slot)
        db.session.commit()
        return '', 204

# === Endpoint Appointment (Diperbarui dengan Fitur 2 & 3) ===

@appointments_ns.route('/')
class AppointmentList(Resource):
    @appointments_ns.doc('list_appointments')
    @appointments_ns.param('student_id', 'Filter berdasarkan ID mahasiswa')
    @appointments_ns.param('counselor_id', 'Filter berdasarkan ID konselor')
    @appointments_ns.param('status', 'Filter berdasarkan status')
    @appointments_ns.marshal_list_with(appointment_model)
    def get(self):
        """Mendapatkan semua janji temu (bisa difilter)"""
        query = Appointment.query
        if request.args.get('student_id'):
            query = query.filter_by(student_id=request.args.get('student_id'))
        if request.args.get('counselor_id'):
            query = query.filter_by(counselor_id=request.args.get('counselor_id'))
        if request.args.get('status'):
            query = query.filter_by(status=request.args.get('status'))
            
        appointments = query.all()
        return [appt.to_dict() for appt in appointments]

    @appointments_ns.doc('create_appointment')
    @appointments_ns.expect(appointment_input_model)
    @appointments_ns.marshal_with(appointment_model, code=201)
    def post(self):
        """(Mahasiswa) Membuat janji temu baru (DENGAN VALIDASI KETERSEDIAAN)"""
        data = request.get_json()
        student_id = data['student_id']
        counselor_id = data['counselor_id']

        # 1. Validasi user-service (Mahasiswa & Konselor)
        check_user_role(student_id, 'student')
        check_user_role(counselor_id, 'counselor')

        try:
            session_time_dt = datetime.fromisoformat(data['session_time'])
        except ValueError:
            api.abort(400, "Format session_time tidak valid. Gunakan ISO (YYYY-MM-DDTHH:MM:SS).")

        # 2. Validasi Ketersediaan (FITUR 2)
        requested_day = session_time_dt.weekday() # 0=Senin, 6=Minggu
        requested_time = session_time_dt.time()
        
        available_slots = Availability.query.filter_by(
            counselor_id=counselor_id,
            day_of_week=requested_day
        ).all()
        
        is_available = False
        for slot in available_slots:
            if slot.start_time <= requested_time <= slot.end_time:
                is_available = True
                break
        
        if not is_available:
            api.abort(400, "Jadwal tidak tersedia. Konselor tidak bekerja pada jam tersebut.")

        # 3. Validasi Konflik Jadwal
        existing_appointment = Appointment.query.filter_by(
            counselor_id=counselor_id,
            session_time=session_time_dt
        ).first()
        
        if existing_appointment:
            api.abort(409, "Konflik jadwal. Slot waktu ini sudah dibooking.")

        # Jika semua lolos
        new_appointment = Appointment(
            student_id=student_id,
            counselor_id=counselor_id,
            session_time=session_time_dt,
            status='scheduled'
        )
        db.session.add(new_appointment)
        db.session.commit()
        return new_appointment.to_dict(), 201

@appointments_ns.route('/<int:id>')
class AppointmentResource(Resource):
    @appointments_ns.doc('get_appointment')
    @appointments_ns.marshal_with(appointment_model)
    def get(self, id):
        """Mendapatkan detail janji temu berdasarkan ID"""
        appointment = Appointment.query.get(id)
        if not appointment:
            api.abort(404, 'Appointment not found')
        return appointment.to_dict()

# === Endpoint Catatan Sesi (FITUR 3) ===

@appointments_ns.route('/<int:id>/notes')
class AppointmentNotes(Resource):
    @appointments_ns.doc('add_counselor_notes')
    @appointments_ns.expect(notes_input_model)
    @appointments_ns.marshal_with(appointment_model)
    def put(self, id):
        """(Konselor) Menambahkan catatan ke sesi"""
        user_role = request.headers.get('X-User-Role')
        if user_role != 'counselor':
            api.abort(403, "Akses ditolak. Hanya konselor yang bisa menambah catatan.")
            
        appointment = Appointment.query.get(id)
        if not appointment:
            api.abort(404, 'Appointment not found')
        
        # TODO: Cek apakah appointment.counselor_id == X-User-Id
        
        data = request.get_json()
        appointment.counselor_notes = data['notes']
        appointment.status = 'completed' # Menambah catatan = Sesi selesai
        db.session.commit()
        return appointment.to_dict()

@appointments_ns.route('/<int:id>/feedback')
class AppointmentFeedback(Resource):
    @appointments_ns.doc('add_student_feedback')
    @appointments_ns.expect(feedback_input_model)
    @appointments_ns.marshal_with(appointment_model)
    def put(self, id):
        """(Mahasiswa) Menambahkan feedback ke sesi"""
        user_id = request.headers.get('X-User-Id')
        appointment = Appointment.query.get(id)
        if not appointment:
            api.abort(404, 'Appointment not found')
        
        if str(appointment.student_id) != user_id:
            api.abort(403, "Akses ditolak. Anda bukan mahasiswa di sesi ini.")
            
        data = request.get_json()
        appointment.student_feedback = data['feedback']
        db.session.commit()
        return appointment.to_dict()

# ... (Health Check) ...
@app.route('/health')
def health_check():
    return jsonify({'status': 'healthy', 'service': 'Counseling Service'})

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    port = Config.PORT
    app.run(host='0.0.0.0', port=port, debug=True)


    from flask import Flask, jsonify, request
from db_connect import get_db_connection

app = Flask(__name__)

@app.route('/sessions', methods=['GET'])
def get_sessions():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM sessions")
    sessions = cursor.fetchall()
    cursor.close()
    conn.close()
    return jsonify(sessions)

@app.route('/sessions', methods=['POST'])
def add_session():
    data = request.json
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO sessions (user_id, counselor, topic, session_date) VALUES (%s, %s, %s, %s)",
        (data['user_id'], data['counselor'], data['topic'], data['session_date'])
    )
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({"message": "Sesi konseling berhasil ditambahkan!"}), 201

if __name__ == '__main__':
    app.run(port=5002, debug=True)
