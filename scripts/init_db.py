from database.connection import initialize, Session
from database.seed import seed, generate_images

if __name__ == "__main__":
    initialize()
    seed(Session)
    generate_images()
    print("Database and fictional demo images ready.")
