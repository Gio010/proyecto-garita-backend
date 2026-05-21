from fastapi import FastAPI, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from datetime import datetime
import models
import schemas
from database import engine, get_db

# Importaciones necesarias para el módulo de notificaciones por correo
from fastapi_mail import ConnectionConfig, FastMail, MessageSchema, MessageType

# Crea las tablas en la base de datos al iniciar
models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Sistema de Garita Tecnológica")

# --- CONFIGURACIÓN DE FASTAPI-MAIL ---
conf = ConnectionConfig(
    MAIL_USERNAME="geovaniramirez134@gmail.com",  # <-- Coloca aquí el correo de pruebas que creaste
    MAIL_PASSWORD="fpzu pavl ghhn omkf",            # Tu contraseña de aplicación de 16 letras
    MAIL_FROM="geovaniramirez134@gmail.com",      # <-- Coloca tu correo aquí también
    MAIL_PORT=465,                                  # Puerto SSL estándar de Gmail
    MAIL_SERVER="smtp.gmail.com",
    MAIL_STARTTLS=False,
    MAIL_SSL_TLS=True,                              # Conexión segura directa SSL
    USE_CREDENTIALS=True,
    VALIDATE_CERTS=True
)

# Función auxiliar para armar y enviar el correo en segundo plano
def enviar_correo_notificacion(correo_vecino: str, nombre_visitante: str, fecha_hora: str):
    html = f"""
    <html>
        <body style="font-family: Arial, sans-serif; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; border: 1px solid #ddd; padding: 20px; border-radius: 8px;">
                <h2 style="color: #2c3e50; border-bottom: 2px solid #3498db; padding-bottom: 10px;">Alerta de Ingreso - Garita Residencial</h2>
                <p>Estimado vecino,</p>
                <p>Se le notifica que un visitante ha validado su código de acceso e ingresado a las instalaciones:</p>
                <table style="width: 100%; border-collapse: collapse; margin: 20px 0;">
                    <tr>
                        <td style="padding: 8px; font-weight: bold; background-color: #f9f9f9; width: 30%;">Visitante:</td>
                        <td style="padding: 8px; background-color: #f9f9f9;">{nombre_visitante}</td>
                    </tr>
                    <tr>
                        <td style="padding: 8px; font-weight: bold;">Fecha y Hora:</td>
                        <td style="padding: 8px;">{fecha_hora}</td>
                    </tr>
                </table>
                <p style="background-color: #fff3cd; color: #856404; padding: 12px; border-radius: 4px; font-size: 14px;">
                    <strong>¿No reconoce este ingreso?</strong> Si usted no autorizó esta visita, por favor comuníquese de inmediato con el agente de la seguridad de la garita principal.
                </p>
                <hr style="border: 0; border-top: 1px solid #eee; margin-top: 30px;">
                <p style="font-size: 12px; color: #7f8c8d; text-align: center;">Sistema de Seguridad Automatizado - Garita Tecnológica</p>
            </div>
        </body>
    </html>
    """
    
    message = MessageSchema(
        subject="Alerta de Visita - Sistema de Garita",
        recipients=[correo_vecino],
        body=html,
        subtype=MessageType.html
    )
    
    fm = FastMail(conf)
    import asyncio
    asyncio.run(fm.send_message(message))


@app.get("/")
def inicio():
    return {"mensaje": "Bienvenido al Sistema de Garita Residencial"}

# --- MÓDULO 2: GESTIÓN DE VECINOS ---

@app.post("/vecinos/", response_model=schemas.UsuarioOut)
def crear_vecino(vecino: schemas.VecinoCreate, db: Session = Depends(get_db)):
    # 1. Verificar si el correo ya existe
    db_usuario = db.query(models.Usuario).filter(models.Usuario.correo == vecino.correo).first()
    if db_usuario:
        raise HTTPException(status_code=400, detail="El correo ya está registrado")

    # 2. Generar un código único para el vecino (Ej: VN-XXXX)
    import uuid
    codigo_generado = f"VN-{str(uuid.uuid4())[:4].upper()}"

    # 3. Crear el nuevo usuario (Vecino)
    nuevo_vecino = models.Usuario(
        nombre=vecino.nombre,
        correo=vecino.correo,
        password_hash="password_temporal_123", 
        rol_id=vecino.rol_id,
        codigo_unico=codigo_generado,
        activo=True
    )
    
    db.add(nuevo_vecino)
    db.commit()
    db.refresh(nuevo_vecino)
    return nuevo_vecino

# --- MÓDULO: GESTIÓN DE VIVIENDAS ---

@app.post("/viviendas/", response_model=schemas.ViviendaOut)
def crear_vivienda(vivienda: schemas.ViviendaCreate, db: Session = Depends(get_db)):
    # 1. Verificar si el vecino realmente existe en la base de datos
    vecino = db.query(models.Usuario).filter(models.Usuario.id == vivienda.vecino_id).first()
    if not vecino:
        raise HTTPException(status_code=404, detail="El vecino especificado no existe")

    # 2. Verificar si este vecino ya tiene una vivienda asignada
    vivienda_existente = db.query(models.Vivienda).filter(models.Vivienda.vecino_id == vivienda.vecino_id).first()
    if vivienda_existente:
        raise HTTPException(status_code=400, detail="Este vecino ya tiene una vivienda asignada")

    # 3. Crear el registro de la vivienda
    nueva_vivienda = models.Vivienda(
        direccion=vivienda.direccion,
        vecino_id=vivienda.vecino_id
    )
    
    db.add(nueva_vivienda)
    db.commit()
    db.refresh(nueva_vivienda)
    return nueva_vivienda

# --- MÓDULO 3: REGISTRO DE VISITANTES (CON NOTIFICACIÓN) ---

@app.post("/visitas/normal/", response_model=schemas.VisitaOut)
def registrar_visita_normal(visita: schemas.VisitaCreate, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    # 1. Buscar al vecino por su código único proporcionado en garita
    vecino = db.query(models.Usuario).filter(models.Usuario.codigo_unico == visita.codigo_vecino).first()
    if not vecino:
        raise HTTPException(status_code=404, detail="Código de vecino no válido")

    # 2. Buscar la vivienda asociada a ese vecino
    vivienda = db.query(models.Vivienda).filter(models.Vivienda.vecino_id == vecino.id).first()
    if not vivienda:
        raise HTTPException(status_code=404, detail="El vecino no tiene una vivienda asignada")

    # 3. Crear el registro de la visita
    nueva_visita = models.Visita(
        nombre_visitante=visita.nombre_visitante,
        dpi_licencia=visita.dpi_licencia,
        placa_vehiculo=visita.placa_vehiculo,
        vivienda_id=vivienda.id,
        agente_id=visita.agente_id,
        tipo_ingreso="Normal"
    )
    
    db.add(nueva_visita)
    db.commit()
    db.refresh(nueva_visita)
    
    # 4. ENVIAR NOTIFICACIÓN AUTOMÁTICA EN SEGUNDO PLANO
    # Convertimos la fecha a un formato legible (Día/Mes/Año Hora:Minutos:Segundos)
    fecha_formateada = nueva_visita.fecha_hora_entrada.strftime("%d/%m/%Y %H:%M:%S")
    
    # Agregamos la tarea para que corra detrás de escena, respondiendo rápido al agente
    background_tasks.add_task(
        enviar_correo_notificacion, 
        correo_vecino=vecino.correo, 
        nombre_visitante=nueva_visita.nombre_visitante, 
        fecha_hora=fecha_formateada
    )
    
    return nueva_visita