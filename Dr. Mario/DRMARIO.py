try:
 import DRMARIOM
except ImportError as e:
 if 'DRMARIOM' not in str(e):raise
 print("DRMARIOM.8mp2 is missing.")
 print("Send it to the calculator.")
