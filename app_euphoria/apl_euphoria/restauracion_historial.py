"""
Sistema de Historial de Restauraciones en JSON
NO usa la base de datos para evitar conflictos con el proceso de restauración
"""
import json
import os
from datetime import datetime
from django.conf import settings

class RestauracionHistorial:
    """Gestiona el historial de restauraciones en archivo JSON externo"""

    @staticmethod
    def get_historial_path():
        """Obtiene la ruta del archivo JSON de historial"""
        historial_dir = os.path.join(settings.BASE_DIR, 'logs')
        os.makedirs(historial_dir, exist_ok=True)
        return os.path.join(historial_dir, 'historial_restauraciones.json')

    @staticmethod
    def cargar_historial():
        """Carga el historial desde el archivo JSON"""
        try:
            path = RestauracionHistorial.get_historial_path()
            if os.path.exists(path):
                with open(path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            return []
        except Exception as e:
            return []

    @staticmethod
    def guardar_historial(historial):
        """Guarda el historial en el archivo JSON"""
        try:
            path = RestauracionHistorial.get_historial_path()
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(historial, f, indent=2, ensure_ascii=False)
            return True
        except Exception as e:
            return False

    @staticmethod
    def registrar_inicio_restauracion(respaldo_id, respaldo_nombre, usuario, archivo_respaldo):
        """Registra el inicio de una restauración"""
        historial = RestauracionHistorial.cargar_historial()

        registro = {
            'id': len(historial) + 1,
            'respaldo_id': respaldo_id,
            'respaldo_nombre': respaldo_nombre,
            'usuario': usuario,
            'archivo_respaldo': archivo_respaldo,
            'fecha_inicio': datetime.now().isoformat(),
            'fecha_fin': None,
            'estado': 'EN_PROCESO',
            'resultado': None,
            'mensaje': 'Restauración iniciada',
            'duracion_segundos': None
        }

        historial.append(registro)
        RestauracionHistorial.guardar_historial(historial)
        return registro['id']

    @staticmethod
    def registrar_fin_restauracion(registro_id, exito, mensaje):
        """Registra el fin de una restauración"""
        historial = RestauracionHistorial.cargar_historial()

        for registro in historial:
            if registro['id'] == registro_id:
                fecha_inicio = datetime.fromisoformat(registro['fecha_inicio'])
                fecha_fin = datetime.now()
                duracion = (fecha_fin - fecha_inicio).total_seconds()

                registro['fecha_fin'] = fecha_fin.isoformat()
                registro['estado'] = 'COMPLETADA' if exito else 'FALLIDA'
                registro['resultado'] = 'EXITO' if exito else 'ERROR'
                registro['mensaje'] = mensaje
                registro['duracion_segundos'] = duracion
                break

        RestauracionHistorial.guardar_historial(historial)

    @staticmethod
    def obtener_ultimas_restauraciones(limite=10):
        """Obtiene las últimas N restauraciones"""
        historial = RestauracionHistorial.cargar_historial()
        return historial[-limite:] if historial else []

