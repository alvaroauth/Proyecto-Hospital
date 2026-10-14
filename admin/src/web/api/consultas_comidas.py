import math
from flask import Blueprint, request, jsonify
from datetime import date
from src.core.servicios.paginacion_service import Paginacion_Service
from src.core.servicios.consultas_comidas_service import ComidasService
from src.core.servicios.servicio_sectores import ServicioSector
from src.core.servicios.servicio_tipo_comida import ServicioTipoComida
from src.core.modelos.schema.consulta_comida import PaginatedComidasSchema

bp=Blueprint("api_consultas_comidas", __name__, url_prefix="/api/consultas_comida")


paginacion=Paginacion_Service()
servicio= ComidasService()


POR_PAGINA = paginacion.obtener_paginacion()


@bp.get('/')
# @requiere_permiso_api('comedor')
def consultar_comidas():
    fecha = request.args.get('fecha')
    dni = request.args.get('dni')
    nya = request.args.get('nya')
    sector = request.args.get('sector')
    tipo_comida = request.args.get('tipo_comida')
    pagina = max(request.args.get("pagina", 1, type=int), 1)

    if not any([fecha, dni, nya, sector, tipo_comida]):
        return jsonify({"error": "Debe proporcionar al menos un parámetro de búsqueda para evitar sobrecargar el sistema."}), 400

    try:
        resultados, total = servicio.buscar_autorizadas(fecha, dni, nya, sector, tipo_comida, pagina, POR_PAGINA)
        paginas = max(math.ceil(total / POR_PAGINA), 1)
        # Formatear la salida
        items_formateados = []
        for pedido, persona in resultados:
            items_formateados.append({
                "id_solicitud": pedido.id,
                "fecha_retiro": pedido.fecha, # O fecha_para_retiro según tu modelo
                "tipo_comida": pedido.id_tipo_comida, # O el objeto si hiciste join
                "estado": getattr(pedido, 'estado', 'autorizado'),
                "ya_entregada": pedido.entregada,
                "persona": {
                    "id": persona.id,
                    "dni": persona.dni,
                    "nombre": persona.nombre,
                    "apellido": persona.apellido,
                    "sector_id": persona.sector_id
                }
            })

        # Prepara el diccionario global que exige `PaginatedComidasSchema`
        datos_a_serializar = {
            "total_registros": total,
            "pagina_actual": pagina,
            "por_pagina": POR_PAGINA,
            "total_paginas": paginas,
            "items": items_formateados
        }

        # Instancia el esquema y serializa con .dump()
        schema = PaginatedComidasSchema()
        resultado_json = schema.dump(datos_a_serializar)

        return jsonify(resultado_json), 200

    except Exception as e:
        return jsonify({"error": "Error interno", "detalle": str(e)}), 500

@bp.get('/sectores')
# @requiere_permiso_api('comedor')
def listar_sectores():
    try:
        sectores = ServicioSector.get_all_sectores()
        resultado = [{ "nombre": s.nombre} for s in sectores]
        return jsonify(resultado), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@bp.get('/tipos-comida')
# @requiere_permiso_api('comedor')
def listar_tipos_comida():
    try:
        tipos = ServicioTipoComida.get_all_tipos_de_comida()
        resultado = [{ "nombre": t.tpo} for t in tipos]
        return jsonify(resultado), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500