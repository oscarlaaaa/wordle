from app import create_app, start_server

app = create_app()  # Docker runs this with "uvicorn main:app"

if __name__ == "__main__":
    start_server(app)
