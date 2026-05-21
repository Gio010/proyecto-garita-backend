from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime

# --- ESQUEMAS PARA EL MÓDULO 2: GESTIÓN DE VECINOS ---

# Esquema para recibir los datos al crear un vecino
class VecinoCreate(BaseModel):
    nombre: str
    correo: EmailStr
    # El rol_id normalmente es 3 para vecinos
    rol_id: int = 3 

# Esquema para la respuesta que devuelve la API al crear un vecino
class UsuarioOut(BaseModel):
    id: int
    nombre: str
    correo: EmailStr
    rol_id: int
    codigo_unico: Optional[str] = None
    activo: bool

    class Config:
        from_attributes = True


# --- ESQUEMAS PARA EL MÓDULO 3: REGISTRO DE VISITANTES ---

# Esquema para capturar los datos de una visita en garita [cite: 41, 42, 43]
class VisitaCreate(BaseModel):
    nombre_visitante: str
    dpi_licencia: str
    placa_vehiculo: Optional[str] = None
    codigo_vecino: str  # El código único (ej: VN-D75B) que proporciona el visitante [cite: 72]
    agente_id: int      # ID del agente de seguridad que realiza el registro [cite: 96]

# Esquema para mostrar la información de la visita registrada [cite: 120, 174]
class VisitaOut(BaseModel):
    id: int
    nombre_visitante: str
    fecha_hora_entrada: datetime
    tipo_ingreso: str

    class Config:
        from_attributes = True

# --- ESQUEMAS PARA EL MÓDULO DE VIVIENDAS ---

# Esquema para recibir los datos al crear una vivienda
class ViviendaCreate(BaseModel):
    direccion: str
    vecino_id: int  # El ID numérico del vecino (por ejemplo: 1 o 2)

# Esquema para la respuesta que devuelve la API
class ViviendaOut(BaseModel):
    id: int
    direccion: str
    vecino_id: int

    class Config:
        from_attributes = True