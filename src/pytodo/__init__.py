"""PyTodo: a todo list REST API with accounts, plus the web app that uses it."""


def main() -> None:
    """Run the API with uvicorn on http://127.0.0.1:8000."""
    import uvicorn

    from pytodo.app import create_app

    uvicorn.run(create_app(), host="127.0.0.1", port=8000)
