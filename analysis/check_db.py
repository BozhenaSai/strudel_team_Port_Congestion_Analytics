import os
from databricks import sql

with sql.connect(
    server_hostname=os.environ["DATABRICKS_HOST"],
    http_path=os.environ["DATABRICKS_HTTP_PATH"],
    access_token=os.environ["DATABRICKS_TOKEN"],
) as conn, conn.cursor() as cur:
    cur.execute("SELECT count(*) FROM ships.gold.fct_port_visit")
    print(cur.fetchone())
