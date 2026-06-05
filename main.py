from fastapi import FastAPI, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from datetime import datetime
from typing import List
from sqlalchemy import desc
import models
import schemas
from database import engine, get_db

# IMPORTACIÓN PARA SOLUCIONAR BLOQUEOS DE CORS EN EL FRONTEND
from fastapi.middleware.cors import CORSMiddleware

# Importaciones para el cifrado y autenticación segura
from auth_security import generar_password_hash, verificar_password, crear_token_acceso
from fastapi.security import OAuth2PasswordRequestForm  # <-- Para login de Swagger
import auth_dependencies  # <-- Para los roles protegidos

# Importaciones necesarias para el módulo de notificaciones por correo
from fastapi_mail import ConnectionConfig, FastMail, MessageSchema, MessageType

# Importaciones para enmascarar credenciales
import os
from dotenv import load_dotenv

load_dotenv()

models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Sistema de Garita Tecnológica")

# --- CONFIGURACIÓN DEL MIDDLEWARE CORS ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- CONFIGURACIÓN DE FASTAPI-MAIL PROTEGIDA ---
conf = ConnectionConfig(
    MAIL_USERNAME=os.getenv("MAIL_USERNAME"),
    MAIL_PASSWORD=os.getenv("MAIL_PASSWORD"),
    MAIL_FROM=os.getenv("MAIL_USERNAME"),
    MAIL_PORT=465,
    MAIL_SERVER="smtp.gmail.com",
    MAIL_STARTTLS=False,
    MAIL_SSL_TLS=True,
    USE_CREDENTIALS=True,
    VALIDATE_CERTS=True
)

async def enviar_correo_notificacion(correo_vecino: str, nombre_visitante: str, fecha_hora: str):
    try:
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
        await fm.send_message(message)
    except Exception as error_mail:
        print(f"⚠️ Error al enviar correo de notificación en segundo plano: {error_mail}")


@app.get("/")
def inicio():
    return {"mensaje": "Bienvenido al Sistema de Garita Residencial"}


# --- NUEVO ENDPOINT: INICIO DE SESIÓN ---
@app.post("/auth/login")
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    usuario = db.query(models.Usuario).filter(models.Usuario.correo == form_data.username).first()
    if not usuario:
        raise HTTPException(status_code=400, detail="Correo o contraseña incorrectos")
    
    if not verificar_password(form_data.password, usuario.password_hash):
        raise HTTPException(status_code=400, detail="Correo o contraseña incorrectos")
    
    token_data = {"sub": usuario.correo}
    token_acceso = crear_token_acceso(data=token_data)
    
    return {
        "access_token": token_acceso, 
        "token_type": "bearer",
        "rol_id": usuario.rol_id,
        "nombre": usuario.nombre
    }


# --- MÓDULO 2: GESTIÓN DE VECINOS ---
@app.post("/vecinos/", response_model=schemas.UsuarioOut)
def crear_vecino(
    vecino: schemas.VecinoCreate, 
    db: Session = Depends(get_db),
    admin_actual: models.Usuario = Depends(auth_dependencies.verificar_admin)
):
    db_usuario = db.query(models.Usuario).filter(models.Usuario.correo == vecino.correo).first()
    if db_usuario:
        raise HTTPException(status_code=400, detail="El correo ya está registrado")

    import uuid
    codigo_generado = f"VN-{str(uuid.uuid4())[:4].upper()}"
    password_encriptada = generar_password_hash(vecino.password)

    nuevo_vecino = models.Usuario(
        nombre=vecino.nombre,
        correo=vecino.correo,
        password_hash=password_encriptada, 
        rol_id=vecino.rol_id,
        codigo_unico=codigo_generado,
        activo=True
    )
    
    db.add(nuevo_vecino)
    db.commit()
    db.refresh(nuevo_vecino)
    return nuevo_vecino


