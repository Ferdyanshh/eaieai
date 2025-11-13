from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class User(db.Model):
    """Model data untuk User, termasuk profil konselor."""
    __tablename__ = 'user'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False) # Harusnya di-hash
    role = db.Column(db.String(20), nullable=False, default='student') # 'student' atau 'counselor'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # --- FITUR 1: PROFIL KONSELOR ---
    specialization = db.Column(db.String(150), nullable=True) # Misal: "Stres Akademik, Kecemasan"
    bio = db.Column(db.Text, nullable=True) # Deskripsi singkat konselor

    def to_dict(self):
        """Serialisasi data user ke format dictionary."""
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'role': self.role,
            'created_at': self.created_at.isoformat(),
            # --- FITUR 1 ---
            'specialization': self.specialization,
            'bio': self.bio
        }