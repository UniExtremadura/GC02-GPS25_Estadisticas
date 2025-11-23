from sqlalchemy.orm import Session
from backend.model.dao.postgresql.collection.postgresArtistasMensualesDAO import PostgresArtistasMensualesDAO

class DAOFactory:

    def __init__(self, db: Session):
        self.connector = db  # Usamos la sesión de base de datos de PostgreSQL
        self.artistas_mensuales_dao = PostgresArtistasMensualesDAO(self.connector)

    def get_artistas_mensuales_dao(self):
        return self.artistas_mensuales_dao

    def close(self):
        """Cierra la conexión a la base de datos."""
        self.connector.close()  