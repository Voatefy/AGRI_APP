def main() -> None:
    from sqlalchemy import text

    from app.core.database import engine

    try:
        with engine.connect() as connection:
            result = connection.execute(
                text("""
                    SELECT
                        current_database(),
                        current_user,
                        PostGIS_Full_Version()
                """)
            )

            database, user, postgis = result.fetchone()

            print("Connexion SQLAlchemy réussie !")
            print("Base :", database)
            print("Utilisateur :", user)
            print("PostGIS :", postgis)

    except Exception as error:
        print("Erreur de connexion :", error)


if __name__ == "__main__":
    main()
