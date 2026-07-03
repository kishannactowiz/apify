from sqlalchemy import create_engine
import pandas as pd
import json

engine = create_engine("mysql+mysqlconnector://root:actowiz@172.27.131.163/apify")

df = pd.read_sql("SELECT * FROM `apify_actor_details` where id between 20 and 30", engine)

df = df.fillna("N/A")   

df.to_excel("apify_25-06-2026_v1.xlsx", index=False)

print("Excel created successfully!")