from fastapi import APIRouter, HTTPException, Request
from backend.model.model import Model

router = APIRouter(prefix="/estadisticas", tags=["Estadísticas"])
model = Model()

USUARIOS_API = "http://localhost:3000"   # API USUARIOS

# ========================= ARTISTAS =========================

@router.get("/artistas/oyentes/{id_artista}")
async def get_oyentes_artista(id_artista: int, request: Request):
    """
    Obtiene los oyentes de un artista.
    Maneja errores comunes:
    - 400: ID inválido
    - 404: Artista no encontrado
    - 422: Parámetros no válidos
    - 500: Error interno de servidor
    """
    try:
        # 400 - Validación manual del parámetro (ID <= 0 no tiene sentido)
        if id_artista <= 0:
            raise HTTPException(
                status_code=400,
                detail="El ID del artista debe ser un número entero positivo."
            )

        # Llamada al modelo
        data = model.get_artista_oyentes(id_artista)

        # 404 - No existe ese artista
        if not data:
            raise HTTPException(
                status_code=404,
                detail="No hay estadísticas para ese artista."
            )

        return data

    # 422 - (FastAPI los lanza solo, pero puedes capturarlos si quieres)
    except ValueError:
        raise HTTPException(
            status_code=422,
            detail="El parámetro proporcionado no es válido."
        )

    # Error de base de datos (SQLAlchemy)
    except Exception as e:
        # Log del error para depuración
        print(f"❌ Error en get_oyentes_artista: {e}")

        raise HTTPException(
            status_code=500,
            detail=f"Error interno al obtener los oyentes: {str(e)}"
        )


@router.put("/artistas/oyentes")
async def sync_oyentes_artista(request: Request):
    """
    Sincroniza los oyentes de un artista.
    Manejo de errores:
    - 400: Falta idArtista o valor inválido
    - 404: Artista no encontrado
    - 422: Datos mal formados
    - 500: Error interno
    """
    try:
        # Obtener JSON del body
        try:
            body = await request.json()
        except Exception:
            raise HTTPException(
                status_code=422,
                detail="El cuerpo de la solicitud no es un JSON válido."
            )

        id_artista = body.get("idArtista")

        # Validación del parámetro
        if id_artista is None:
            raise HTTPException(
                status_code=400,
                detail="Falta el campo obligatorio 'idArtista'."
            )

        if not isinstance(id_artista, int) or id_artista <= 0:
            raise HTTPException(
                status_code=400,
                detail="'idArtista' debe ser un entero positivo."
            )

        # Llamada al modelo
        data = model.sync_artista_oyentes(id_artista)

        # Si devuelve None → artista no existe
        if data is None:
            raise HTTPException(
                status_code=404,
                detail="No se pudo sincronizar: el artista no existe."
            )

        return data

    except HTTPException:
        raise

    except Exception as e:
        print(f"❌ Error interno en sync_oyentes_artista: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error interno al sincronizar oyentes: {str(e)}"
        )

@router.delete("/artistas/{id_artista}")
async def delete_artista_stats(id_artista: int, request: Request):
    """
    Elimina las estadísticas de un artista.
    Maneja errores comunes:
    - 400: ID inválido
    - 404: Artista no encontrado en estadísticas
    - 500: Error interno de servidor
    """
    try:
        # 400 - Validación manual del parámetro
        if id_artista <= 0:
            raise HTTPException(
                status_code=400,
                detail="El ID del artista debe ser un número entero positivo."
            )

        # Llamada al modelo
        # (Asumiendo que 'model' está disponible en request.app.state o globalmente)
        # model = request.app.state.model  <-- Descomenta si lo obtienes del state
        data = model.delete_artista_estadisticas(id_artista)

        # 404 - No se encontró registro para borrar
        if not data:
            raise HTTPException(
                status_code=404,
                detail=f"No se encontraron estadísticas para el artista con ID {id_artista}."
            )

        return data

    # 422 - Validación de tipos (FastAPI suele capturarlo antes, pero por consistencia)
    except ValueError:
        raise HTTPException(
            status_code=422,
            detail="El parámetro proporcionado no es válido."
        )

    # 500 - Error interno (Base de datos, etc.)
    except Exception as e:
        print(f"❌ Error en delete_artista_stats: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error interno al eliminar el artista: {str(e)}"
        )

@router.get("/artistas/ranking/oyentes")
async def ranking_oyentes(request: Request):
    """
    Devuelve el ranking de artistas por oyentes mensuales.
    Manejo de errores:
    - 404: No hay datos de ranking
    - 500: Error interno del servidor
    """
    try:
        ranking = model.get_ranking_artistas_oyentes()

        if ranking is None or len(ranking) == 0:
            raise HTTPException(
                status_code=404,
                detail="No hay datos de ranking disponibles."
            )

        return ranking

    except HTTPException:
        raise

    except Exception as e:
        print(f"❌ Error interno en ranking_oyentes: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error interno al obtener ranking: {str(e)}"
        )