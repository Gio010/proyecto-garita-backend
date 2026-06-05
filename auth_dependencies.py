from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
import jwt
from sqlalchemy.orm import Session
import models
from database import get_db
from auth_security import SECRET_KEY, ALGORITHM

# Esto le dice a FastAPI dónde obtener el token (el endpoint de login será /auth/login)
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")

def obtener_usuario_actual(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> models.Usuario:
    """Extrae el token de la petición, lo valida y devuelve el objeto Usuario desde la BD."""
    credenciales_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="No se pudieron validar las credenciales de acceso",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        # Decodificar el token usando nuestra llave secreta
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        correo: str = payload.get("sub") # 'sub' es el estándar para el identificador (usaremos el correo)
        if correo is None:
            raise credenciales_exception
    except jwt.PyJWTError:
        raise credenciales_exception

    # Buscar al usuario en la base de datos para asegurarnos de que sigue activo/existe
    usuario = db.query(models.Usuario).filter(models.Usuario.correo == correo).first()
    if usuario is None:
        raise credenciales_exception
    
    if not usuario.activo:
        raise HTTPException(status_code=400, detail="El usuario está inactivo")
        
    return usuario


# --- VERIFICADORES DE ROLES ESPECÍFICOS ---

def verificar_admin(usuario_actual: models.Usuario = Depends(obtener_usuario_actual)):
    """Exige que el usuario tenga rol de Administrador (rol_id = 1)."""
    if usuario_actual.rol_id != 1:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, 
            detail="Acceso denegado: Se requieren permisos de Administrador"
        )
    return usuario_actual

def verificar_agente(usuario_actual: models.Usuario = Depends(obtener_usuario_actual)):
    """Exige que el usuario tenga rol de Agente de Seguridad (rol_id = 2) o Admin."""
    if usuario_actual.rol_id not in [1, 2]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, 
            detail="Acceso denegado: Se requieren permisos de Agente de Seguridad"
        )
    return usuario_actual

def verificar_vecino(usuario_actual: models.Usuario = Depends(obtener_usuario_actual)):
    """Exige que el usuario tenga rol de Vecino (rol_id = 3)."""
    if usuario_actual.rol_id != 3:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, 
            detail="Acceso denegado: Se requiere ser un Vecino registrado"
        )
    return usuario_actual