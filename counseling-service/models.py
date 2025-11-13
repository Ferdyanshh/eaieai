from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class Appointment(db.Model):
    """Model data untuk Appointment, termasuk catatan sesi."""
    __tablename__ = 'appointment'
    
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, nullable=False)
    counselor_id = db.Column(db.Integer, nullable=False)
    session_time = db.Column(db.DateTime, nullable=False)
    status = db.Column(db.String(20), nullable=False, default='scheduled') # 'scheduled', 'completed', 'canceled'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # --- FITUR 3: CATATAN SESI & FEEDBACK ---
    counselor_notes = db.Column(db.Text, nullable=True) # Catatan rahasia konselor
    student_feedback = db.Column(db.Text, nullable=True) # Feedback dari mahasiswa

    def to_dict(self):
        return {
            'id': self.id,
            'student_id': self.student_id,
            'counselor_id': self.counselor_id,
            'session_time': self.session_time.isoformat(),
            'status': self.status,
            'created_at': self.created_at.isoformat(),
            # --- FITUR 3 ---
            'counselor_notes': self.counselor_notes,
            'student_feedback': self.student_feedback
        }

# --- FITUR 2: MODEL KETERSEDIAAN KONSELOR ---
class Availability(db.Model):
    """Model data untuk jadwal ketersediaan konselor."""
    __tablename__ = 'availability'
    
    id = db.Column(db.Integer, primary_key=True)
    counselor_id = db.Column(db.Integer, nullable=False)
    day_of_week = db.Column(db.Integer, nullable=False) # 0=Senin, 1=Selasa, ..., 6=Minggu
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    
    def to_dict(self):
        return {
            'id': self.id,
            'counselor_id': self.counselor_id,
            'day_of_week': self.day_of_week,
            'start_time': self.start_time.isoformat(),
            'end_time': self.end_time.isoformat()
        }