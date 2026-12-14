import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'synaptopulse-secret-key'
    
    # MySQL Database Config
    MYSQL_HOST = os.environ.get('MYSQL_HOST') or 'localhost'
    MYSQL_USER = os.environ.get('MYSQL_USER') or 'root'
    MYSQL_PASSWORD = os.environ.get('MYSQL_PASSWORD') or ''
    MYSQL_DB = os.environ.get('MYSQL_DB') or 'synaptopulse_db'
    MYSQL_PORT = int(os.environ.get('MYSQL_PORT') or 3306)
    
    # SQLite Fallback Path (if MySQL server is not connected)
    SQLITE_DB = os.path.join(os.path.dirname(__file__), 'synaptopulse.db')
    
    # Upload folder for materials
    UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'static', 'uploads')
