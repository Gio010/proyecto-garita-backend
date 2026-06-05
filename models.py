from sqlalchemy import Column, Integer, String, ForeignKey, Boolean, Text, TIMESTAMP, DateTime
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime
from database import Base  # Esta es la base que conecta con engine

# Módulo 1: Autenticación y Roles
class Rol(Base):
    __tablename__ = "roles"
    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(50), unique=True, nullable=False)

# Módulo 1 y 2: Usuarios y Vecinos
class Usuario(Base):
    __tablename__ = "usuarios"
    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(100), nullable=False)
    correo = Column(String(100), unique=True, nullable=False)
    password_hash = Column(Text, nullable=False)
    rol_id = Column(Integer, ForeignKey("roles.id"))
    codigo_unico = Column(String(20), unique=True) # Generado automáticamente
    activo = Column(Boolean, default=True)

    rol = relationship("Rol")

# Módulo 2: Viviendas
class Vivienda(Base):
    __tablename__ = "viviendas"
    id = Column(Integer, primary_key=True, index=True)
    direccion = Column(String(255), nullable=False)
    vecino_id = Column(Integer, ForeignKey("usuarios.id"))

    vecino = relationship("Usuario")

# Módulos 3, 4 y 7: Registro de Visitas e Historial
class Visita(Base):
    __tablename__ = "visitas"
    id = Column(Integer, primary_key=True, index=True)
    nombre_visitante = Column(String(100), nullable=False)
    dpi_licencia = Column(String(50), nullable=False)
    placa_vehiculo = Column(String(20))
    vivienda_id = Column(Integer, ForeignKey("viviendas.id"))
    agente_id = Column(Integer, ForeignKey("usuarios.id")) # Agente que registra (Único y correcto)
    tipo_ingreso = Column(String(20), nullable=False) # 'Normal' o 'Pre-autorizado'
    qr_code = Column(Text) # Para ingresos con QR
    fecha_hora_entrada = Column(TIMESTAMP, server_default=func.now())
    fecha_hora_salida = Column(TIMESTAMP)
    valido_hasta = Column(TIMESTAMP) # Vigencia del QR
    estado_correo = Column(String(20)) # Estado de notificación

    vivienda = relationship("Vivienda")
    agente = relationship("Usuario", foreign_keys=[agente_id])

# NUEVO - MÓDULO DE INGRESOS PRE-AUTORIZADOS
class Invitacion(Base):
    __tablename__ = "invitaciones"
    id = Column(Integer, primary_key=True, index=True)
    codigo_invitacion = Column(String(15), unique=True, index=True) # Ej: INV-482910
    nombre_visitante = Column(String(100), nullable=False)
    fecha_programada = Column(String(10), nullable=False) # Formato: AAAA-MM-DD
    vecino_id = Column(Integer, ForeignKey("usuarios.id"))
    usada = Column(Boolean, default=False)
    fecha_creacion = Column(DateTime, default=datetime.utcnow)

    vecino = relationship("Usuario")