# --- MÓDULO 4: GESTIÓN DE ROLES Y EMPLEADOS ---
@app.post("/roles/", response_model=schemas.RolOut)
def crear_rol(
    rol: schemas.RolCreate, 
    db: Session = Depends(get_db),
    admin_actual: models.Usuario = Depends(auth_dependencies.verificar_admin)
):
    rol_existente = db.query(models.Rol).filter(models.Rol.nombre == rol.nombre).first()
    if rol_existente:
        raise HTTPException(status_code=400, detail="Este rol ya está registrado")
    
    nuevo_rol = models.Rol(nombre=rol.nombre)
    db.add(nuevo_rol)
    db.commit()
    db.refresh(nuevo_rol)
    return nuevo_rol


@app.get("/roles/", response_model=List[schemas.RolOut])
def listar_roles(
    db: Session = Depends(get_db),
    admin_actual: models.Usuario = Depends(auth_dependencies.verificar_admin)
):
    return db.query(models.Rol).all()


@app.post("/empleados/", response_model=schemas.UsuarioOut)
def crear_empleado(
    empleado: schemas.EmpleadoCreate, 
    db: Session = Depends(get_db),
    admin_actual: models.Usuario = Depends(auth_dependencies.verificar_admin)
):
    db_usuario = db.query(models.Usuario).filter(models.Usuario.correo == empleado.correo).first()
    if db_usuario:
        raise HTTPException(status_code=400, detail="El correo ya está registrado")

    rol_existe = db.query(models.Rol).filter(models.Rol.id == empleado.rol_id).first()
    if not rol_existe:
        raise HTTPException(status_code=404, detail="El rol especificado no existe. Regístrelo primero.")

    password_encriptada = generar_password_hash(empleado.password)

    nuevo_empleado = models.Usuario(
        nombre=empleado.nombre,
        correo=empleado.correo,
        password_hash=password_encriptada,
        rol_id=empleado.rol_id,
        codigo_unico=None,
        activo=True
    )
    
    db.add(nuevo_empleado)
    db.commit()
    db.refresh(nuevo_empleado)
    return nuevo_empleado


# --- MÓDULO: GESTIÓN DE VIVIENDAS ---
@app.post("/viviendas/", response_model=schemas.ViviendaOut)
def crear_vivienda(
    vivienda: schemas.ViviendaCreate, 
    db: Session = Depends(get_db),
    admin_actual: models.Usuario = Depends(auth_dependencies.verificar_admin)
):
    vecino = db.query(models.Usuario).filter(models.Usuario.id == vivienda.vecino_id).first()
    if not vecino:
        raise HTTPException(status_code=404, detail="El vecino especificado no existe")

    vivienda_existente = db.query(models.Vivienda).filter(models.Vivienda.vecino_id == vivienda.vecino_id).first()
    if vivienda_existente:
        raise HTTPException(status_code=400, detail="Este vecino ya tiene una vivienda asignada")

    nueva_vivienda = models.Vivienda(
        direccion=vivienda.direccion,
        vecino_id=vivienda.vecino_id
    )
    
    db.add(nueva_vivienda)
    db.commit()
    db.refresh(nueva_vivienda)
    return nueva_vivienda


# --- MÓDULO: INGRESOS PRE-AUTORIZADOS ---
@app.post("/invitaciones/crear/", response_model=schemas.InvitacionOut)
def crear_invitacion_preautorizada(
    invitacion: schemas.InvitacionCreate, 
    db: Session = Depends(get_db),
    vecino_actual: models.Usuario = Depends(auth_dependencies.verificar_vecino)
):
    vecino = db.query(models.Usuario).filter(models.Usuario.id == invitacion.vecino_id).first()
    if not vecino:
        raise HTTPException(status_code=404, detail="El vecino especificado no existe")
    
    import random
    codigo_aleatorio = f"INV-{random.randint(100000, 999999)}"
    
    codigo_existe = db.query(models.Invitacion).filter(models.Invitacion.codigo_invitacion == codigo_aleatorio).first()
    if codigo_existe:
        codigo_aleatorio = f"INV-{random.randint(100000, 999999)}"

    nueva_invitacion = models.Invitacion(
        codigo_invitacion=codigo_aleatorio,
        nombre_visitante=invitacion.nombre_visitante,
        fecha_programada=invitacion.fecha_programada,
        vecino_id=invitacion.vecino_id,
        usada=False
    )
    
    db.add(nueva_invitacion)
    db.commit()
    db.refresh(nueva_invitacion)
    return nueva_invitacion

