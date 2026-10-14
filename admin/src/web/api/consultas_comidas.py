from flask import Blueprint, request, jsonify
from datetime import date
from src.core.servicios.paginacion_service import Paginacion_Service
from src.core.servicios.consultas_comidas_service import ComidasService

bp=Blueprint("api_consultas_comidas", __name__, url_prefix="/api/consultas_comida")

GET /api/authorized-meals — consultar comidas autorizadas por fecha, DNI, sector o tipo de comida.
Rol(es): Sector Comedor (uso principal, para verificar autorizaciones al momento de la entrega); Servicio de Alimentación.
Entrada: filtros por query — fecha, DNI,NyA, sector, tipo de comida.
Salida: listado de personas autorizadas para esa combinación, con el tipo de menú autorizado y si ya fue entregada esa comida o no, para evitar entregas duplicadas.
Reglas de negocio: solo deben aparecer pedidos en estado autorizado; debe indicarse cuánto de lo autorizado ya fue entregado.
Errores: 400 si no se envía ningún filtro, para evitar traer todo el sistema de una.


paginacion=Paginacion_Service()
servicio= ComidasService()


POR_PAGINA = paginacion.obtener_paginacion()
ORDENES = ("tipocomida", "dni", "fecha", "NyA", "sector")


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
        lista_salida = []
        for pedido, persona in resultados:
            lista_salida.append({
                "id_pedido": pedido.id,
                "persona": {
                    "dni": persona.dni,
                    "nombre_apellido": persona.nombre_apellido,
                    "sector": persona.sector
                },
                "fecha": str(pedido.fecha),
                "tipo_comida": pedido.tipo_comida, # ej: 'almuerzo'
                "tipo_menu": pedido.tipo_menu,     # ej: 'celiaco', 'general'
                "ya_entregada": pedido.entregada   # booleano (True/False)
            })
            
        return jsonify(lista_salida), 200

    except Exception as e:
        return jsonify({"error": "Error interno", "detalle": str(e)}), 500