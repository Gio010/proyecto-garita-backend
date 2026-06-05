import os
from datetime import datetime, timedelta
import jwt  # <-- NUEVA IMPORTACIÓN
from passlib.context import CryptContext
from dotenv import load_dotenv  # <-- NUEVA IMPORTACIÓN

load_dotenv()

# Configuración para firmar los Tokens JWT
SECRET_KEY = os.getenv("SECRET_KEY", "MI_LLAVE_SECRETA_SUPER_SEGURA_PARA_LA_GARITA_12345")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30  # El token durará 30 minutos

# Configurar passlib para usar el algoritmo bcrypt
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def generar_password_hash(password: str) -> str:
    """Transforma una contraseña plana en un hash seguro e indescifrable."""
    return pwd_context.hash(password)

def verificar_password(password_plana: str, password_hasheada: str) -> bool:
    """Compara una clave ingresada con el hash guardado en la base de datos."""
    return pwd_context.verify(password_plana, password_hasheada)

# --- NUEVA FUNCIÓN PARA GENERAR EL TOKEN ---
def crear_token_acceso(data: dict) -> str:
    """Genera un token JWT firmado con un tiempo de expiración."""
    datos_a_cifrar = data.copy()
    tiempo_expiracion = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    datos_a_cifrar.update({"exp": tiempo_expiracion})
    
    token_jwt = jwt.encode(datos_a_cifrar, SECRET_KEY, algorithm=ALGORITHM)
    return token_jwt