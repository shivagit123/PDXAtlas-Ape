import pickle5 as pickle
import numpy as np
import os
import pandas as pd
from pmcdb_public.settings import BASE_DIR


# total_path = os.path.join(BASE_DIR, 'pdx/analysedDataset/out_sampleID.pkl') 

# with open(total_path, "rb") as fh:
    # df = pickle.load(fh)
# df.to_csv(r'pdx/analysedDataset/out_sampleID.csv')


# total_path = os.path.join(BASE_DIR, 'pdx/analysedDataset/out_pkl_pdxID.pkl') 

# with open(total_path, "rb") as fh:
#     df = pickle.load(fh)
# df.to_csv(r'pdx/analysedDataset/out_pdxID.csv')


total_path = os.path.join(BASE_DIR, 'pdx/analysedDataset/gene_heatmap.pkl') 

with open(total_path, "rb") as fh:
    df = pickle.load(fh)
df.to_csv(r'pdx/analysedDataset/gene_heatmap.csv')

