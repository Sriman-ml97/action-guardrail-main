import sys
import os

# Ensure the root project directory is in the python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.main import app
from mangum import Mangum

# Wrap application with ASGI-to-Lambda adapter, enabling standard cold-start lifecycles
handler = Mangum(app, lifespan="on")
