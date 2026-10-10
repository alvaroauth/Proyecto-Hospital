from src.core.modelos.usuario_related.usuarios import Usuario
from src.core.modelos.usuario_related.roles import Rol
from src.core.modelos.servicios_related import pedido, solicitudes, entregas
from src.core.database import db
from werkzeug.security import generate_password_hash
from sqlalchemy import DateTime, exists, select
from datetime import datetime

class usuario_servicio:
    
    def obtener_usuarios_paginados(self, page: int, sort_by: str, order: str):
        query = db.session.query(Usuario)
        try:
         #paginacion de 25 como pedia el enunciado, un quilombo
         per_page = 25
         total = query.count()
         items = query.offset((page - 1) * per_page).limit(per_page).all()
         class Paginador:
             def __init__(self, items, page, total, per_page):
                self.items = items
                self.page = page
                self.total = total
                self.pages = (total + per_page - 1) // per_page
                self.has_prev = page > 1
                self.has_next = page < self.pages
                self.prev_num = page - 1
                self.next_num = page + 1
                
         def iter_pages(self):
             return range(1, self.pages + 1)
         return Paginador(items, page, total, per_page)
        except Exception as e:
            raise Exception(f"Error al obtener los usuarios: {str(e)}")

    def existe_mail(self, correo_electronico:str):
        query = db.session.query(Usuario)
        return query.filter_by(correo_electronico=correo_electronico).first() is not None

    def crear_usuario(self, usuario:Usuario):
        try:
             password_hash = generate_password_hash(usuario['contrasenia'])
        
             nuevo_usuario = Usuario(
                correo_electronico=usuario['correo_electronico'],
                dni=usuario['dni'],
                nombre=usuario['nombre'],
                apellido=usuario['apellido'],
                contrasenia=password_hash,
                activo=usuario['activo'],
                rol_id=usuario['role_id'],
                # Si viene vacío del formulario, guardamos None (Null)
                sector_id=usuario['sector_id'] if usuario.get('sector_id') else None 
             )
             prueba = self.existe_mail(nuevo_usuario.correo_electronico)
             if (prueba):
                 raise ValueError("El correo electronico ya fue registrado.")
             rol_selec= self.obtener_rol(nuevo_usuario.rol_id)
             if (not rol_selec):
                 raise ValueError("el rol ingresado no es un rol valido")
             """if ( rol_selec and rol_selec.rol == 'jefe de servicio' and not nuevo_usuario.sector_id):
                 raise ValueError("debe seleccionar un sector obligatoriamente para el rol jefe de servicio")"""
             db.session.add(nuevo_usuario)
             db.session.commit()
        except ValueError as e:
             db.session.rollback()
             raise ValueError(str(e))
        except Exception as e:
             db.session.rollback()
             raise Exception(f"error en la base de datos al crear el usuario: {str(e)}")

    def obtener_rol (self, rol:int):
      return  db.session.get(Rol, rol)

    def obtener_usuario_id(self, usuario_id:int):
        usuario = db.session.get(Usuario, usuario_id)
        if not usuario:
         raise ValueError(f"no existe el usuario")
        else:
         return usuario

    def obtener_usuario_mail(self, usuario_email:str):
        query = db.session.query(Usuario)
        usuario= query.filter_by(correo_electronico = usuario_email).first()
        return usuario

    def actualizar_usuario(self, usuario_id:int, datos):
        try:
            usuario=self.obtener_usuario_id(usuario_id)
            if not usuario:
                raise ValueError(f"no existe el usuario que se desea modificar")
            if 'nombre' in datos:
                usuario.nombre = datos['nombre']
                
            if 'apellido' in datos:
                usuario.apellido = datos['apellido']
                
            if 'dni' in datos:
                usuario.dni = datos['dni']
                
            if 'correo_electronico' in datos:
                usuario.correo_electronico = datos['correo_electronico']
                
            if 'contrasenia' in datos and datos['contrasenia']:
                usuario.contrasenia = generate_password_hash(datos['contrasenia'])
                
            if 'activo' in datos:
                usuario.activo = datos['activo']
            rol_recibido=self.obtener_rol(datos['rol_id'])
            if rol_recibido:
                usuario.role_id = datos['role_id']
                
            if 'sector_id' in datos:
                usuario.sector_id = datos['sector_id'] if datos['sector_id'] else None
            usuario.updated_at= datetime.now()
            user= self.obtener_usuario_mail(usuario.correo_electronico)
            if (user and user.id != usuario_id):
                raise ValueError("el correo electronico ya esta registrado")
            """ user_rol=self.obtener_rol(usuario.rol_id)
            if (user_rol and user_rol.rol == "jefe de servicio" and not usuario.sector_id):
                raise ValueError("un jefe de sector debe tener un sector asignado obligatoriamente")"""
            db.session.commit()
        except ValueError as e:
            db.session.rollback()
            raise ValueError(str(e))
        except Exception as e:
             db.session.rollback()
             raise Exception(f"error al modificar el usuario  {str(e)}") 

    def bloquear_usuario(self, usuario_id:int):
        try:
            usuario=self.obtener_usuario_id(usuario_id)
            if not usuario:
                raise ValueError(f"no existe el uduario que se desea bloquear")
            rol= self.obtener_rol(usuario.role_id)
            if rol and rol.rol == 'admin':
                raise ValueError("no se puede bloquear un usuario administrador")
            usuario.bloqueado=True
            db.session.commit()
        except ValueError as e:
             db.session.rollback()
             raise ValueError(str(e))
        except Exception as e:
             db.session.rollback()
             raise Exception(f"error al bloquear usuario {str(e)}")

    def eliminar_usuario(self, usuario_id:int):
        try:
            usuario=self.obtener_usuario_id(usuario_id)
            if not usuario:
                raise ValueError("no existe el usuario que se desea eliminar")
            rol= self.obtener_rol(usuario.rol_id)
            if rol and rol.rol == 'admin':
                raise ValueError("no se puede eliminar un usuario administrador")
            if self.tiene_entregas(usuario_id):
                raise ValueError("no se puede eliminar un usuario con entregas asociadas, solo puede bloquearlo")
            if self.tiene_pedidos(usuario_id):
                raise ValueError("no se puede eliminar un usuario con pedidos asociados, solo puede bloquearlo")
            if self.tiene_solicitudes(usuario_id):
                raise ValueError("no se puede eliminar usuarios con solicitudes asociadas, solo puede bloquearlo")
            usuario.activo=False
            db.session.commit()
        except ValueError as e:
            db.session.rollback()
            raise ValueError(str(e))
        except Exception as e:
            db.session.rollback()
            raise Exception(f"error interno en el servidor: {str(e)}")

    def tiene_pedidos(self,usuario_id:int):
        tiene:bool
        tiene = False
        stmt = select(exists().where(pedido.id_jefe_de_servicio == usuario_id))
        tiene=db.session.execute(stmt).scalar()
        return tiene

    def tiene_solicitudes(self,usuario_id:int):
        tiene:bool
        tiene=False
        stmt = select(exists().where(solicitudes.id_personal == usuario_id ))
        tiene=db.session.execute(stmt).scalar()
        return tiene

    def tiene_entregas(self,usuario_id:int):
        tiene:bool
        tiene=False
        stmt= select(exists().where(entregas.id_personal_que_entrega == usuario_id or entregas.id_personal_que_recibe == usuario_id))
        tiene = db.session.execute(stmt).scalar()
        return tiene

    def dar_permiso(self,usuario_id:int, rol_id:int):
        try:
            usuario=self.obtener_usuario_id(usuario_id)
            if not usuario:
                raise ValueError("no existe el usuario ingresado")
            rol=self.obtener_rol(rol_id)
            if not rol:
                raise ValueError("no existe el rol seleccionado")
            usuario.rol_id=rol_id
            db.session.commit()
        except ValueError as e:
            db.session.rollback()
            raise ValueError(str(e))
        except Exception as e:
            db.session.rollback()
            raise Exception(f"error interno del servidor : {str(e)}") 


        