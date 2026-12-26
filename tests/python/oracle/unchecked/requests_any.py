import os
import requests

u = os.getcwd()
requests.get(u).json()
