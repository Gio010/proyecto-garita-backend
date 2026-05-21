from sqlalchemy import Column, Integer, String, ForeignKey, Boolean, Text, TIMESTAMP
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database import Base  # Esta es la base que conecta con engine

# Módulo 1: Autenticación y Roles [cite: 122, 161]
class Rol(Base):
    __tablename__ = "roles"
    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(50), unique=True, nullable=False)

# Módulo 1 y 2: Usuarios y Vecinos [cite: 108, 164]
class Usuario(Base):
    __tablename__ = "usuarios"
    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(100), nullable=False)
    correo = Column(String(100), unique=True, nullable=False)
    password_hash = Column(Text, nullable=False)
    rol_id = Column(Integer, ForeignKey("roles.id"))
    codigo_unico = Column(String(20), unique=True) # Generado automáticamente [cite: 109, 166]
    activo = Column(Boolean, default=True)

    rol = relationship("Rol")

# Módulo 2: Viviendas [cite: 110, 165]
class Vivienda(Base):
    __tablename__ = "viviendas"
    id = Column(Integer, primary_key=True, index=True)
    direccion = Column(String(255), nullable=False)
    vecino_id = Column(Integer, ForeignKey("usuarios.id"))

    vecino = relationship("Usuario")

# Módulos 3, 4 y 7: Registro de Visitas e Historial [cite: 168, 175, 185]
class Visita(Base):
    __tablename__ = "visitas"
    id = Column(Integer, primary_key=True, index=True)
    nombre_visitante = Column(String(100), nullable=False) # [cite: 169]
    dpi_licencia = Column(String(50), nullable=False) # [cite: 170]
    placa_vehiculo = Column(String(20)) # [cite: 171]
    vivienda_id = Column(Integer, ForeignKey("viviendas.id"))
    agente_id = Column(Integer, ForeignKey("usuarios.id")) # Agente que registra [cite: 96]
    tipo_ingreso = Column(String(20), nullable=False) # 'Normal' o 'Prerregistro' [cite: 97, 174, 237]
    qr_code = Column(Text) # Para ingresos con QR [cite: 54, 114, 176]
    fecha_hora_entrada = Column(TIMESTAMP, server_default=func.now()) # [cite: 120, 184]
    fecha_hora_salida = Column(TIMESTAMP) # [cite: 120]
    valido_hasta = Column(TIMESTAMP) # Vigencia del QR [cite: 235]
    estado_correo = Column(String(20)) # Estado de notificación [cite: 180]

    vivienda = relationship("Vivienda")
    # Se especifica foreign_keys para evitar ambigüedad con otros campos de usuario
    agente = relationship("Usuario", foreign_keys=[agente_id])