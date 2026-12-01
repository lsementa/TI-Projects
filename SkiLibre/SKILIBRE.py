try:
 import SKILIBRM
except ImportError as e:
 if 'SKILIBRM' not in str(e):raise
 print("SKILIBRM.8mp2 is missing.")
 print("Send it to the calculator.")
