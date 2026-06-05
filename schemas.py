from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime

# --- ESQUEMAS PARA EL MÓDULO 2: GESTIÓN DE VECINOS ---

class VecinoCreate(BaseModel):
    nombre: str
    correo: EmailStr
    password: str
    rol_id: int = 3 

class UsuarioOut(BaseModel):
    id: int
    nombre: str
    correo: EmailStr
    rol_id: int
    codigo_unico: Optional[str] = None
    activo: bool

    class Config:
        from_attributes = True


# --- ESQUEMAS PARA EL MÓDULO DE GESTIÓN DE ROLES Y AGENTES ---

class RolCreate(BaseModel):
    nombre: str

class RolOut(BaseModel):
    id: int
    nombre: str

    class Config:
        from_attributes = True

class EmpleadoCreate(BaseModel):
    nombre: str
    correo: EmailStr
    password: str
    rol_id: int


# --- ESQUEMAS PARA EL MÓDULO 3: REGISTRO DE VISITANTES ---

class VisitaCreate(BaseModel):
    nombre_visitante: str
    dpi_licencia: str
    placa_vehiculo: Optional[str] = None
    codigo_vecino: str
    agente_id: int

class VisitaOut(BaseModel):
    id: int
    nombre_visitante: str
    dpi_licencia: str
    placa_vehiculo: Optional[str] = None
    vivienda_id: int
    agente_id: int
    tipo_ingreso: str
    fecha_hora_entrada: datetime
    fecha_hora_salida: Optional[datetime] = None

    class Config:
        from_attributes = True


# --- ESQUEMAS PARA EL MÓDULO DE VIVIENDAS ---

class ViviendaCreate(BaseModel):
    direccion: str
    vecino_id: int

class ViviendaOut(BaseModel):
    id: int
    direccion: str
    vecino_id: int

    class Config:
        from_attributes = True


# --- ESQUEMAS PARA EL MÓDULO 3: REPORTES E HISTORIALES ---

class ReporteVisitaOut(BaseModel):
    id: int
    nombre_visitante: str
    dpi_licencia: str
    placa_vehiculo: Optional[str] = None
    vivienda_id: int
    agente_id: int
    tipo_ingreso: str
    fecha_hora_entrada: datetime
    fecha_hora_salida: Optional[datetime] = None

    class Config:
        from_attributes = True

class VisitaSalidaOut(BaseModel):
    id: int
    nombre_visitante: str
    fecha_hora_entrada: datetime
    fecha_hora_salida: datetime

    class Config:
        from_attributes = True


# --- NUEVOS ESQUEMAS: INGRESSOS PRE-AUTORIZADOS (INVITACIONES) ---

class InvitacionCreate(BaseModel):
    nombre_visitante: str
    fecha_programada: str # Formato esperado "AAAA-MM-DD"
    vecino_id: int

class InvitacionOut(BaseModel):
    id: int
    codigo_invitacion: str
    nombre_visitante: str
    fecha_programada: str
    usada: bool

    class Config:
        from_attributes = True

class ValidarInvitacionIn(BaseModel):
    codigo_invitacion: str
    dpi_licencia: str
    placa_vehiculo: Optional[str] = None
    agente_id: int