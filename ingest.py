from io import BytesIO
import pandas as pd
import boto3
import os
import io
import site
from importlib import reload
reload(site)
import pyarrow


input_loc = "s3://iyessimova/csv"
output_loc = "s3://iyessimova/parquet"


input_bucket = input_loc.replace("s3://", "").split('/', 1)[0]
directory_prefix = input_loc.replace("s3://", "").split('/', 1)[1].rstrip('/') + '/'


output_loc_bucket = output_loc.replace("s3://", "").split('/', 1)[0]
output_loc_prefix = output_loc.replace("s3://", "").split('/', 1)[1].rstrip('/') + '/'


s3 = boto3.client('s3')
#obj = s3.get_object(Bucket=input_bucket, Key=object_key)



try:
    response = s3.list_objects_v2(Bucket=input_bucket, Prefix=directory_prefix)

    if 'Contents' not in response:
        print(f"No files found in directory: {directory_prefix}")
        exit(1)


    for obj in response['Contents']:
        # Skip the folder structure object itself and non-csv files
        if obj['Key'].endswith('/') or not obj['Key'].lower().endswith('.csv'):
            continue

        print(f"Processing: {obj['Key']}")

        # 1. Fetch the actual CSV content from S3
        csv_obj = s3.get_object(Bucket=input_bucket, Key=obj['Key'])
        
        # 2. Read into Pandas Dataframe
        df = pd.read_csv(io.BytesIO(csv_obj['Body'].read()))

        # 3. Create a clean in-memory buffer for Parquet conversion
        parquet_buffer = BytesIO()
        df.to_parquet(parquet_buffer, index=False) 

        # 4. Generate a clean output file name 
        # Example: "csv/sales.csv" -> "sales.parquet"
        base_filename = obj['Key'].split('/')[-1].rsplit('.', 1)[0]
        parquet_key = f"{output_loc_prefix}{base_filename}.parquet"
        
        # 5. Upload the Parquet file to S3
        s3.put_object(
            Bucket=output_loc_bucket, 
            Key=parquet_key, 
            Body=parquet_buffer.getvalue()
        )
        print(f"Successfully saved to: s3://{output_loc_bucket}/{parquet_key}")
except Exception as e:
        print(f"An error occurred: {e}")