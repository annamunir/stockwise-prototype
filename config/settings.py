import os

HORIZONS = (7, 14, 30)
MIN_DAYS = 90
THRESHOLD = 0.6
TIMEOUT = 2
PROVIDER = os.getenv("SW_PROVIDER", "off")
ROLE = os.getenv("SW_ROLE", "manager")
DB = os.getenv("SW_DB", "stock.db")
SEED = 325
