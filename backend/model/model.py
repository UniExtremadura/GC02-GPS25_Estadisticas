from fastapi import HTTPException
import requests
from backend.model.dao.postgresql.postgresDAOFactory import PostgreSQLDAOFactory
from backend.controller.config import MS_USUARIOS_BASE_URL


class Model:
    def __init__(self):
        # Crear fábrica de DAOs de PostgreSQL
        self.factory = PostgreSQLDAOFactory()
        # Instancias de los DAOs que se usan en este microservicio
        self.artistasMensualesDAO = self.factory.get_artistas_mensuales_dao()    
        self.busquedasArtistasDAO = self.factory.get_busquedas_artistas_dao()
        # IMPORTANTE: Asignamos la sesión de DB para poder hacer rollbacks
        # Asumo que tu factory tiene la propiedad 'db' o 'session'. 
        # Si se llama diferente en tu factory, cámbialo aquí.
        self.db = self.factory.db 

    def get_artista_oyentes(self, id_artista: int):
        self.db.rollback()  # Limpieza preventiva
        try:
            fila = self.artistasMensualesDAO.obtener_por_id(id_artista)
            if not fila:
                return None
            return {
                "idArtista": fila.idArtista,
                "numOyentes": int(fila.numOyentes or 0),
                "valoracionMedia": int(fila.valoracionMedia or 0),
            }
        except Exception as e:
            print(f"❌ Error DB en get_artista_oyentes: {e}")
            self.db.rollback()
            raise e
        

    def get_ranking_artistas_oyentes(self):
        self.db.rollback() # Limpieza preventiva
        try:
            filas = self.artistasMensualesDAO.obtener_ranking_oyentes()
            return [
                {
                    "idArtista": f.idArtista,
                    "numOyentes": int(f.numOyentes or 0),
                    "valoracionMedia": int(f.valoracionMedia or 0),
                }
                for f in filas
            ]
        except Exception as e:
            print(f"❌ Error DB en get_ranking_artistas_oyentes: {e}")
            self.db.rollback()
            raise e

    # ================== ARTISTAS (PUT: sincronización mensual) ==============

    def sync_artista_oyentes(self, id_artista: int):
        self.db.rollback()  # Limpieza preventiva
        
        try:
            url = f"{MS_USUARIOS_BASE_URL}/api/usuarios/artistas/{id_artista}"

            resp = requests.get(url, timeout=20)
            if resp.status_code == 404:
                raise HTTPException(status_code=404, detail="Artista no encontrado en MS Usuarios")

            resp.raise_for_status()
            data = resp.json()

            # Accedemos directamente a los campos del JSON
            oyentes = data.get("oyentes", 0)
            valoracion = data.get("valoracion", 0)

            # Llamamos a 'upsert'
            self.artistasMensualesDAO.upsert(
                id_artista=id_artista,
                num_oyentes=oyentes,
                valoracion_media=valoracion
            )
            
            # Confirmamos cambios
            self.db.commit()

            return {
                "idArtista": id_artista,
                "numOyentes": oyentes,
                "valoracionMedia": valoracion
            }
        except Exception as e:
            print(f"❌ Error en sync_artista_oyentes: {e}")
            self.db.rollback() # Rollback en caso de error
            raise e

    
    def obtener_artistas_desde_api(self):
        # Aquí no hay DB, no hace falta rollback, pero no estorba
        url = f"{MS_USUARIOS_BASE_URL}/api/usuarios/artistas" 

        try:
            resp = requests.get(url, timeout=20)
            resp.raise_for_status()
            return resp.json() 
        except Exception as e:
            print("❌ Error obteniendo artistas desde MS Usuarios:", e)
            return []
        
    def sync_todos_los_artistas(self):
        self.db.rollback() # Limpieza inicial
        artistas = self.obtener_artistas_desde_api()

        if not artistas:
            print("⚠️ No se pudo obtener la lista de artistas")
            return

        print(f"🔄 Sincronizando {len(artistas)} artistas...")

        resultados = []
        for artista in artistas:
            id_artista = artista.get("id") # Uso .get para seguridad
            try:
                # sync_artista_oyentes ya tiene sus propios rollbacks internos
                resultado = self.sync_artista_oyentes(id_artista)
                resultados.append(resultado)
            except Exception as e:
                print(f"❌ Error sincronizando artista {id_artista}:", e)
                # Importante: aseguramos rollback aquí por si acaso
                self.db.rollback() 

        print("✅ Sincronización completa")
        return resultados
    
    def delete_artista_estadisticas(self, id_artista: int):
        self.db.rollback()  # Limpieza preventiva
        try:
            # Llamamos al DAO
            eliminado = self.artistasMensualesDAO.eliminar(id_artista)
            
            if not eliminado:
                return None
            
            # Si se eliminó correctamente, confirmamos los cambios en BD
            self.db.commit()
            
            return {
                "idArtista": id_artista,
                "mensaje": "Estadísticas del artista eliminadas correctamente."
            }
            
        except Exception as e:
            print(f"❌ Error DB en delete_artista_estadisticas: {e}")
            self.db.rollback()  # Revertimos si hubo error
            raise e

    # ================== BUSQUEDAS ARTISTAS ==================
    def registrar_o_actualizar_busqueda_artista(self, id_artista: int, id_usuario: int | None = None):
        self.db.rollback() # Limpieza preventiva
        print(f"✅ Registrando o actualizando búsqueda para el artista {id_artista} y el usuario {id_usuario}")
        
        try:
            self.busquedasArtistasDAO.insertar_o_actualizar_busqueda(id_artista, id_usuario)
            self.db.commit()
        except Exception as e:
            print(f"❌ Error en registrar busqueda: {e}")
            self.db.rollback()
            raise e


    def get_top_artistas_busquedas(self, limit: int = 10):
        self.db.rollback() 
        try:
            filas = self.busquedasArtistasDAO.get_top_artistas_busquedas(limit)
            return [
                {
                    "idArtista": f.idArtista,
                    "numBusquedas": int(f.numBusquedas or 0)
                }
                for f in filas
            ]
        except Exception as e:
            self.db.rollback()
            raise e
        
    # ================== DELETE BÚSQUEDAS ==================

    def delete_busquedas_artista(self, id_artista: int):
        self.db.rollback() # Limpieza preventiva
        try:
            # Llamamos al DAO
            filas_borradas = self.busquedasArtistasDAO.eliminar_busquedas_por_artista(id_artista)
            
            # Confirmamos cambios
            self.db.commit()
            
            return {
                "idArtista": id_artista,
                "filasEliminadas": filas_borradas,
                "mensaje": f"Se eliminaron {filas_borradas} registros de búsqueda para este artista."
            }
        except Exception as e:
            print(f"❌ Error en delete_busquedas_artista: {e}")
            self.db.rollback()
            raise e

    def delete_busquedas_usuario(self, id_usuario: int):
        self.db.rollback() # Limpieza preventiva
        try:
            # Llamamos al DAO
            filas_borradas = self.busquedasArtistasDAO.eliminar_busquedas_por_usuario(id_usuario)
            
            # Confirmamos cambios
            self.db.commit()
            
            return {
                "idUsuario": id_usuario,
                "filasEliminadas": filas_borradas,
                "mensaje": f"Se eliminaron {filas_borradas} registros de búsqueda de este usuario."
            }
        except Exception as e:
            print(f"❌ Error en delete_busquedas_usuario: {e}")
            self.db.rollback()
            raise e