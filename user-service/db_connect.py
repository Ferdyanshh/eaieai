import mysql.connector

def get_db_connection():
    return mysql.connector.connect(
        host='localhost',
        user='root',
        password='',      # isi kalau MySQL kamu pakai password
        database='iae'    # ganti sesuai nama database kamu
    )
