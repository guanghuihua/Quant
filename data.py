import pandas as pd
import os 

os.path.abspath("/data/guanghui/rqalpha/grid_outputs/W10_Q05_H30")

result_dict = pd.read_pickle('result.pkl')

result_dict.keys()

print(result_dict.keys())