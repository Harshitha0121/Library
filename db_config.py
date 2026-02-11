import pymysql

def get_connection():
    return pymysql.connect(
        host="localhost",
        user="bookchain_user",
        password="bookchain123",
        database="bookchain_db"
    )