# --- NUEVO ENDPOINT PARA CONSULTAR INVITACIÓN ---
@app.get("/invitaciones/buscar/{codigo}")
def obtener_datos_invitacion(codigo: str, db: Session = Depends(get_db)):
    invitacion = db.query(models.Invitacion).filter(models.Invitacion.codigo_invitacion == codigo).first()
    if not invitacion:
        raise HTTPException(status_code=404, detail="Código de invitación no encontrado")
    return invitacion


# --- VALIDACIÓN DE GUARDIA ---
@app.post("/visitas/pre-autorizada/validar/", response_model=schemas.VisitaOut)
def validar_ingreso_preautorizado(
    datos: schemas.ValidarInvitacionIn, 
    background_tasks: BackgroundTasks, 
    db: Session = Depends(get_db),
    agente_actual: models.Usuario = Depends(auth_dependencies.verificar_agente)
):
    invitacion = db.query(models.Invitacion).filter(models.Invitacion.codigo_invitacion == datos.codigo_invitacion).first()
    if not invitacion:
        raise HTTPException(status_code=404, detail="Código de invitación no válido o inexistente")
    
    if invitacion.usada:
        raise HTTPException(status_code=400, detail="Este código de invitación ya fue utilizado")
    
    vecino = db.query(models.Usuario).filter(models.Usuario.id == invitacion.vecino_id).first()
    if not vecino:
        raise HTTPException(status_code=404, detail="El vecino que generó la invitación no existe")

    vivienda = db.query(models.Vivienda).filter(models.Vivienda.vecino_id == vecino.id).first()
    if not vivienda:
        raise HTTPException(status_code=404, detail="El vecino que invita no tiene una vivienda asignada actualmente")
    
    nueva_visita = models.Visita(
        nombre_visitante=invitacion.nombre_visitante,
        dpi_licencia=datos.dpi_licencia,
        placa_vehiculo=datos.placa_vehiculo,
        vivienda_id=vivienda.id,
        agente_id=datos.agente_id,         
        tipo_ingreso="Pre-autorizado",
        estado_correo="Pendiente"        
    )
    
    invitacion.usada = True
    db.add(nueva_visita)
    db.commit()
    db.refresh(nueva_visita)
    
    try:
        fecha_formateada = nueva_visita.fecha_hora_entrada.strftime("%d/%m/%Y %H:%M:%S")
    except Exception:
        fecha_formateada = datetime.now().strftime("%d/%m/%Y %H:%M:%S")

    background_tasks.add_task(
        enviar_correo_notificacion, 
        correo_vecino=vecino.correo, 
        nombre_visitante=nueva_visita.nombre_visitante, 
        fecha_hora=fecha_formateada
    )
    
    return nueva_visita


# --- MÓDULO 3: REGISTRO DE VISITANTES NORMALES ---
@app.post("/visitas/normal/", response_model=schemas.VisitaOut)
def registrar_visita_normal(
    visita: schemas.VisitaCreate, 
    background_tasks: BackgroundTasks, 
    db: Session = Depends(get_db),
    agente_actual: models.Usuario = Depends(auth_dependencies.verificar_agente)
):
    vecino = db.query(models.Usuario).filter(models.Usuario.codigo_unico == visita.codigo_vecino).first()
    if not vecino:
        raise HTTPException(status_code=404, detail="Código de vecino no válido")

    vivienda = db.query(models.Vivienda).filter(models.Vivienda.vecino_id == vecino.id).first()
    if not vivienda:
        raise HTTPException(status_code=404, detail="El vecino no tiene una vivienda asignada")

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
    
    fecha_formateada = nueva_visita.fecha_hora_entrada.strftime("%d/%m/%Y %H:%M:%S")
    
    background_tasks.add_task(
        enviar_correo_notificacion, 
        correo_vecino=vecino.correo, 
        nombre_visitante=nueva_visita.nombre_visitante, 
        fecha_hora=fecha_formateada
    )
    
    return nueva_visita


