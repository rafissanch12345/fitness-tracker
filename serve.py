"""Run the local application with Waitress, without a development debugger."""
import os
from waitress import serve
from src.app import create_app

if __name__ == '__main__':
    serve(create_app(), host=os.environ.get('FITNESS_HOST', '127.0.0.1'),
          port=int(os.environ.get('FITNESS_PORT', '8080')), threads=4)
