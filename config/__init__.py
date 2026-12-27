# Pure-Python MySQL driver so setup works on Windows without compiling mysqlclient.
import pymysql

pymysql.install_as_MySQLdb()