@app.put("/visitas/{visita_id}/salida/", response_model=schemas.VisitaSalidaOut)
def registrar_salida_visitante(
    visita_id: int, 
    db: Session = Depends(get_db),
    agente_actual: models.Usuario = Depends(auth_dependencies.verificar_agente)
):
    visita = db.query(models.Visita).filter(models.Visita.id == visita_id).first()
    if not visita:
        raise HTTPException(status_code=404, detail="El registro de visita no existe")
    
    if visita.fecha_hora_salida is not None:
        raise HTTPException(status_code=400, detail="Esta visita ya tiene registrada una hora de salida")
    
    visita.fecha_hora_salida = datetime.now()
    db.commit()
    db.refresh(visita)
    return visita


# --- MÓDULO 3: REPORTES E HISTORIALES ---
@app.get("/reportes/visitas/todas/", response_model=List[schemas.ReporteVisitaOut])
def obtener_historial_general(
    db: Session = Depends(get_db),
    agente_actual: models.Usuario = Depends(auth_dependencies.verificar_agente)
):
    visitas = db.query(models.Visita).order_by(desc(models.Visita.fecha_hora_entrada)).all()
    return visitas


@app.get("/reportes/vivienda/{vivienda_id}/visitas/", response_model=List[schemas.ReporteVisitaOut])
def obtener_historial_por_vivienda(
    vivienda_id: int, 
    db: Session = Depends(get_db),
    agente_actual: models.Usuario = Depends(auth_dependencies.verificar_agente)
):
    vivienda_existe = db.query(models.Vivienda).filter(models.Vivienda.id == vivienda_id).first()
    if not vivienda_existe:
        raise HTTPException(status_code=404, detail="La vivienda especificada no existe")
    
    visitas = db.query(models.Visita).filter(models.Visita.vivienda_id == vivienda_id).order_by(desc(models.Visita.fecha_hora_entrada)).all()
    return visitas


@app.get("/reportes/visitas/buscar-por-fecha/", response_model=List[schemas.ReporteVisitaOut])
def buscar_visitas_por_fecha(
    fecha_inicio: str, 
    fecha_fin: str, 
    db: Session = Depends(get_db),
    agente_actual: models.Usuario = Depends(auth_dependencies.verificar_agente)
):
    try:
        inicio = datetime.strptime(fecha_inicio, "%Y-%m-%d").replace(hour=0, minute=0, second=0)
        fin = datetime.strptime(fecha_fin, "%Y-%m-%d").replace(hour=23, minute=59, second=59)
    except ValueError:
        raise HTTPException(status_code=400, detail="Formato de fecha no válido. Use el formato: AAAA-MM-DD")
    
    visitas = db.query(models.Visita).filter(
        models.Visita.fecha_hora_entrada >= inicio,
        models.Visita.fecha_hora_entrada <= fin
    ).order_by(desc(models.Visita.fecha_hora_entrada)).all()
    
    return visitas


# --- MÓDULO 6: CONSULTA DE PLACAS VEHICULARES ---
@app.get("/reportes/visitas/buscar-placa/{placa}", response_model=List[schemas.ReporteVisitaOut])
def buscar_visitas_por_placa(
    placa: str, 
    db: Session = Depends(get_db),
    agente_actual: models.Usuario = Depends(auth_dependencies.verificar_agente)
):
    visitas = db.query(models.Visita).filter(models.Visita.placa_vehiculo.ilike(f"%{placa}%")).order_by(desc(models.Visita.fecha_hora_entrada)).all()
    return visitas